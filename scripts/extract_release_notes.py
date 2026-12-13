"""Extract one version's release notes from the project changelog."""

from __future__ import annotations

import argparse
from pathlib import Path
import re


def extract_release_notes(changelog: str, tag: str) -> str:
    version = tag.removeprefix("v")
    heading = re.compile(rf"^## \\[{re.escape(version)}\\](?:\\s|$)")
    lines = changelog.splitlines()
    start = next((index for index, line in enumerate(lines) if heading.match(line)), None)
    if start is None:
        raise ValueError(f"CHANGELOG.md has no section for release {version}.")

    end = next(
        (
            index
            for index in range(start + 1, len(lines))
            if re.match(r"^## \\[", lines[index])
        ),
        len(lines),
    )
    notes = "\\n".join(lines[start:end]).strip()
    if len(notes.splitlines()) < 3:
        raise ValueError(f"Release notes for {version} are too short.")
    return notes


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", required=True, help="Release tag, for example v7.1.0")
    parser.add_argument("--changelog", type=Path, default=Path("CHANGELOG.md"))
    parser.add_argument("--output", type=Path, required=True)
    options = parser.parse_args()

    try:
        notes = extract_release_notes(
            options.changelog.read_text(encoding="utf-8"),
            options.tag,
        )
    except (OSError, ValueError) as exc:
        parser.error(str(exc))

    options.output.parent.mkdir(parents=True, exist_ok=True)
    options.output.write_text(notes + "\\n", encoding="utf-8")


if __name__ == "__main__":
    main()
