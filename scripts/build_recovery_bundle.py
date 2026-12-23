"""Build a data-only Aven Core recovery archive."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from aven import __version__
from aven.recovery import create_bundle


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
    parser.add_argument(
        "--model-file",
        type=Path,
        help="Legacy single-file Qwen GGUF to embed as models/ in the .avn bundle.",
    )
    parser.add_argument(
        "--model-shards",
        type=Path,
        nargs=2,
        metavar=("FIRST_GGUF", "SECOND_GGUF"),
        help="Two Qwen3-1.7B Q4_K_M GGUF shards to embed in the .avn bundle.",
    )
    parser.add_argument(
        "--model-license-file",
        type=Path,
        help="Upstream license text to include beside the embedded GGUF.",
    )
    options = parser.parse_args()
    output = create_bundle(
        options.root,
        options.output,
        version=options.version,
        model_file=options.model_file,
        model_files=options.model_shards,
        model_license_file=options.model_license_file,
    )
    print(f"Recovery bundle hazır: {output}")


if __name__ == "__main__":
    main()
