#!/usr/bin/env python3
"""Convert Aven's existing Turkish QA corpus to E5 triplet training JSON."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys


def convert(source_path: Path, output_path: Path, *, overwrite: bool = False) -> int:
    if output_path.exists() and not overwrite:
        raise FileExistsError(
            f"{output_path} zaten var; korunması için üzerine yazılmadı."
        )
    try:
        records = json.loads(source_path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"Türkçe korpus okunamadı: {source_path}") from error
    if not isinstance(records, list):
        raise ValueError("Kaynak korpus liste olmalı.")

    cleaned: list[tuple[str, str, str]] = []
    for index, record in enumerate(records):
        if not isinstance(record, dict):
            continue
        query = " ".join(str(record.get("text", "")).split())
        answer = " ".join(str(record.get("response", "")).split())
        intent = " ".join(str(record.get("intent", "")).split())
        if query and answer and intent:
            cleaned.append((query, answer, intent))
    intents = sorted({intent for _, _, intent in cleaned})
    if len(cleaned) < 2 or len(intents) < 2:
        raise ValueError("Triplet üretimi için en az iki farklı niyet gerekli.")

    pools = {
        intent: [answer for _, answer, candidate_intent in cleaned
                 if candidate_intent == intent]
        for intent in intents
    }
    cursors = {intent: 0 for intent in intents}
    output = []
    for query, positive, intent in cleaned:
        alternate_intents = [candidate for candidate in intents if candidate != intent]
        negative_intent = alternate_intents[cursors[intent] % len(alternate_intents)]
        negative_pool = pools[negative_intent]
        negative = negative_pool[cursors[intent] % len(negative_pool)]
        cursors[intent] += 1
        output.append({"query": query, "positive": positive, "negative": negative})

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return len(output)


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description="Avenius için QA korpusu dönüştür")
    parser.add_argument("--source", type=Path,
                        default=root / "data" / "turkish_qa_corpus.json")
    parser.add_argument("--output", type=Path, default=root / "data.json")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    try:
        count = convert(args.source, args.output, overwrite=args.overwrite)
    except (ValueError, FileExistsError) as error:
        parser.exit(1, f"Veri hazırlama hatası: {error}\n")
    print(f"{count} soru-cevap kaydı hazırlandı: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
