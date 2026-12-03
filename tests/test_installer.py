from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_termux_installer_exposes_the_netoapps_wizard_and_component_choices():
    installer = (ROOT / "install.sh").read_text(encoding="utf-8")

    assert "NetoApps Aven Sihirbazı" in installer
    assert "Web araştırması" in installer
    assert "Güncelleme desteği" in installer
    assert "Geliştirici araçları" in installer
    assert "--update" in installer
    assert "AVEN_ROOT" in installer
    assert "INSTALL_DIR" in installer


def test_launcher_runs_the_stable_installation_with_one_command():
    launcher = (ROOT / "aven_launcher.sh").read_text(encoding="utf-8")

    assert "python -m aven" in launcher
    assert "exec" in launcher
    assert "$HOME/.aven/app" in launcher


def test_distribution_docs_describe_the_one_command_launcher():
    android = (ROOT / "ANDROID.md").read_text(encoding="utf-8")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")

    assert "install.sh" in android
    assert "aven" in android
    assert "/ayarlar" in readme
