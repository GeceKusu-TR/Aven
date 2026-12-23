import json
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


def test_quick_installer_rejects_a_package_without_link_api():
    bootstrap = (ROOT / "quick_install.sh").read_text(encoding="utf-8")

    assert "package_has_link_api" in bootstrap
    assert 'grep -Fq "/api/link/health"' in bootstrap
    assert "güncel kaynak kurulumuna geçiliyor" in bootstrap


def test_quick_installer_collects_choices_before_package_installation():
    bootstrap = (ROOT / "quick_install.sh").read_text(encoding="utf-8")

    assert "select_components" in bootstrap
    assert bootstrap.index("select_components") < bootstrap.index("pkg update -y")
    assert "AVEN_WEB_SELECTED" in bootstrap
    assert "AVEN_DEV_SELECTED" in bootstrap
    assert "AVEN_API_SELECTED" in bootstrap


def test_quick_installer_passes_choices_to_the_source_fallback():
    bootstrap = (ROOT / "quick_install.sh").read_text(encoding="utf-8")

    assert "AVEN_SELECTIONS_PRESET" in bootstrap
    assert 'bash "$installer_file"' in bootstrap
    for variable in (
        "AVEN_WEB_SELECTED",
        "AVEN_GIT_SELECTED",
        "AVEN_DEV_SELECTED",
        "AVEN_API_SELECTED",
    ):
        assert variable in bootstrap


def test_installers_offer_termux_api_and_guard_the_final_restart():
    bootstrap = (ROOT / "quick_install.sh").read_text(encoding="utf-8")
    installer = (ROOT / "install.sh").read_text(encoding="utf-8")

    assert "Termux:API" in bootstrap
    assert "termux-api" in bootstrap
    assert "Termux:API" in installer
    assert "termux-api" in installer
    for script in (bootstrap, installer):
        assert "restart_termux_session" in script
        assert "com.termux.RUN_COMMAND" in script
        assert "AVEN_NO_RESTART" in script


def test_aven_10_installs_required_android_and_model_runtime_dependencies():
    installer = (ROOT / "install.sh").read_text(encoding="utf-8")
    bootstrap = (ROOT / "quick_install.sh").read_text(encoding="utf-8")

    assert "Aven 10.0 ses" in installer
    assert "API_SELECTED=1" in installer
    assert "Aven 10.0 ses" in bootstrap
    assert "api_selected=1" in bootstrap


def test_restart_flow_enables_termux_external_command_property():
    for name in ("quick_install.sh", "install.sh"):
        script = (ROOT / name).read_text(encoding="utf-8")

        assert "allow-external-apps" in script
        assert "termux.properties" in script


def test_restart_failure_still_launches_aven_without_reinstalling():
    bootstrap = (ROOT / "quick_install.sh").read_text(encoding="utf-8")
    installer = (ROOT / "install.sh").read_text(encoding="utf-8")

    assert 'exec "${PREFIX}/bin/aven"' in bootstrap
    assert 'exec "$LAUNCHER_PATH"' in installer


def test_fresh_install_restarts_only_after_dependencies_and_launcher_are_ready():
    installer = (ROOT / "install.sh").read_text(encoding="utf-8")
    restart_call = installer.index("if ! restart_termux_session")

    assert restart_call > installer.index("install_selected_dependencies")
    assert restart_call > installer.index("create_launcher")
    assert 'MODE" = "install"' in installer


def test_android_docs_prefer_the_quick_installer():
    android = (ROOT / "ANDROID.md").read_text(encoding="utf-8")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")

    assert "quick_install.sh" in android
    assert "quick_install.sh" in readme


def test_termux_package_build_and_publish_workflow_are_present():
    builder = (ROOT / "scripts" / "build_termux_repo.sh").read_text(encoding="utf-8")
    workflow_text = (ROOT / ".github" / "workflows" / "termux-repo.yml").read_text(
        encoding="utf-8"
    )
    manifest = json.loads(
        (ROOT / "packaging" / "termux" / "manifest.json").read_text(
            encoding="utf-8"
        )
    )
    workflow = (ROOT / ".github" / "workflows" / "termux-repo.yml").read_text(
        encoding="utf-8"
    )

    assert manifest["control"]["Package"] == "aven"
    assert {"llama-cpp", "termux-api"}.issubset(
        set(manifest["control"]["Depends"])
    )
    assert "share/aven/requirements-dev.txt" in manifest["data_files"]
    assert "share/aven/data" in manifest["data_files"]
    assert "share/aven/web" in manifest["data_files"]
    assert 'cp -R "$ROOT/data" "$FILES_DIR/data"' in builder
    assert 'cp -R "$ROOT/web" "$FILES_DIR/web"' in builder
    assert "AVEN_PACKAGE_VERSION: 10.0.0-${{ github.run_number }}" in workflow_text
    assert "stable main" in builder
    assert "termux-repo" in workflow
    assert "contents: write" in workflow


def test_python_install_exposes_aven_command_and_bundles_web_panel():
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")

    assert "[project.scripts]" in pyproject
    assert 'aven = "aven.__main__:main"' in pyproject
    assert "[tool.setuptools.packages.find]" in pyproject
    assert 'include = ["aven*", "data*", "web*"]' in pyproject
    assert "[tool.setuptools.package-data]" in pyproject
    assert 'data = ["*.json", "*.ansi"]' in pyproject
    assert 'web = ["*.html", "*.css", "*.js"]' in pyproject
    assert (ROOT / "data" / "__init__.py").exists()
    assert (ROOT / "web" / "__init__.py").exists()


def test_recovery_release_publishes_the_qwen_model_bundle():
    workflow = (ROOT / ".github/workflows/release-build.yml").read_text(
        encoding="utf-8"
    )
    release = (ROOT / ".github/workflows/release.yml").read_text(encoding="utf-8")
    assert "github.ref_name == 'v10.0.0'" in workflow
    assert "aven-10.0-fast.avn" in workflow
    assert "sha256sum" in workflow
    assert "Download pinned Qwen3-1.7B Q4 model" in workflow
    assert "--model-shards" in workflow
    assert "Aven 10.0" in release
    assert "files: dist/*" in release
