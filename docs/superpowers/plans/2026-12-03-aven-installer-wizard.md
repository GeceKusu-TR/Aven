# Aven Installer Wizard Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the manual Termux setup/update flow with a NetoApps Aven installation wizard, a PATH launcher, selectable installation components, and an in-app settings menu.

**Architecture:** Keep Aven as a local terminal application with no server, model, or API. Add a shell installer that copies or downloads the repository into a stable user directory, installs only selected Termux packages, and creates an `aven` launcher. Add a small Python settings controller that runs inside the existing CLI and delegates update/install actions to the launcher scripts without changing the research engine.

**Tech Stack:** POSIX shell compatible with Termux, Python 3.10+, existing standard-library CLI, `requests`, `beautifulsoup4`, `pytest` for development verification.

**Spec:** User request for a "NetoApps Aven Sihirbazı" installer, selectable packages at first install, and an Aven settings area with update and exit actions.

## Global Constraints

- No LLM, model download, server, paid API, or new runtime service.
- Core Aven must remain usable from a single `aven` command after installation.
- Python and the Aven package are required; web dependencies, Git update support, and development tools are selectable.
- The installer must be rerunnable and must not overwrite the user's `.aven` profile or SQLite memory.
- Update actions must use `git pull --ff-only` and must never execute arbitrary user input as a shell command.
- Existing Windows behavior and current test suite must remain compatible.

## Review Focus

- Running the installer from a cloned checkout and from a downloaded shell stream must both resolve a usable application directory.
- Selecting only the core component must install without `requests` or BeautifulSoup and report web research as disabled rather than crashing.
- Declining Git must still produce a working launcher, while the settings menu explains that update support is unavailable.
- Re-running installation must preserve `$HOME/.aven/profile.json` and `$HOME/.aven/memory.db`.
- Settings input must handle empty, invalid, update, and exit choices without trapping the terminal in a loop.

### Task 1: Add the installer contract tests

**Files:**
- Create: `tests/test_installer.py`
- Modify: `tests/test_project_scaffold.py`

**Interfaces:**
- Consumes: shell script text and installer helper functions if extracted.
- Produces: assertions for component selection, launcher creation, rerun safety, and required distribution files.

- [ ] **Step 1: Write failing tests**

  Assert that `install.sh` exists, contains the NetoApps wizard title, exposes core/web/update/dev choices, creates an `aven` launcher, and preserves user data paths. Add a focused helper-level test for parsing `y`/`n` selections if the shell logic is exposed as a pure Python helper.

- [ ] **Step 2: Run the focused tests and verify they fail**

  Run: `.venv\Scripts\python.exe -m pytest tests\test_installer.py tests\test_project_scaffold.py -q`

  Expected: FAIL because the installer and launcher are not present.

### Task 2: Implement the Termux installer wizard

**Files:**
- Create: `install.sh`
- Create: `aven_launcher.sh`
- Modify: `.gitignore`

**Interfaces:**
- Consumes: current checkout or GitHub repository URL, `pkg`, `python`, `pip`, optional `git`.
- Produces: stable install directory at `$HOME/.aven/app`, launcher at `$PREFIX/bin/aven`, selectable component installation, and an idempotent `--update` path.

- [ ] **Step 1: Implement the wizard shell flow**

  Print `NetoApps Aven Sihirbazı`, detect Termux, ask for web research, update support, developer tools, and immediate launch. Always install the required Python runtime; only append optional package names when selected. Use `pkg install -y` and `python -m pip install --progress-bar off`.

- [ ] **Step 2: Implement source acquisition and stable launcher creation**

  When run inside a checkout, copy/sync the project to `$HOME/.aven/app`; when run without a checkout, download the repository archive or clone it using the selected Git support. Write an `aven` launcher that changes to the stable app directory and executes `python -m aven`.

- [ ] **Step 3: Implement update mode and preservation rules**

  Make `install.sh --update` update only the app checkout and dependencies, never delete `$HOME/.aven/profile.json` or `$HOME/.aven/memory.db`, and recreate the launcher safely.

- [ ] **Step 4: Run shell syntax and focused tests**

  Run: `bash -n install.sh aven_launcher.sh` and the focused pytest command; expected syntax success and passing installer contract tests.

### Task 3: Add the in-app settings menu

**Files:**
- Create: `aven/settings.py`
- Modify: `aven/commands.py`
- Modify: `aven/cli.py`
- Modify: `aven/__main__.py`
- Create: `tests/test_settings.py`
- Modify: `tests/test_cli_commands.py`

**Interfaces:**
- Consumes: `AvenApp`, `Command`, `subprocess`/launcher path, injected input and output functions.
- Produces: `/ayarlar`, `/güncelle`, `/update`, settings status, update support status, and clean exit.

- [ ] **Step 1: Write failing settings tests**

  Assert that `/ayarlar` shows update, install status, and exit choices; invalid input is handled; injected update callbacks are called only for update; and selecting exit sets `should_exit`.

- [ ] **Step 2: Run focused tests and verify failure**

  Run: `.venv\Scripts\python.exe -m pytest tests\test_settings.py tests\test_cli_commands.py -q`

  Expected: FAIL because the settings route and controller are absent.

- [ ] **Step 3: Implement the controller and command routes**

  Add a menu loop with injectable `input`/`print` functions so tests do not depend on a real terminal. Detect the installed launcher and app directory, expose update only when supported, and route `/ayarlar` and `/güncelle` through the same safe callback.

- [ ] **Step 4: Wire the main loop and help text**

  Pass the terminal input/output functions into `AvenApp`, add the commands to help, and keep the normal conversation loop unchanged.

### Task 4: Documentation, device smoke test, and full verification

**Files:**
- Modify: `README.md`
- Modify: `ANDROID.md`
- Modify: `termux_setup.sh`
- Modify: `termux_update.sh`

- [ ] **Step 1: Document the one-command flow**

  Document the curl installer, the wizard choices, the resulting `aven` command, `/ayarlar`, `/güncelle`, and `/çık`. Keep legacy scripts as compatibility wrappers with clear deprecation text.

- [ ] **Step 2: Run full verification**

  Run: `.venv\Scripts\python.exe -m pytest -q`, `.venv\Scripts\python.exe -m compileall -q aven main.py scripts`, `git diff --check`, and shell syntax checks.

- [ ] **Step 3: Test on the connected Android device**

  Pull the branch, run the installer in non-destructive/update mode, launch `aven`, open `/ayarlar`, verify the menu, run a real `/ara Ankara`, and confirm `/çık` exits cleanly.
