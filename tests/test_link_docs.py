from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_aven_link_guide_contains_clone_build_and_pairing_steps():
    guide = (ROOT / "AVEN_LINK.md").read_text(encoding="utf-8")

    required_fragments = (
        "https://github.com/GeceKusu-TR/Aven.git",
        "git clone",
        "cd Aven",
        "Aven Telefon",
        "aven serve",
        "X-Aven-Token",
        "gradlew.bat :app:assembleDebug",
        "adb install -r",
        "no cloud",
    )

    for fragment in required_fragments:
        assert fragment.lower() in guide.lower(), fragment


def test_android_workflow_runs_tests_and_uploads_release_apk():
    workflow = (ROOT / ".github" / "workflows" / "aven-link.yml").read_text(
        encoding="utf-8"
    )

    assert "gradlew" in workflow
    assert ":app:test" in workflow
    assert ":app:assembleRelease" in workflow
    assert "upload-artifact" in workflow
    assert "app-release-unsigned.apk" in workflow
    assert "packages: platform-tools" in workflow
    assert "packages: tools platform-tools" not in workflow


def test_aven_link_guide_explains_tokenless_termux_install():
    guide = (ROOT / "AVEN_LINK.md").read_text(encoding="utf-8")

    for fragment in (
        "quick_install.sh",
        "curl -fsSL",
        "aven serve",
        "http://127.0.0.1:8765",
        "token gerekmez",
    ):
        assert fragment.lower() in guide.lower(), fragment
