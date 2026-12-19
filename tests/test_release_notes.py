import sys

import pytest

from scripts.extract_release_notes import extract_release_notes, main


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


def test_release_notes_cli_rejects_changelog_outside_checkout(tmp_path, monkeypatch):
    checkout = tmp_path / "checkout"
    runner_temp = tmp_path / "runner-temp"
    checkout.mkdir()
    runner_temp.mkdir()
    outside_changelog = tmp_path / "outside.md"
    outside_changelog.write_text(
        "## [7.1.0]\n\n### Changes\n- Outside checkout.\n",
        encoding="utf-8",
    )
    output = runner_temp / "notes.md"
    monkeypatch.chdir(checkout)
    monkeypatch.setenv("RUNNER_TEMP", str(runner_temp))
    monkeypatch.setattr(
        sys,
        "argv",
        ["extract_release_notes.py", "--tag", "7.1.0", "--changelog", str(outside_changelog), "--output", str(output)],
    )

    with pytest.raises(SystemExit):
        main()

    assert not output.exists()


def test_release_notes_cli_rejects_output_outside_checkout_and_runner_temp(
    tmp_path, monkeypatch
):
    checkout = tmp_path / "checkout"
    runner_temp = tmp_path / "runner-temp"
    checkout.mkdir()
    runner_temp.mkdir()
    changelog = checkout / "CHANGELOG.md"
    changelog.write_text(
        "## [7.1.0]\n\n### Changes\n- Safe output.\n",
        encoding="utf-8",
    )
    outside_output = tmp_path / "outside.md"
    monkeypatch.chdir(checkout)
    monkeypatch.setenv("RUNNER_TEMP", str(runner_temp))
    monkeypatch.setattr(
        sys,
        "argv",
        ["extract_release_notes.py", "--tag", "7.1.0", "--output", str(outside_output)],
    )

    with pytest.raises(SystemExit):
        main()

    assert not outside_output.exists()
