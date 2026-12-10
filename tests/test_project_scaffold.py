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
