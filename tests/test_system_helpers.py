from __future__ import annotations

import ctypes
import json
from pathlib import Path
from types import SimpleNamespace
import subprocess

import pytest

from aven.developer_mode import DeveloperWorkspace, DeveloperWorkspaceError, MAX_FILE_BYTES
from aven.rebuild_mode import (
    REBUILD_MODE,
    VERIFIED_MODE,
    RebuildModeState,
    RebuildModeStore,
    file_safety_label,
)
from aven.tasks import TaskRunner
from aven.system_info import (
    StartupCapability,
    SystemInfo,
    _capability_line,
    _linux_memory,
    _memory_text,
    _shell_name,
    _turkish_upper,
    _user_name,
    _windows_memory,
    collect_startup_capabilities,
    collect_system_info,
    render_startup_dashboard,
    render_system_info,
)


def test_developer_workspace_initialization_listing_and_existing_project_files(tmp_path):
    workspace = DeveloperWorkspace(tmp_path / "workspace")
    assert workspace.list_projects() == []
    assert "Projeler: 0" in workspace.status()
    assert "Proje hazır" in workspace.init_project("demo")
    project = workspace.projects_root / "demo"
    manifest = project / "project.json"
    main_file = project / "main.py"
    readme = project / "README.md"
    assert json.loads(manifest.read_text(encoding="utf-8"))["entry"] == "main.py"
    assert "Proje hazır." in main_file.read_text(encoding="utf-8")
    workspace.init_project("demo")
    assert workspace.list_projects() == ["demo"]

    manifest.write_text('{"custom": true}', encoding="utf-8")
    main_file.write_text("custom main", encoding="utf-8")
    readme.write_text("custom docs", encoding="utf-8")
    workspace.init_project("demo")
    assert json.loads(manifest.read_text(encoding="utf-8")) == {"custom": True}
    assert main_file.read_text(encoding="utf-8") == "custom main"
    assert readme.read_text(encoding="utf-8") == "custom docs"


@pytest.mark.parametrize("name", ["", "../x", ".hidden", "bad/name", "x" * 65, "başlangıç"])
def test_developer_workspace_rejects_invalid_project_names(tmp_path, name):
    with pytest.raises(DeveloperWorkspaceError):
        DeveloperWorkspace(tmp_path / "root").init_project(name)


def test_developer_workspace_rejects_invalid_paths_and_file_types(tmp_path):
    workspace = DeveloperWorkspace(tmp_path / "root")
    workspace.init_project("demo")
    for relative in ["", "../outside.py", "/tmp/out.py", ".secret.py", "data.exe"]:
        with pytest.raises(DeveloperWorkspaceError):
            workspace.write_file("demo", relative, "content")
    with pytest.raises(DeveloperWorkspaceError, match="bulunamadı"):
        workspace.read_file("missing-project", "main.py")
    with pytest.raises(DeveloperWorkspaceError, match="Dosya bulunamadı"):
        workspace.read_file("demo", "not-created.py")


def test_developer_workspace_prevents_symlink_escape_and_bounds_content(tmp_path):
    workspace = DeveloperWorkspace(tmp_path / "root")
    workspace.init_project("demo")
    project = workspace.projects_root / "demo"
    outside = tmp_path / "outside"
    outside.mkdir()
    link = project / "external"
    try:
        link.symlink_to(outside, target_is_directory=True)
    except OSError:
        pytest.skip("symlink creation is not available")
    with pytest.raises(DeveloperWorkspaceError, match="dışına"):
        workspace.write_file("demo", "external/escape.py", "no")
    with pytest.raises(DeveloperWorkspaceError, match="geçersiz"):
        workspace.write_file("demo", "bad.py", "nul\x00byte")
    with pytest.raises(DeveloperWorkspaceError, match="64 KiB"):
        workspace.write_file("demo", "large.py", "x" * (MAX_FILE_BYTES + 1))
    target = workspace.projects_root / "demo" / "large.py"
    target.write_bytes(b"x" * (MAX_FILE_BYTES + 1))
    with pytest.raises(DeveloperWorkspaceError, match="sınırını"):
        workspace.read_file("demo", "large.py")


def test_developer_workspace_filters_invalid_entries_and_reads_nested_text(tmp_path):
    workspace = DeveloperWorkspace(tmp_path / "root")
    workspace.init_project("demo")
    (workspace.projects_root / "bad name").mkdir()
    (workspace.projects_root / "not-a-dir.txt").write_text("x", encoding="utf-8")
    assert workspace.list_projects() == ["demo"]
    workspace.write_file("demo", "src/nested.py", "print('ok')")
    assert workspace.read_file("demo", "src/nested.py") == "print('ok')"


def test_rebuild_mode_load_save_confirmation_and_idempotence(tmp_path):
    path = tmp_path / "state" / "mode.json"
    store = RebuildModeStore(path)
    assert store.load() == RebuildModeState()
    with pytest.raises(ValueError, match="onay"):
        store.enter_rebuild(confirmed=False)
    state = store.enter_rebuild(confirmed=True)
    assert state.mode == REBUILD_MODE
    assert state.is_rebuild and state.label == "REBUILD MODE"
    assert store.load() == state
    assert store.enter_rebuild(confirmed=False) == state
    assert store.save(RebuildModeState()) == RebuildModeState()
    assert store.load().label == "VERIFIED MODE"
    assert RebuildModeState(mode="unknown").is_rebuild is False


@pytest.mark.parametrize("raw", ["{broken", "[]", '{"mode":"unknown"}', '{"mode":"rebuild","entered_at":"bad"}'])
def test_rebuild_mode_load_recovers_from_invalid_or_partial_json(tmp_path, raw):
    path = tmp_path / "state.json"
    path.write_text(raw, encoding="utf-8")
    state = RebuildModeStore(path).load()
    if '"mode":"rebuild"' in raw:
        assert state.mode == REBUILD_MODE and state.entered_at == 0.0
    else:
        assert state == RebuildModeState()


@pytest.mark.parametrize(
    ("name", "label"),
    [
        ("memory.db", "CORE - SİLME"),
        ("profile.json", "CORE - SİLME"),
        ("ordinary.db", "LOCAL - YEDEKLE"),
        ("ordinary.log", "LOCAL - YEDEKLE"),
        ("requirements.txt", "CORE - DİKKAT"),
        ("readme.md", "LOCAL - DÜZENLENEBİLİR"),
    ],
)
def test_file_safety_labels_are_explicit_and_non_mutating(tmp_path, name, label):
    target = tmp_path / name
    target.write_text("keep", encoding="utf-8")
    assert file_safety_label(target)[0] == label
    assert target.read_text(encoding="utf-8") == "keep"


def test_file_safety_label_protects_aven_directory(tmp_path):
    target = tmp_path / ".aven" / "other.json"
    assert file_safety_label(target)[0] == "CORE - SİLME"


def test_task_runner_allowlist_pending_approve_reject_and_opener_errors(tmp_path):
    opened = []
    runner = TaskRunner(opener=opened.append)
    assert "izin verilen görevler" in runner.propose("rm -rf /")
    assert not runner.has_pending
    assert "Onay bekleyen" in runner.approve()
    folder = tmp_path / "folder"
    folder.mkdir()
    file_path = tmp_path / "file.txt"
    file_path.write_text("x", encoding="utf-8")
    assert "bulunamadı" in runner.propose(f"klasör aç {tmp_path / 'missing'}")
    assert "yalnızca klasör" in runner.propose(f"klasör aç {file_path}")
    assert "Onay bekleniyor" in runner.propose(f'klasör aç "{folder}"')
    assert runner.has_pending
    assert "iptal edildi" in runner.reject()
    assert not runner.has_pending
    assert "bekleyen görev" in runner.reject()
    runner.propose(f"klasör aç {folder}")
    assert "Klasör açılıyor" in runner.approve()
    assert opened == [folder.resolve()]
    assert not runner.has_pending

    failing = TaskRunner(opener=lambda _: (_ for _ in ()).throw(OSError("denied")))
    failing.propose(f"klasör aç {folder}")
    assert "Klasör açılamadı: denied" == failing.approve()


def test_task_runner_system_status_and_invalid_subcommands(tmp_path):
    runner = TaskRunner(opener=lambda _: None)
    assert "Aven 9.0 Flash" in runner.propose("sistem durumu")
    assert "izin verilen görevler" in runner.propose("klasör liste")
    assert "izin verilen görevler" in runner.propose("klasör aç")


def test_platform_directory_openers_use_platform_specific_commands(monkeypatch, tmp_path):
    import aven.tasks as tasks

    opened = []
    monkeypatch.setattr(tasks, "os", SimpleNamespace(name="nt", startfile=lambda path: opened.append(("win", path))))
    tasks._open_directory(tmp_path)
    assert opened == [("win", str(tmp_path))]

    monkeypatch.setattr(tasks, "os", SimpleNamespace(name="nt"))
    with pytest.raises(OSError, match="Windows"):
        tasks._open_directory(tmp_path)

    calls = []
    monkeypatch.setattr(tasks, "os", SimpleNamespace(name="posix"))
    monkeypatch.setattr(tasks, "sys", SimpleNamespace(platform="darwin"))
    monkeypatch.setattr(tasks.subprocess, "Popen", lambda args: calls.append(args))
    tasks._open_directory(tmp_path)
    assert calls == [["open", str(tmp_path)]]

    monkeypatch.setattr(tasks, "sys", SimpleNamespace(platform="linux"))
    tasks._open_directory(tmp_path)
    assert calls[-1] == ["xdg-open", str(tmp_path)]


def test_windows_memory_success_and_safe_failure(monkeypatch):
    import aven.system_info as module

    monkeypatch.setattr(module, "os", SimpleNamespace(name="nt"))
    class Kernel:
        def GlobalMemoryStatusEx(self, pointer):
            status = pointer._obj
            status.ullTotalPhys = 8 * 1024**3
            status.ullAvailPhys = 3 * 1024**3
            return 1
    monkeypatch.setattr(module.ctypes, "windll", SimpleNamespace(kernel32=Kernel()), raising=False)
    assert _windows_memory() == "5.0 / 8.0 GB"

    class BrokenKernel:
        def GlobalMemoryStatusEx(self, pointer):
            raise OSError("probe denied")
    monkeypatch.setattr(module.ctypes, "windll", SimpleNamespace(kernel32=BrokenKernel()), raising=False)
    assert _windows_memory() is None


def test_linux_memory_handles_missing_malformed_and_valid_meminfo(monkeypatch):
    import aven.system_info as module

    class FakePath:
        content = ""
        present = True
        def __init__(self, value):
            self.value = value
        def exists(self):
            return self.present
        def read_text(self, **kwargs):
            if self.content == "OSError":
                raise OSError("denied")
            return self.content

    monkeypatch.setattr(module, "Path", FakePath)
    FakePath.present = False
    assert _linux_memory() is None
    FakePath.present = True
    FakePath.content = "OSError"
    assert _linux_memory() is None
    FakePath.content = "MemTotal: 1048576 kB\nMemAvailable: 524288 kB\n"
    assert _linux_memory() == "0.5 / 1.0 GB"
    FakePath.content = "MemTotal: 3 kB\nMemAvailable: broken kB\n"
    assert _linux_memory() is None
    FakePath.content = "MemTotal: 3 kB\n"
    assert _linux_memory() is None


def test_memory_shell_and_user_fallbacks(monkeypatch):
    import aven.system_info as module

    monkeypatch.setattr(module, "os", SimpleNamespace(name="nt", environ={"PSModulePath": "x", "COMSPEC": "C:/cmd.exe"}))
    assert _shell_name() == "PowerShell"
    monkeypatch.setattr(module, "os", SimpleNamespace(name="nt", environ={"COMSPEC": "C:/cmd.exe"}))
    assert _shell_name() == "cmd.exe"
    monkeypatch.setattr(module, "os", SimpleNamespace(name="posix", environ={"SHELL": "/bin/zsh"}))
    assert _shell_name() == "zsh"
    monkeypatch.setattr(module.getpass, "getuser", lambda: "")
    assert _user_name() == "yerel"
    monkeypatch.setattr(module.getpass, "getuser", lambda: (_ for _ in ()).throw(OSError("no user")))
    assert _user_name() == "yerel"
    assert _memory_text() != ""


def test_collect_system_info_and_startup_capabilities(monkeypatch, tmp_path):
    import aven.system_info as module

    monkeypatch.setattr(module.platform, "system", lambda: "Linux")
    monkeypatch.setattr(module.platform, "release", lambda: "test")
    monkeypatch.setattr(module.platform, "machine", lambda: "arm64")
    monkeypatch.setattr(module.platform, "python_version", lambda: "3.13")
    monkeypatch.setattr(module.os, "cpu_count", lambda: 4)
    monkeypatch.setattr(module.shutil, "get_terminal_size", lambda default: SimpleNamespace(columns=88, lines=24))
    monkeypatch.setattr(module, "_memory_text", lambda: "1.0 / 4.0 GB")
    monkeypatch.setattr(module, "_shell_name", lambda: "bash")
    info = collect_system_info()
    assert info.platform == "Linux test arm64"
    assert info.terminal == "88x24"
    assert info.cpu == "4 logical çekirdek"

    monkeypatch.setattr(module.Path, "home", lambda: tmp_path)
    (tmp_path / ".aven").mkdir()
    monkeypatch.setattr(module, "web_dependencies_available", lambda: True)
    caps = collect_startup_capabilities(command_finder=lambda name: name if name.startswith("termux-") else None)
    assert [c.state for c in caps] == ["HAZIR", "HAZIR", "HAZIR", "AKTİF"]

    (tmp_path / ".aven").rmdir()
    monkeypatch.setattr(module, "web_dependencies_available", lambda: False)
    monkeypatch.setattr(module.os, "access", lambda *_: False)
    missing = collect_startup_capabilities(command_finder=lambda _: None)
    assert missing[0].state == "SINIRLI"
    assert missing[1].state == "EKSİK"
    assert missing[2].state == "OPSİYONEL"
    assert collect_startup_capabilities(command_finder=lambda _: (_ for _ in ()).throw(OSError("finder")))[2].state == "OPSİYONEL"


def test_system_info_rendering_preserves_turkish_labels_and_rebuild_device():
    info = SystemInfo("Android", "3.13", "bash", "80x24", "8 logical", "2 / 4 GB", "web")
    caps = (
        StartupCapability("Ağ & arama", "HAZIR", "provider"),
        StartupCapability("Durum", "ÖZEL", "unknown state"),
    )
    plain = render_startup_dashboard(info, caps, color=False, terminal_width=30)
    assert "AĞ & ARAMA" in plain
    assert "REBUILD MODE" not in plain
    rebuild = render_startup_dashboard(
        info, caps, engine_name="Nova", mode_label="REBUILD MODE",
        device_name="Pixel", user_name="Deniz", color=True,
    )
    assert "Cihaz: Pixel" in rebuild
    assert "Kullanıcı: Deniz" in rebuild
    assert "\x1b[" in rebuild
    assert "\x1b[" in render_system_info(info, color=True)
    assert render_system_info(info, color=False).startswith("Aven 9.0 Flash")
    assert _capability_line(StartupCapability("Wi-Fi", "özel", "x"), True).count("\x1b[") > 0
    assert _turkish_upper("wifi ı") == "WİFİ I"
