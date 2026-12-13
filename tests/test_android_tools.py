from __future__ import annotations

import json
from subprocess import CompletedProcess
from subprocess import TimeoutExpired

from aven.android_tools import AndroidTools


def test_device_status_reports_rootless_android_details(tmp_path):
    def runner(args, **kwargs):
        outputs = {
            ("getprop", "ro.product.model"): "RMX3890\n",
            ("getprop", "ro.build.version.release"): "15\n",
            ("termux-battery-status",): json.dumps(
                {"percentage": 54, "status": "CHARGING"}
            ),
        }
        return CompletedProcess(args, 0, outputs.get(tuple(args), ""), "")

    tools = AndroidTools(
        runner=runner,
        which=lambda name: name == "termux-battery-status",
        home=tmp_path,
    )

    report = tools.status()

    assert "Root gerekmez" in report
    assert "RMX3890" in report
    assert "Android: 15" in report
    assert "Pil: %54" in report
    assert "Termux:API: kısmi" in report


def test_device_name_uses_android_model_without_termux_api():
    def runner(args, **kwargs):
        if list(args) == ["getprop", "ro.product.model"]:
            return CompletedProcess(args, 0, "Pixel 8a\n", "")
        return CompletedProcess(args, 0, "", "")

    tools = AndroidTools(runner=runner, which=lambda _name: False)

    assert tools.device_name() == "Pixel 8a"


def test_wifi_settings_are_opened_with_an_allowlisted_android_intent():
    calls = []

    def runner(args, **kwargs):
        calls.append(args)
        return CompletedProcess(args, 0, "Starting: Intent", "")

    tools = AndroidTools(runner=runner, which=lambda name: True)

    response = tools.open_setting("wifi")

    assert "Wi-Fi" in response
    assert calls == [["am", "start", "-a", "android.settings.WIFI_SETTINGS"]]


def test_optional_termux_api_action_explains_when_the_api_is_missing():
    tools = AndroidTools(which=lambda name: False)

    response = tools.action("titre")

    assert "Termux:API" in response
    assert "kurulu değil" in response


def test_battery_explains_the_required_android_companion_when_unavailable():
    tools = AndroidTools(which=lambda name: False)

    response = tools.battery()

    assert "Termux:API uygulaması gerekli" in response


def test_battery_falls_back_to_android_power_supply_files(tmp_path):
    battery = tmp_path / "BAT0"
    battery.mkdir()
    (battery / "type").write_text("Battery\n", encoding="utf-8")
    (battery / "capacity").write_text("74\n", encoding="utf-8")
    (battery / "status").write_text("Charging\n", encoding="utf-8")

    tools = AndroidTools(
        which=lambda name: False,
        power_supply_root=tmp_path,
    )

    response = tools.battery()

    assert response == "Pil: %74 (şarj oluyor)"


def test_capabilities_reports_native_battery_fallback(tmp_path):
    battery = tmp_path / "battery"
    battery.mkdir()
    (battery / "capacity").write_text("91\n", encoding="utf-8")
    (battery / "status").write_text("Full\n", encoding="utf-8")

    tools = AndroidTools(
        which=lambda name: False,
        power_supply_root=tmp_path,
    )

    report = tools.capabilities()

    assert "Pil: yerleşik" in report


def test_device_status_does_not_claim_api_ready_when_probe_times_out(tmp_path):
    def runner(args, **kwargs):
        if list(args) == ["termux-battery-status"]:
            raise TimeoutExpired(args, 1)
        return CompletedProcess(args, 0, "", "")

    tools = AndroidTools(
        runner=runner,
        which=lambda name: True,
        home=tmp_path,
    )

    report = tools.status()

    assert "yanıt vermiyor" in report


def test_android_capabilities_report_each_optional_action():
    tools = AndroidTools(
        which=lambda name: name in {"termux-torch", "termux-clipboard-get"}
    )

    report = tools.capabilities()

    assert "Fener: hazır" in report
    assert "Bildirim: eksik" in report
    assert "Pano: hazır" in report


import pytest
import subprocess


def test_android_default_runner_and_helpers_handle_command_failures(monkeypatch):
    import aven.android_tools as android

    captured = {}

    def fake_run(args, **kwargs):
        captured["args"] = args
        captured["kwargs"] = kwargs
        return CompletedProcess(args, 0, " value \n", "")

    monkeypatch.setattr(android.subprocess, "run", fake_run)
    android._run_command(("getprop", "name"))
    assert captured["args"] == ["getprop", "name"]
    assert captured["kwargs"]["timeout"] == 3
    assert captured["kwargs"]["check"] is False

    tools = AndroidTools(runner=lambda *_: (_ for _ in ()).throw(OSError("offline")))
    assert tools._run(["cmd"]) is None
    assert tools._text(["cmd"]) == ""
    assert AndroidTools(runner=lambda a: CompletedProcess(a, 1, "bad", ""))._text(["cmd"]) == ""
    assert AndroidTools(runner=lambda a: CompletedProcess(a, 0, " value \n", ""))._text(["cmd"]) == "value"


def test_android_file_reads_handle_missing_and_invalid_utf8(tmp_path, monkeypatch):
    from pathlib import Path

    assert AndroidTools._read_file(tmp_path / "missing") == ""
    path = tmp_path / "bad"
    path.write_bytes(b"\xff")
    assert AndroidTools._read_file(path) == ""


def test_android_native_battery_skips_invalid_supplies_and_reports_unknown_state(tmp_path):
    (tmp_path / "not-a-directory").write_text("x", encoding="utf-8")
    bad_type = tmp_path / "AC"
    bad_type.mkdir()
    (bad_type / "type").write_text("Mains", encoding="utf-8")
    bad_capacity = tmp_path / "battery-invalid"
    bad_capacity.mkdir()
    (bad_capacity / "capacity").write_text("not-a-number", encoding="utf-8")
    invalid_range = tmp_path / "BAT2"
    invalid_range.mkdir()
    (invalid_range / "capacity").write_text("101", encoding="utf-8")

    assert AndroidTools(which=lambda _: False, power_supply_root=tmp_path)._native_battery() is None

    valid = tmp_path / "BAT0"
    valid.mkdir()
    (valid / "capacity").write_text("0", encoding="utf-8")
    (valid / "status").write_text("Mystery", encoding="utf-8")
    assert AndroidTools(which=lambda _: False, power_supply_root=tmp_path)._battery() == "%0 (mystery)"


def test_android_native_battery_handles_inaccessible_root(monkeypatch, tmp_path):
    tools = AndroidTools(power_supply_root=tmp_path / "does-not-exist")
    assert tools._native_battery() is None


@pytest.mark.parametrize(
    ("payload", "expected"),
    [
        ('{"percentage": 45, "status": "full"}', "%45 (dolu)"),
        ('{"percentage": 23.5, "status": "unknown"}', "%23.5 (unknown)"),
        ('{"percentage": "bad", "status": "charging"}', "erişim için Termux:API uygulaması gerekli"),
        ("not json", "erişim için Termux:API uygulaması gerekli"),
    ],
)
def test_android_battery_parses_api_payload_and_falls_back(payload, expected):
    tools = AndroidTools(
        runner=lambda a, **k: CompletedProcess(a, 0, payload, ""),
        which=lambda name: name == "termux-battery-status",
        power_supply_root="/missing-supply-root",
    )
    assert tools._battery() == expected


def test_android_battery_uses_native_fallback_when_api_command_fails(tmp_path):
    battery = tmp_path / "battery"
    battery.mkdir()
    (battery / "capacity").write_text("33", encoding="utf-8")
    (battery / "status").write_text("Not charging", encoding="utf-8")
    tools = AndroidTools(
        runner=lambda a, **k: CompletedProcess(a, 1, "ignored", ""),
        which=lambda name: name == "termux-battery-status",
        power_supply_root=tmp_path,
    )
    assert tools._battery() == "%33 (şarj edilmiyor)"
    assert tools._api_probe_ok is False


def test_android_command_finder_oserror_is_missing():
    tools = AndroidTools(which=lambda _: (_ for _ in ()).throw(OSError("no path")))
    assert not tools._has("termux-api")


def test_android_device_name_falls_back_to_platform_node(monkeypatch):
    import aven.android_tools as android

    monkeypatch.setattr(android.platform, "node", lambda: "host-name")
    tools = AndroidTools(runner=lambda a, **k: CompletedProcess(a, 1, "", ""), which=lambda _: False)
    assert tools.device_name() == "host-name"


def test_android_api_status_reports_all_states_and_capabilities():
    none = AndroidTools(which=lambda _: False)
    assert none._api_status() == "kurulu değil"

    partial = AndroidTools(which=lambda name: name == "termux-torch")
    assert partial._api_status() == "kısmi (1/6)"

    all_commands = set(AndroidTools.TERMUX_API_COMMANDS)
    ready = AndroidTools(which=lambda name: name in all_commands)
    assert ready._api_status() == "hazır"
    ready._api_probe_ok = False
    assert ready._api_status() == "yanıt vermiyor"
    report = ready.capabilities()
    assert "Bildirim: hazır" in report
    assert "Pil: hazır" in report


def test_android_status_falls_back_when_properties_or_disk_usage_fail(monkeypatch, tmp_path):
    import aven.android_tools as android

    monkeypatch.setattr(android.platform, "node", lambda: "fallback-host")
    monkeypatch.setattr(android.shutil, "disk_usage", lambda _: (_ for _ in ()).throw(OSError("denied")))
    tools = AndroidTools(
        runner=lambda a, **k: CompletedProcess(a, 1, "", ""),
        which=lambda _: False,
        home=tmp_path,
        power_supply_root=tmp_path / "none",
    )
    report = tools.status()
    assert "Model: fallback-host" in report
    assert "Android: bilinmiyor" in report
    assert "Depolama: bilinmiyor" in report


@pytest.mark.parametrize(("target", "expected"), [
    ("", "Açılabilir ayarlar"),
    ("unknown", "Açılabilir ayarlar"),
])
def test_android_unknown_settings_list_supported_targets(target, expected):
    assert expected in AndroidTools().open_setting(target)


def test_android_setting_command_failure_is_reported():
    result = AndroidTools(
        runner=lambda a, **k: CompletedProcess(a, 1, "", ""),
        which=lambda _: False,
    ).open_setting("bluetooth")
    assert "Bluetooth ayarları açılamadı" in result

    missing = AndroidTools(runner=lambda *a, **k: None).open_setting("ses")
    assert "Ses ayarları açılamadı" in missing


def test_android_help_and_api_actions_include_setup_guidance():
    assert "Root gerektirmeyen" in AndroidTools.help_text()
    assert "pkg install termux-api" in AndroidTools().action("api")
    assert "pkg install termux-api" in AndroidTools().action("termux-api")


def test_android_action_routes_status_settings_and_capabilities():
    tools = AndroidTools(which=lambda _: False, power_supply_root="/missing")
    assert "Root gerektirmeyen" in tools.action("")
    assert "Root gerektirmeyen" in tools.action("yardım")
    assert "Model:" in tools.action("status")
    assert "Model:" in tools.action("durum")
    assert "Bildirim:" in tools.action("yetkinlik")
    assert "Pano:" in tools.action("capabilities")
    assert "Wi-Fi ayarları" in tools.action("wifi")
    assert "Root gerektirmeyen" in tools.action("bilinmeyen")


def test_android_notification_validates_text_and_reports_api_and_runner_results():
    no_api = AndroidTools(which=lambda _: False)
    assert "metni eksik" in no_api.action("bildirim")
    assert "kurulu değil" in no_api.action("notification Merhaba")
    success = AndroidTools(
        runner=lambda a, **k: CompletedProcess(a, 0, "", ""),
        which=lambda name: name == "termux-notification",
    )
    assert "gönderildi" in success.action("bildirim Merhaba")
    failed = AndroidTools(
        runner=lambda a, **k: CompletedProcess(a, 1, "", ""),
        which=lambda name: name == "termux-notification",
    )
    assert "gönderilemedi" in failed.action("notification Merhaba")


def test_android_vibrate_reports_missing_success_and_failure():
    assert "kurulu değil" in AndroidTools(which=lambda _: False).action("titre")
    success = AndroidTools(
        runner=lambda a, **k: CompletedProcess(a, 0, "", ""),
        which=lambda name: name == "termux-vibrate",
    )
    assert "titreştirildi" in success.action("vibrate")
    failed = AndroidTools(
        runner=lambda a, **k: CompletedProcess(a, 1, "", ""),
        which=lambda name: name == "termux-vibrate",
    )
    assert "çalıştırılamadı" in failed.action("titreşim")


def test_android_torch_validates_state_then_runs_allowlisted_command():
    tools = AndroidTools(which=lambda _: False)
    assert "aç veya kapat" in tools.action("fener belki")
    assert "kurulu değil" in tools.action("torch aç")

    calls = []
    success = AndroidTools(
        runner=lambda a, **k: (calls.append(list(a)) or CompletedProcess(a, 0, "", "")),
        which=lambda name: name == "termux-torch",
    )
    assert "Fener açıldı" in success.action("fener aç")
    assert "Fener kapatıldı" in success.action("torch off")
    assert calls == [["termux-torch", "on"], ["termux-torch", "off"]]

    failed = AndroidTools(
        runner=lambda a, **k: CompletedProcess(a, 1, "", ""),
        which=lambda name: name == "termux-torch",
    )
    assert "değiştirilemedi" in failed.action("fener aç")


def test_android_clipboard_read_write_handles_empty_missing_and_failures():
    missing = AndroidTools(which=lambda _: False)
    assert "kurulu değil" in missing.action("pano")
    assert "kurulu değil" in missing.action("panoya metin")
    assert "metin eksik" in missing.action("panoya")

    empty = AndroidTools(
        runner=lambda a, **k: CompletedProcess(a, 0, " ", ""),
        which=lambda name: name == "termux-clipboard-get",
    )
    assert "(boş)" in empty.action("clipboard")

    success = AndroidTools(
        runner=lambda a, **k: CompletedProcess(a, 0, "", ""),
        which=lambda name: name == "termux-clipboard-set",
    )
    assert "kopyalandı" in success.action("clipboard-set merhaba")

    failed = AndroidTools(
        runner=lambda a, **k: CompletedProcess(a, 1, "", ""),
        which=lambda name: name == "termux-clipboard-set",
    )
    assert "yazılamadı" in failed.action("panoya merhaba")


def test_android_unrecognized_action_returns_help():
    assert "Root gerektirmeyen" in AndroidTools().action("something")
