# Termux Install Flow Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make the Aven Termux wizard collect all component choices before installation, install the selected components once, then reopen Aven in a fresh Termux session without post-install prompts.

**Architecture:** Keep the package-repository fast path and source fallback, but share one selection contract through environment variables. Add a small Termux `RUN_COMMAND` restart helper with a safe activity fallback; allow `AVEN_NO_RESTART=1` for tests and maintenance.

**Tech Stack:** POSIX shell, Termux `pkg`, Python/pytest static installer tests, Termux `am` service intent.

**Spec:** User request in the active conversation.

## Global Constraints

- The wizard asks for component choices before package installation starts.
- Selected packages and Python dependencies finish before the final restart.
- A normal fresh install starts Aven in a new Termux session and does not ask for packages again.
- `AVEN_NO_RESTART=1` keeps automated and maintenance runs non-interactive.
- Termux:API is optional and still requires the separate Termux:API Android companion app.

## Review Focus

- Package-repository success: choices happen before the first `pkg` installation and the new session opens once.
- Repository fallback: the same choices reach `install.sh` without a second wizard.
- Non-interactive mode: defaults remain deterministic and do not block on `/dev/tty`.
- Existing update mode: updates do not unexpectedly restart the terminal.
- Older or restricted Termux builds: failed `RUN_COMMAND` falls back to opening the Termux activity without reinstalling packages.

### Task 1: Installer contract tests

**Files:**
- Modify: `tests/test_installer.py`

- [ ] Add static tests for selection ordering, choice propagation, Termux:API package selection, and restart safeguards.
- [ ] Run the focused tests and confirm they fail because the new markers and behavior do not exist.

### Task 2: Wizard selection and restart behavior

**Files:**
- Modify: `quick_install.sh`
- Modify: `install.sh`

- [ ] Move component selection into a preflight phase and make optional installation consume those saved choices.
- [ ] Propagate choices to the source fallback and persist the API choice in the install config.
- [ ] Add a guarded `RUN_COMMAND` restart helper and activity fallback.
- [ ] Restart only after a fresh installation has completed and only when launching is enabled.

### Task 3: Verification

**Files:**
- No source changes.

- [ ] Run the complete pytest suite, shell syntax checks, and `git diff --check`.
- [ ] Verify the Termux `RUN_COMMAND` path on the connected phone with a harmless command.
- [ ] Commit and push the verified changes.
