# Aven Changelog

## Changelog

Notable user-facing changes are recorded here. Security fixes are listed with affected versions and identifiers when one is assigned. GitHub release pages contain the release-specific notes and downloadable assets.

## [Unreleased]

### Features
- Add a unified `aven net` Termux command that shares the in-app `/net` engine.
- Add Turkish command aliases and a bounded single-host DNS/HTTPS check.

### Security
- Reject recovery download redirects unless each destination remains HTTPS on an explicitly trusted GitHub host.
- Escape HTML-significant characters in API JSON and send `X-Content-Type-Options: nosniff`.
- Restrict dashboard requests to same-origin `/api/` endpoints.
- Narrow GitHub Actions token permissions and require wheel-only installs where the locked dependencies provide wheels.

### Maintenance
- Add regression tests for recovery redirect validation and API response headers/JSON encoding.
- Label the chat input for assistive technology and mark intentionally background UI refreshes explicitly.

## [9.0.0] - 2026-12-23

### Features
- Add the optional Qwen3-0.6B Q4_K_M model to the standalone `aven-9.0-fast.avn` Core bundle; the model is not added to the Android APK or Python distributions.
- Publish the Core bundle, Python distributions, checksums, and build provenance together in the `Aven 9.0 Fast` GitHub release.

### Security
- Pin the upstream model and license revisions and verify the model SHA-256 before packaging.
- Keep the upstream model license next to the model in the `.avn` archive.

## [6.0.0] - 2026-12-11

### Features
- Improved local Turkish response quality by choosing response paths based on question type.
- Reduced context mixing and repetitive generic replies.
- Added local memory, network/search, audio, and security status to the Aven Core startup panel.
- Published Python wheel and source archive assets.

### Security
- No CVE identifiers were assigned to this release.
