def test_aven_exposes_current_version():
    import aven

    assert aven.__version__ == "6.0.0"


def test_runtime_and_development_requirements_are_separate():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    runtime = (root / "requirements.txt").read_text(encoding="utf-8")
    development = (root / "requirements-dev.txt").read_text(encoding="utf-8")

    assert "requests" in runtime
    assert "beautifulsoup4" in runtime
    assert "pytest" not in runtime
    assert "pytest" in development


def test_termux_distribution_files_are_present():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]

    assert (root / ".gitignore").exists()
    assert (root / "install.sh").exists()
    assert (root / "quick_install.sh").exists()
    assert (root / "aven_launcher.sh").exists()
    assert (root / "termux_setup.sh").exists()
    assert (root / "termux_update.sh").exists()
    assert "install.sh" in (root / "termux_setup.sh").read_text(
        encoding="utf-8"
    )


def test_aven_link_project_and_clone_guide_are_present():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    android_project = root / "android" / "aven-link"

    assert (android_project / "gradlew").exists()
    assert (android_project / "gradlew.bat").exists()
    assert (android_project / "app" / "src" / "main" / "AndroidManifest.xml").exists()
    assert (root / "AVEN_LINK.md").exists()
    assert (root / "scripts" / "build_aven_link.ps1").exists()
    assert (root / "scripts" / "build_aven_link.sh").exists()
    assert (root / ".github" / "workflows" / "aven-link.yml").exists()

    gitignore = (root / ".gitignore").read_text(encoding="utf-8")
    assert "android/**/build/" in gitignore
    assert "android/**/local.properties" in gitignore


def test_aven_link_branding_asset_and_splash_are_present():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    android_root = root / "android" / "aven-link" / "app" / "src" / "main"
    activity = (
        android_root / "java" / "tr" / "netoapps" / "avenlink" / "MainActivity.java"
    ).read_text(encoding="utf-8")

    assert (android_root / "res" / "drawable" / "aven_link_logo.png").exists()
    assert "buildSplashView" in activity
    assert "aven_link_logo" in activity
    assert "Ayarlar / Aven kurulum ipucu" in activity
