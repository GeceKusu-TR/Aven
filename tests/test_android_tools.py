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
