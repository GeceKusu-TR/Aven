# F-Droid Submission Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Prepare Aven Link for an official F-Droid inclusion request from the public GeceKusu-TR/Aven source repository.

**Architecture:** Keep the Python/Termux Aven core and the native Android Aven Link app as separate deliverables. F-Droid will build only the Android Gradle module from a tagged source commit; the repository will provide MIT licensing, localized store metadata, and a reproducible Gradle entry point.

**Tech Stack:** Android Gradle Plugin 8.7.3, Gradle wrapper 8.9, Java 17, Android SDK 35, F-Droid YAML metadata, GitHub and GitLab.

**Spec:** F-Droid official submission requirements from `https://f-droid.org/docs/Submitting_to_F-Droid_Quick_Start_Guide/`.

## Global Constraints

- The app source and build inputs must remain public and use only compatible Free Software dependencies.
- The Android application id remains `tr.netoapps.avenlink`.
- The Android release must have a monotonically increasing `versionCode` and a matching source tag.
- F-Droid must build from source; a manually uploaded APK is not the official inclusion path.
- Existing Python/Termux functionality must remain separate from the native Android build.
- No root, Magisk, cloud API, or proprietary runtime dependency may be introduced.

## Review Focus

- Missing or ambiguous license: the repository must expose the MIT license at its root.
- Android and Python version confusion: the F-Droid build must point to an Android-specific tag, not the Python `v6.0.0` release.
- Unused privileged-looking permission: `REQUEST_INSTALL_PACKAGES` must not remain unless code genuinely needs it.
- Local HTTP and Termux behavior: the metadata and description must accurately explain the local-only connection and optional Termux integration.
- Build environment drift: Gradle must build the release variant with Java 17 and Android SDK 35 in CI or an equivalent isolated environment.

### Task 1: Repository license and store metadata

**Files:**
- Create: `LICENSE`
- Create: `fastlane/metadata/android/en-US/short_description.txt`
- Create: `fastlane/metadata/android/en-US/full_description.txt`
- Create: `fastlane/metadata/android/en-US/changelogs/2.txt`
- Create: `fastlane/metadata/android/tr/short_description.txt`
- Create: `fastlane/metadata/android/tr/full_description.txt`
- Create: `fastlane/metadata/android/tr/changelogs/2.txt`

**Interfaces:**
- Produces the MIT license and localized F-Droid-facing application description.

- [x] **Step 1: Add the MIT license and localized metadata.**
- [x] **Step 2: Validate required files, short-description length, and encoding.**
- [x] **Step 3: Run the Python test suite.**

### Task 2: Android release identity and dependency review

**Files:**
- Modify: `android/aven-link/app/build.gradle`
- Modify: `android/aven-link/app/src/main/AndroidManifest.xml`
- Modify: `fastlane/metadata/android/en-US/changelogs/<versionCode>.txt`
- Modify: `fastlane/metadata/android/tr/changelogs/<versionCode>.txt`

**Interfaces:**
- Consumes the existing native Aven Link app.
- Produces an Android-specific version name, version code, and minimal permission set for F-Droid metadata.

- [x] **Step 1: Set the Android release `versionName` to `0.2.0` and increment `versionCode` to `2`.**
- [x] **Step 2: Remove the unused `REQUEST_INSTALL_PACKAGES` and `WRITE_EXTERNAL_STORAGE` permissions; retain permissions required by media, audio, foreground service, network, and optional Termux integration.**
- [x] **Step 3: Add the matching changelog entry.**
- [x] **Step 4: Run Android manifest/resource validation and the release Gradle task.**

### Task 3: Source tag and F-Droid build metadata

**Files:**
- Create: `fdroid-metadata/tr.netoapps.avenlink.yml`
- Modify: `.github/workflows/aven-link.yml`

**Interfaces:**
- Consumes the tagged Android Gradle project from the GitHub repository.
- Produces a reviewed F-Droid metadata draft and a CI release-build check.

- [x] **Step 1: Configure CI to build and test the Android release variant with Java 17 and Android SDK 35.**
- [x] **Step 2: Create the `aven-link-v0.2.0` Android-specific Git tag matching the manifest version.**
- [x] **Step 3: Write the F-Droid YAML metadata with `RepoType`, `Repo`, `Builds`, `subdir`, and the release commit.**
- [x] **Step 4: Run the CI-equivalent release build and metadata consistency checks.**

### Task 4: Publish and submit

**Files:**
- Remote: `https://github.com/GeceKusu-TR/Aven`
- External fork: `https://gitlab.com/fdroid/fdroiddata`

- [x] **Step 1: Commit and push the verified source changes to GitHub.**
- [ ] **Step 2: Fork `fdroiddata`, add `metadata/tr.netoapps.avenlink.yml`, and run the F-Droid lint/build checks.**
- [ ] **Step 3: Open an app-inclusion merge request against the official F-Droid data repository.**
- [ ] **Step 4: Respond to maintainer review feedback and track the build log until inclusion.**
