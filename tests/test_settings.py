from aven.cli import AvenApp
from aven.settings import installation_status, update_application


def test_settings_menu_shows_update_install_status_and_exit(tmp_path):
    shown = []
    answers = iter(["0"])
    app = AvenApp(
        memory_path=tmp_path / "memory.db",
        settings_input=lambda _prompt: next(answers),
        settings_output=shown.append,
    )

    response = app.handle("/ayarlar")

    menu = "\n".join(shown)
    assert "Aven Ayarları" in menu
    assert "Güncelle" in menu
    assert "Kurulum durumu" in menu
    assert "Çıkış" in menu
    assert "kapatıldı" in response.lower()


def test_settings_update_uses_injected_runner_only_when_selected(tmp_path):
    shown = []
    answers = iter(["1", "", "0"])
    updates = []
    app = AvenApp(
        memory_path=tmp_path / "memory.db",
        settings_input=lambda _prompt: next(answers),
        settings_output=shown.append,
        update_runner=lambda: updates.append("called") or "Güncelleme tamamlandı.",
    )

    app.handle("/ayarlar")

    assert updates == ["called"]
    assert any("Güncelleme tamamlandı" in message for message in shown)


def test_settings_update_can_be_cancelled(tmp_path):
    shown = []
    answers = iter(["1", "h", "0"])
    updates = []
    app = AvenApp(
        memory_path=tmp_path / "memory.db",
        settings_input=lambda _prompt: next(answers),
        settings_output=shown.append,
        update_runner=lambda: updates.append("called") or "Güncelleme tamamlandı.",
    )

    app.handle("/ayarlar")

    assert updates == []
    assert any("iptal edildi" in message for message in shown)


def test_settings_can_exit_the_whole_application(tmp_path):
    answers = iter(["3"])
    app = AvenApp(
        memory_path=tmp_path / "memory.db",
        settings_input=lambda _prompt: next(answers),
    )

    response = app.handle("/ayarlar")

    assert app.should_exit is True
    assert "görüşürüz" in response.lower()


def test_direct_update_command_uses_the_same_runner(tmp_path):
    updates = []
    app = AvenApp(
        memory_path=tmp_path / "memory.db",
        update_runner=lambda: updates.append(True) or "Güncelleme tamamlandı.",
    )

    response = app.handle("/güncelle")

    assert updates == [True]
    assert "tamamlandı" in response.lower()


def test_settings_can_toggle_localhost_profile(tmp_path):
    shown = []
    answers = iter(["4", "0"])
    app = AvenApp(
        memory_path=tmp_path / "memory.db",
        device_profile_path=tmp_path / "device_profile.json",
        settings_input=lambda _prompt: next(answers),
        settings_output=shown.append,
    )

    app.handle("/ayarlar")

    assert app.device_profile.localhost_enabled is False
    assert any("localhost" in message.lower() for message in shown)


def test_package_installation_status_points_to_pkg_upgrade(monkeypatch):
    monkeypatch.setenv("AVEN_PACKAGE_MODE", "1")

    status = installation_status()

    assert "pkg upgrade aven" in status


def test_package_update_runs_pkg_refresh_and_upgrade(monkeypatch):
    commands = []

    class Result:
        returncode = 0
        stdout = ""
        stderr = ""

    monkeypatch.setenv("AVEN_PACKAGE_MODE", "1")
    monkeypatch.setattr("aven.settings.shutil.which", lambda name: "/data/data/com.termux/files/usr/bin/pkg" if name == "pkg" else None)
    monkeypatch.setattr(
        "aven.settings.subprocess.run",
        lambda command, **_kwargs: commands.append(command) or Result(),
    )

    result = update_application()

    assert commands == [
        ["pkg", "update", "-y"],
        ["pkg", "install", "-y", "termux-api"],
        ["pkg", "upgrade", "-y", "aven"],
    ]
    assert "tamamlandı" in result.lower()



def test_settings_status_reports_git_install_and_optional_web_dependencies(tmp_path, monkeypatch):
    (tmp_path / ".git").mkdir()
    monkeypatch.setenv("AVEN_LAUNCHER", "custom-launcher")
    monkeypatch.setattr("aven.settings.shutil.which", lambda name: "/usr/bin/git" if name == "git" else None)
    monkeypatch.setattr("aven.settings._web_dependencies_available", lambda: True)
    status = installation_status(tmp_path)
    assert "Güncelleme desteği: açık" in status
    assert "Web araştırması: açık" in status
    assert "custom-launcher" in status

    (tmp_path / ".git").rmdir()
    monkeypatch.setattr("aven.settings.shutil.which", lambda _name: None)
    monkeypatch.setattr("aven.settings._web_dependencies_available", lambda: False)
    status = installation_status(tmp_path)
    assert "kurulum seçimine bağlı" in status
    assert "Web araştırması: kapalı" in status


def test_settings_environment_path_and_web_dependency_detection(monkeypatch, tmp_path):
    monkeypatch.setenv("AVEN_INSTALL_DIR", str(tmp_path))
    assert str(tmp_path) in str(__import__("aven.settings", fromlist=["_default_app_dir"])._default_app_dir())

    monkeypatch.delenv("AVEN_PACKAGE_MODE", raising=False)
    assert not __import__("aven.settings", fromlist=["_package_mode"])._package_mode()
    monkeypatch.setenv("AVEN_PACKAGE_MODE", "1")
    assert __import__("aven.settings", fromlist=["_package_mode"])._package_mode()

    available = {"requests", "bs4"}
    monkeypatch.setattr("aven.settings.importlib.util.find_spec", lambda module: object() if module in available else None)
    assert __import__("aven.settings", fromlist=["_web_dependencies_available"])._web_dependencies_available()
    available.remove("bs4")
    assert not __import__("aven.settings", fromlist=["_web_dependencies_available"])._web_dependencies_available()


def test_package_update_reports_missing_pkg(monkeypatch):
    monkeypatch.setenv("AVEN_PACKAGE_MODE", "1")
    monkeypatch.setattr("aven.settings.shutil.which", lambda _name: None)
    assert "bulunamadı" in update_application()


def test_package_update_stops_on_command_failure_or_execution_error(monkeypatch):
    monkeypatch.setenv("AVEN_PACKAGE_MODE", "1")
    monkeypatch.setattr("aven.settings.shutil.which", lambda name: "/usr/bin/pkg" if name == "pkg" else None)

    class Failed:
        returncode = 1
        stdout = "stdout detail"
        stderr = "stderr detail"

    calls = []
    monkeypatch.setattr("aven.settings.subprocess.run", lambda command, **_kw: calls.append(command) or Failed())
    result = update_application()
    assert "başarısız" in result
    assert "stderr detail" in result
    assert len(calls) == 1

    def raise_oserror(*_a, **_kw):
        raise OSError("spawn failed")
    monkeypatch.setattr("aven.settings.subprocess.run", raise_oserror)
    assert "çalıştırılamadı" in update_application()


def test_non_package_update_validates_termux_prerequisites(tmp_path, monkeypatch):
    import os
    monkeypatch.delenv("AVEN_PACKAGE_MODE", raising=False)
    assert "Termux" in update_application(tmp_path)

    installer = tmp_path / "install.sh"
    installer.write_text("exit 0\n", encoding="utf-8")
    original_name = os.name
    monkeypatch.setattr("aven.settings.os.name", "nt")
    try:
        assert "Termux" in update_application(tmp_path)
    finally:
        monkeypatch.setattr("aven.settings.os.name", original_name)


def test_non_package_update_handles_missing_bash_and_process_errors(tmp_path, monkeypatch):
    import os

    installer = tmp_path / "install.sh"
    installer.write_text("exit 0\n", encoding="utf-8")
    monkeypatch.setattr("aven.settings.os.name", "posix")
    monkeypatch.setattr("aven.settings.shutil.which", lambda name: None if name == "bash" else "/usr/bin/git")
    assert "bash bulunamadı" in update_application(tmp_path)

    monkeypatch.setattr("aven.settings.shutil.which", lambda _name: "/bin/bash")
    monkeypatch.setattr("aven.settings.subprocess.run", lambda *_a, **_kw: (_ for _ in ()).throw(__import__("subprocess").TimeoutExpired("bash", 180)))
    assert "çalıştırılamadı" in update_application(tmp_path)

    class Failed:
        returncode = 2
        stdout = ""
        stderr = ""
    monkeypatch.setattr("aven.settings.subprocess.run", lambda *_a, **_kw: Failed())
    assert "ayrıntı yok" in update_application(tmp_path)

    class Success:
        returncode = 0
        stdout = "updated"
        stderr = ""
    monkeypatch.setattr("aven.settings.subprocess.run", lambda *_a, **_kw: Success())
    assert "yeniden çalıştır" in update_application(tmp_path)


def test_settings_menu_handles_invalid_choice_missing_profile_and_interrupts():
    shown = []
    answers = iter(["unexpected", "4", "0"])
    from aven.settings import SettingsMenu
    menu = SettingsMenu(input_fn=lambda _prompt: next(answers), output_fn=shown.append)
    result = menu.open()
    assert result.exit_app is False
    assert any("Geçersiz seçim" in line for line in shown)
    assert any("kullanılamıyor" in line for line in shown)

    from aven.settings import SettingsMenu
    interrupted = SettingsMenu(input_fn=lambda _prompt: (_ for _ in ()).throw(EOFError()), output_fn=lambda _line: None)
    assert "kapatıldı" in interrupted.open().message


def test_settings_menu_toggle_localhost_and_update_confirmation_interrupt(tmp_path):
    shown = []
    answers = iter(["4", "0"])
    from aven.settings import SettingsMenu
    menu = SettingsMenu(input_fn=lambda _prompt: next(answers), output_fn=shown.append)
    menu.open()
    assert any("Cihaz profili" in line for line in shown)

    interrupted_confirmation = SettingsMenu(
        input_fn=lambda _prompt: "yes",
        output_fn=lambda _line: None,
    )
    # Exercise the affirmative aliases directly without starting a subprocess.
    assert interrupted_confirmation._confirm_update() is True
    cancelled = SettingsMenu(
        input_fn=lambda _prompt: (_ for _ in ()).throw(KeyboardInterrupt()),
        output_fn=lambda _line: None,
    )
    assert cancelled._confirm_update() is False


def test_settings_status_choice_displays_installation_report(tmp_path):
    shown = []
    answers = iter(["2", "0"])
    app = AvenApp(
        memory_path=tmp_path / "memory.db",
        settings_input=lambda _prompt: next(answers),
        settings_output=shown.append,
    )
    app.handle("/ayarlar")
    assert any("Uygulama yolu" in item for item in shown)
