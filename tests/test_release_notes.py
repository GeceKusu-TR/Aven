from scripts.extract_release_notes import extract_release_notes


def test_release_notes_select_only_the_matching_version_section():
    changelog = """# Changelog

## [Unreleased]

- Work in progress.

## [7.1.0] - 2026-12-20

### Security
- Prevent unsafe recovery redirects.
- Prevent API JSON from being interpreted as HTML.

## [7.0.0] - 2026-12-13

### Features
- Earlier release notes.
"""

    notes = extract_release_notes(changelog, "v7.1.0")

    assert notes.startswith("## [7.1.0]")
    assert "Prevent unsafe recovery redirects." in notes
    assert "Earlier release notes." not in notes


def test_release_notes_reject_missing_or_empty_version_section():
    changelog = """# Changelog

## [Unreleased]
- Work in progress.

## [7.1.0]
"""

    try:
        extract_release_notes(changelog, "7.1.0")
    except ValueError as exc:
        assert "too short" in str(exc)
    else:
        raise AssertionError("An empty release section must be rejected.")


def test_release_notes_reject_missing_version():
    changelog = """# Changelog

## [Unreleased]
- Work in progress.
"""

    try:
        extract_release_notes(changelog, "v7.1.0")
    except ValueError as exc:
        assert "no section" in str(exc)
    else:
        raise AssertionError("A missing release section must be rejected.")
