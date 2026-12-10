# Aven Link and Clone Guide Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a native Aven Link Android companion, a safe local JSON link protocol in Aven Core, and a complete GitHub clone/build/install guide.

**Architecture:** Aven Core remains the Python/Termux server and exposes a bounded, token-protected link API through the existing HTTP server. Aven Link is a standalone Java Android app that reads Android-native device/media state, posts status, receives media commands and sends Aven chat messages. The first release uses localhost or an explicitly enabled LAN address and no cloud service.

**Tech Stack:** Python 3.10+, standard-library HTTP/JSON/threading, pytest, Java Android app, Android SDK API 35, `BatteryManager`, `ActivityManager`, `MediaStore`, `MediaPlayer`, GitHub Actions.

**Spec:** `docs/superpowers/specs/aven-link.md`

## Global Constraints

- Termux:API is optional for Aven Link; the Android companion must use native Android APIs for its declared capabilities.
- The core must require a token for every non-loopback link request.
- Link payloads are bounded JSON; companion input must never become shell input.
- Device names must use the `Aven` prefix.
- No root, Magisk module, cloud relay or silent APK installation.
- SMS, WhatsApp and other third-party messaging are out of scope for the first release.
- Existing Aven terminal, localhost and NetOps behavior must remain compatible.

## Review Focus

- A LAN request without `X-Aven-Token` must be rejected with HTTP 401; test in Task 1.
- A malformed or oversized link payload must not reach `AvenApp.handle`; test in Task 1.
- A companion reconnect must update the same device instead of creating duplicates; test in Task 1.
- Android permission denial must leave the app usable and show a next action; test in Task 3.
- A missing or unreadable music folder must produce an empty-state response, not a crash; test in Task 3.

---

### Task 1: Core Link Registry and HTTP Contract

**Files:**
- Create: `aven/link.py`
- Modify: `aven/web_server.py`
- Test: `tests/test_link.py`
- Modify: `tests/test_web_server.py`

**Interfaces:**
- Consumes: existing `AvenApp`, `AvenWebServer` token authorization and `ActivityLog`.
- Produces: `LinkRegistry.register(device_id: str, name: str, capabilities: list[str]) -> dict`, `LinkRegistry.update_status(device_id: str, payload: dict) -> dict`, `LinkRegistry.snapshot(device_id: str | None = None) -> dict`, and `LinkRegistry.queue_command(device_id: str, command: dict) -> str`.

- [ ] **Step 1: Write the failing tests**

  Add tests for health identity, registration, status replacement by `device_id`,
  message routing through `AvenApp.handle`, media command queue retrieval, token
  rejection, malformed JSON rejection and the request-size limit.

- [ ] **Step 2: Run the focused tests and verify they fail**

  Run: `python -m pytest tests/test_link.py tests/test_web_server.py -q`
  Expected: FAIL because the link registry and endpoints do not exist.

- [ ] **Step 3: Implement the bounded registry and endpoints**

  Keep registry state in the server instance behind a lock. Add the exact routes
  from the spec, validate required strings and bounded lengths, ignore unknown
  fields, and reuse the existing `_authorized()` check before every route.
  Do not execute commands from request text; queue only allowlisted media actions
  (`play`, `pause`, `resume`, `stop`, `next`, `previous`).

- [ ] **Step 4: Run focused tests and verify they pass**

  Run: `python -m pytest tests/test_link.py tests/test_web_server.py -q`
  Expected: PASS.

- [ ] **Step 5: Commit**

  `git add aven/link.py aven/web_server.py tests/test_link.py tests/test_web_server.py && git commit -m "feat: add Aven Link core protocol"`

### Task 2: Core Link Commands and Identity

**Files:**
- Create: `aven/link_identity.py`
- Modify: `aven/commands.py`
- Modify: `aven/cli.py`
- Modify: `aven/__main__.py`
- Test: `tests/test_link_identity.py`
- Test: `tests/test_cli_link.py`

**Interfaces:**
- Consumes: `LinkRegistry` and the existing `AvenApp` command router.
- Produces: `aven link-token` subcommand and `/link` terminal help/status output with stable device identity and the names `Aven Telefon`/`Aven PC`.

- [ ] **Step 1: Write the failing tests**

  Test deterministic identity formatting, token generation without logging the
  secret, `/link` help/status output and `aven link-token --show` behavior.

- [ ] **Step 2: Run the focused tests and verify they fail**

  Run: `python -m pytest tests/test_link_identity.py tests/test_cli_link.py -q`
  Expected: FAIL because no link command or identity module exists.

- [ ] **Step 3: Implement identity and user-facing commands**

  Persist a random token under `~/.aven/link.json` with best-effort restrictive
  permissions. Never print the token unless `--show` is explicitly requested.
  Keep `aven serve --host ... --token ...` as the transport entry point and add
  concise guidance for localhost versus LAN use.

- [ ] **Step 4: Run focused tests and verify they pass**

  Run: `python -m pytest tests/test_link_identity.py tests/test_cli_link.py -q`
  Expected: PASS.

- [ ] **Step 5: Commit**

  `git add aven/link_identity.py aven/commands.py aven/cli.py aven/__main__.py tests/test_link_identity.py tests/test_cli_link.py && git commit -m "feat: add Aven Link identity and commands"`

### Task 3: Native Android Aven Link MVP

**Files:**
- Create: `android/aven-link/settings.gradle`
- Create: `android/aven-link/build.gradle`
- Create: `android/aven-link/gradle.properties`
- Create: `android/aven-link/app/build.gradle`
- Create: `android/aven-link/gradlew`
- Create: `android/aven-link/gradlew.bat`
- Create: `android/aven-link/gradle/wrapper/gradle-wrapper.properties`
- Generate: `android/aven-link/gradle/wrapper/gradle-wrapper.jar`
- Create: `android/aven-link/app/src/main/AndroidManifest.xml`
- Create: `android/aven-link/app/src/main/java/tr/netoapps/avenlink/MainActivity.java`
- Create: `android/aven-link/app/src/main/java/tr/netoapps/avenlink/LinkClient.java`
- Create: `android/aven-link/app/src/main/java/tr/netoapps/avenlink/LinkService.java`
- Create: `android/aven-link/app/src/main/java/tr/netoapps/avenlink/DeviceSnapshot.java`
- Create: `android/aven-link/app/src/main/java/tr/netoapps/avenlink/MediaLibrary.java`
- Create: `android/aven-link/app/src/test/java/tr/netoapps/avenlink/LinkJsonTest.java`

**Interfaces:**
- Consumes: Task 1 endpoints and Task 2 token/name contract.
- Produces: Android app package `tr.netoapps.avenlink`, display name `Aven Link`, and a pairing screen with core URL/token/device name fields.

- [ ] **Step 1: Write the failing JVM tests**

  Test JSON serialization for registration/status/message payloads and the
  allowlisted media command decoder. Test device labels always start with `Aven`.

- [ ] **Step 2: Run the Android unit tests and verify they fail**

  Run from `android/aven-link`: `./gradlew test` (Windows: `gradlew.bat test`)
  Expected: FAIL because the project and protocol classes do not exist.

- [ ] **Step 3: Implement the Android MVP**

  Use `HttpURLConnection` and a single background executor; do not add runtime
  network libraries. `DeviceSnapshot` reads `BatteryManager` and
  `ActivityManager`. `MediaLibrary` uses `MediaStore` after explicit audio
  permission and `MediaPlayer` for selected local tracks. `LinkService` posts a
  status snapshot on a bounded interval while enabled and consumes only the
  six allowlisted media actions. The activity must remain usable when any
  permission or connection fails.

- [ ] **Step 4: Run Android unit tests and verify they pass**

  Run from `android/aven-link`: `./gradlew test` (Windows: `gradlew.bat test`)
  Expected: PASS.

- [ ] **Step 5: Build a debug APK and install only by explicit user action**

  Run: `./gradlew :app:assembleDebug` (Windows: `gradlew.bat :app:assembleDebug`)
  Expected: `app/build/outputs/apk/debug/app-debug.apk` exists.
  Install check: `adb install -r app/build/outputs/apk/debug/app-debug.apk`.

- [ ] **Step 6: Commit**

  `git add android/aven-link && git commit -m "feat: add Aven Link Android companion"`

### Task 4: Clone, Build, Install and Pair Documentation

**Files:**
- Create: `AVEN_LINK.md`
- Modify: `README.md`
- Modify: `ANDROID.md`
- Create: `.github/workflows/aven-link.yml`
- Create: `scripts/build_aven_link.ps1`
- Create: `scripts/build_aven_link.sh`
- Test: `tests/test_link_docs.py`

**Interfaces:**
- Consumes: Task 2 command/token flow and Task 3 Android project paths.
- Produces: copy-pasteable GitHub clone instructions for Windows, Termux and
  Android Studio, plus a CI debug APK artifact.

- [ ] **Step 1: Write the failing documentation tests**

  Assert the guide contains the current repository URL,
  `git clone`, `cd Aven`, Termux installation, Android build/install commands,
  token pairing, `Aven Telefon` naming and the explicit no-cloud statement.

- [ ] **Step 2: Run the documentation tests and verify they fail**

  Run: `python -m pytest tests/test_link_docs.py -q`
  Expected: FAIL because `AVEN_LINK.md` and the workflow do not exist.

- [ ] **Step 3: Write the complete clone guide and build helpers**

  Document the exact sequence: install prerequisites, clone
  `https://github.com/GeceKusu-TR/Aven.git`, install Aven Core, build/install
  Aven Link, start `aven serve` with a token, pair the phone, and troubleshoot
  localhost/LAN/firewall/permission failures. Scripts must validate paths and
  never install an APK without an explicit command.

- [ ] **Step 4: Add GitHub Actions APK artifact packaging**

  Configure the workflow to run Android unit tests, build the debug APK and
  upload it as an artifact without signing or publishing it as a release.

- [ ] **Step 5: Run documentation tests and verify they pass**

  Run: `python -m pytest tests/test_link_docs.py -q`
  Expected: PASS.

- [ ] **Step 6: Commit**

  `git add AVEN_LINK.md README.md ANDROID.md .github/workflows/aven-link.yml scripts/build_aven_link.ps1 scripts/build_aven_link.sh tests/test_link_docs.py && git commit -m "docs: add Aven Link clone and pairing guide"`

### Task 5: Whole-Project Verification

**Files:**
- Modify: `tests/test_project_scaffold.py`
- Test: existing full test suite and Android CI workflow

**Interfaces:**
- Consumes: all previous tasks.
- Produces: verified repository state ready to push.

- [ ] **Step 1: Add scaffold checks**

  Assert the Android project, guide and build scripts exist and that the root
  `.gitignore` excludes Android build outputs without excluding source files.

- [ ] **Step 2: Run Python verification**

  Run: `python -m pytest -q; python -m compileall -q aven scripts; git diff --check`
  Expected: all tests pass, compilation is silent and diff check is clean.

- [ ] **Step 3: Run Android verification**

  Run from `android/aven-link`: `./gradlew test` and `./gradlew :app:assembleDebug`.
  Expected: unit tests pass and the debug APK is created.

- [ ] **Step 4: Commit and push after review**

  Push `main` only after the user confirms the guide and the explicit APK
  install model.
