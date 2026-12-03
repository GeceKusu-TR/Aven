from aven.cli import AvenApp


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
    answers = iter(["1", "0"])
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
