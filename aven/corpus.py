"""Small deterministic Turkish intent corpus and matcher."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import re

from .sources import normalize_text


@dataclass(frozen=True)
class CorpusExample:
    text: str
    intent: str


def _tokens(text: str) -> set[str]:
    return set(re.findall(r"[0-9a-zçğıöşü]+", normalize_text(text)))


# The generated corpus contains many polite/addressing variants. These words
# should not make an unrelated sentence look like a known intent.
FILLER_TOKENS = {
    "aven",
    "bana",
    "bugün",
    "etsem",
    "kısaca",
    "lütfen",
    "rica",
    "şimdi",
    "türkçe",
    "ya",
    "olarak",
    "cevap",
    "ver",
}


def _meaningful_tokens(text: str) -> set[str]:
    return _tokens(text) - FILLER_TOKENS


def load_corpus(path: Path | None = None) -> list[CorpusExample]:
    corpus_path = path or (
        Path(__file__).resolve().parent.parent
        / "data"
        / "turkish_dialogue_corpus.json"
    )
    data = json.loads(corpus_path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError("Diyalog korpusu liste biçiminde olmalı.")

    examples: list[CorpusExample] = []
    for row in data:
        if not isinstance(row, dict):
            continue
        text = str(row.get("text", "")).strip()
        intent = str(row.get("intent", "")).strip()
        if text and intent:
            examples.append(CorpusExample(text=text, intent=intent))
    return examples


class IntentClassifier:
    """Match a message to a known intent without an ML model."""

    def __init__(
        self, examples: list[CorpusExample], threshold: float = 0.6
    ) -> None:
        self.examples = tuple(examples)
        self.threshold = threshold
        self._indexed = tuple((_tokens(example.text), example.intent) for example in examples)

    def classify(self, text: str) -> str | None:
        message_tokens = _meaningful_tokens(text)
        if not message_tokens:
            return None

        best_score = 0.0
        best_intent: str | None = None
        best_pattern_size = 0
        for pattern_tokens, intent in self._indexed:
            pattern_tokens = pattern_tokens - FILLER_TOKENS
            if not pattern_tokens:
                continue
            overlap = message_tokens & pattern_tokens
            total_tokens = len(message_tokens) + len(pattern_tokens)
            score = (2 * len(overlap) / total_tokens) if total_tokens else 0.0
            if score > best_score or (
                score == best_score and len(pattern_tokens) > best_pattern_size
            ):
                best_score = score
                best_intent = intent
                best_pattern_size = len(pattern_tokens)

        return best_intent if best_score >= self.threshold else None
