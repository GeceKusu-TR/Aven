from pathlib import Path
import json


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


def test_quick_installer_bootstraps_the_wizard_without_a_checkout():
    bootstrap = (ROOT / "quick_install.sh").read_text(encoding="utf-8")

    assert "install.sh" in bootstrap
    assert "mktemp" in bootstrap
    assert "pkg install -y curl" in bootstrap
    assert "curl -fsSL" in bootstrap
    assert 'bash "$installer_file"' in bootstrap
    assert "cd Aven" not in bootstrap


def test_quick_installer_can_use_the_termux_package_repository():
    bootstrap = (ROOT / "quick_install.sh").read_text(encoding="utf-8")

    assert "AVEN_PACKAGE_REPO" in bootstrap
    assert "sources.list.d" in bootstrap
    assert "aven.list" in bootstrap
    assert "pkg install -y aven" in bootstrap
    assert "Web araştırması" in bootstrap
    assert "Geliştirici araçları" in bootstrap
    assert "python-pip" in bootstrap
    assert "quick installer" in bootstrap


def test_android_docs_prefer_the_quick_installer():
    android = (ROOT / "ANDROID.md").read_text(encoding="utf-8")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")

    assert "quick_install.sh" in android
    assert "quick_install.sh" in readme


def test_termux_package_build_and_publish_workflow_are_present():
    builder = (ROOT / "scripts" / "build_termux_repo.sh").read_text(encoding="utf-8")
    manifest = json.loads(
        (ROOT / "packaging" / "termux" / "manifest.json").read_text(
            encoding="utf-8"
        )
    )
    workflow = (ROOT / ".github" / "workflows" / "termux-repo.yml").read_text(
        encoding="utf-8"
    )

    assert manifest["control"]["Package"] == "aven"
    assert "share/aven/requirements-dev.txt" in manifest["data_files"]
    assert "share/aven/data" in manifest["data_files"]
    assert 'cp -R "$ROOT/data" "$FILES_DIR/data"' in builder
    assert "stable main" in builder
    assert "termux-repo" in workflow
    assert "contents: write" in workflow
