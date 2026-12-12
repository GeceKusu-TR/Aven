"""Build a data-only Aven Core recovery archive."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from aven import __version__  # noqa: E402
from aven.recovery import create_bundle  # noqa: E402


def main() -> None:
    root = ROOT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=root)
    parser.add_argument(
        "--output",
        type=Path,
        default=root / "downloads" / f"aven-{__version__}-recovery.avn",
    )
    parser.add_argument("--version", default=__version__)
    options = parser.parse_args()
    output = create_bundle(options.root, options.output, version=options.version)
    print(f"Recovery bundle hazır: {output}")


if __name__ == "__main__":
    main()
