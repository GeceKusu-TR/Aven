# Aven 6.0 Foundation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add profile tuning, safe module routing, and shared terminal-localhost session state while preserving Aven 5.0 behavior.

**Architecture:** Keep the existing `AvenApp` as the composition root. Add a small device-profile store for defaults, a protocol-based in-process module router, and a SQLite-backed session snapshot shared by app instances. External plugin manifests remain descriptive only.

**Tech Stack:** Python 3.10+, standard library, SQLite, pytest, existing Termux-compatible code.

**Spec:** `docs/superpowers/specs/aven-6-foundation.md`

## Global Constraints

- No external LLM, paid API, model download, root, or Magisk integration.
- Existing commands and injected test doubles remain compatible.
- External plugin code is never imported or executed.
- Persisted Aven state stays under `~/.aven`.
- Every behavior change follows a failing test first.

## Review Focus

- A low-CPU device must receive conservative search/cache defaults.
- A manually supplied profile or constructor value must not be overwritten by auto-tuning.
- An unknown or manifest-only module must not execute arbitrary code.
- Two Aven processes must see the same history/topic after one process writes.
- Clearing one session must remove shared context instead of restoring stale data.

---

### Task 1: Device Profile Tuning

**Files:**
- Create: `aven/device_profile.py`
- Modify: `aven/cli.py`, `aven/settings.py`, `aven/sources.py`
- Test: `tests/test_device_profile.py`, `tests/test_settings.py`, `tests/test_cli_commands.py`

**Interfaces:**
- `DeviceProfileStore(path).load_or_create() -> DeviceProfile`
- `DeviceProfileStore.toggle_localhost() -> DeviceProfile`
- `AvenApp(device_profile_path=None, device_profile=None)`
- `WebSearchSource(max_results=...)`

- [x] Write failing tests for tier defaults, JSON persistence, and localhost toggle.
- [x] Run the focused tests and confirm the missing profile interfaces fail.
- [x] Implement deterministic profile detection and atomic JSON writes.
- [x] Apply profile defaults to the default web source/cache while preserving explicit values.
- [x] Add the settings-menu toggle and run focused plus full tests.
- [x] Commit `feat: add device profile tuning`

### Task 2: Safe Module Contract

**Files:**
- Create: `aven/module_contract.py`
- Modify: `aven/commands.py`, `aven/cli.py`, `aven/plugins.py`, `aven/web_server.py`
- Test: `tests/test_module_contract.py`, `tests/test_plugins.py`, `tests/test_cli_commands.py`, `tests/test_web_server.py`

**Interfaces:**
- `ModuleRouter.register(module) -> None`
- `ModuleRouter.dispatch(command, args) -> ModuleResult | None`
- `AvenApp(module_router=None)`

- [x] Write failing tests for an explicitly registered module and a rejected duplicate/unsafe module.
- [x] Run the focused tests and confirm unknown commands cannot dispatch yet.
- [x] Implement the protocol, bounded result, and router.
- [x] Preserve metadata-only plugin discovery and expose command/provider metadata safely.
- [x] Route unknown slash commands through the registered router only, then run the suite.
- [x] Commit `feat: add safe module contract`

### Task 3: Shared Session and Status

**Files:**
- Modify: `aven/memory.py`, `aven/session.py`, `aven/cli.py`, `aven/web_server.py`
- Test: `tests/test_memory.py`, `tests/test_session.py`, `tests/test_cli_commands.py`, `tests/test_web_server.py`

**Interfaces:**
- `MemoryStore.save_session_snapshot(topic, sources) -> None`
- `MemoryStore.load_session_snapshot() -> tuple[str | None, list[SourceDocument]]`
- `MemoryStore.clear_session_snapshot() -> None`
- `AvenApp.sync_shared_session() -> None`

- [x] Write failing tests proving a second app instance sees history/topic and clear removes it.
- [x] Run the focused tests and confirm session snapshots are not persisted yet.
- [x] Add transactional SQLite snapshot storage and bounded session replacement.
- [x] Sync before terminal handling and web status reads; persist after research and clear.
- [x] Run full tests, compile checks, and a localhost API smoke test.
- [x] Commit `feat: synchronize terminal and localhost session`

### Task 4: 6.0 Verification and Android Smoke Test

**Files:**
- Modify: `README.md`, `aven/__init__.py`, version display files only if the implementation is ready.
- Test: full suite and connected Termux smoke test.

- [ ] Run `pytest -q`, `compileall`, and `git diff --check`.
- [ ] Push the completed foundation to GitHub.
- [ ] Update the connected phone and verify `/durum`, a module command, and a shared-session behavior.
- [ ] Document any device-side limitation instead of claiming it works.
