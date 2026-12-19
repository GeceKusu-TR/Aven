"""Extract one version's release notes from the project changelog."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import re


def extract_release_notes(changelog: str, tag: str) -> str:
    version = tag.removeprefix("v")
    heading = re.compile(rf"^## \[{re.escape(version)}\](?:\s|$)")
    lines = changelog.splitlines()
    start = next((index for index, line in enumerate(lines) if heading.match(line)), None)
    if start is None:
        raise ValueError(f"CHANGELOG.md has no section for release {version}.")

    end = next(
        (
            index
            for index in range(start + 1, len(lines))
            if re.match(r"^## \[", lines[index])
        ),
        len(lines),
    )
    notes = "\n".join(lines[start:end]).strip()
    if len(notes.splitlines()) < 3:
        raise ValueError(f"Release notes for {version} are too short.")
    return notes


def _path_within_roots(path: Path, roots: tuple[Path, ...]) -> Path:
    resolved = path.expanduser().resolve()
    for root in roots:
        try:
            resolved.relative_to(root.resolve())
            return resolved
        except ValueError:
            continue
    raise ValueError("Release dosya yolu checkout veya izinli geçici dizin dışında.")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", required=True, help="Release tag, for example v7.1.0")
    parser.add_argument("--changelog", type=Path, default=Path("CHANGELOG.md"))
    parser.add_argument("--output", type=Path, required=True)
    options = parser.parse_args(argv)

    if not re.fullmatch(r"v?\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?", options.tag):
        parser.error("Release etiketi geçerli bir sürüm biçiminde olmalı.")

    checkout_root = Path.cwd().resolve()
    try:
        changelog_path = _path_within_roots(options.changelog, (checkout_root,))
        output_roots = [checkout_root]
        runner_temp = os.environ.get("RUNNER_TEMP")
        if runner_temp:
            output_roots.append(Path(runner_temp))
        output_path = _path_within_roots(options.output, tuple(output_roots))
    except ValueError as exc:
        parser.error(str(exc))

    try:
        notes = extract_release_notes(
            changelog_path.read_text(encoding="utf-8"),
            options.tag,
        )
    except (OSError, ValueError) as exc:
        parser.error(str(exc))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(notes + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
