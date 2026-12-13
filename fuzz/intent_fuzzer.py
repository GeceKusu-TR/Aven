import sys

import atheris

with atheris.instrument_imports():
    from aven.corpus import CorpusExample, IntentClassifier


def test_one_input(data: bytes) -> None:
    text = data[:8192].decode("utf-8", errors="replace")
    classifier = IntentClassifier(
        [
            CorpusExample(text="merhaba", intent="greeting"),
            CorpusExample(text="yardım eder misin", intent="help"),
            CorpusExample(text="iyi geceler", intent="goodbye"),
        ]
    )
    result = classifier.classify(text)
    assert result is None or isinstance(result, str)


atheris.Setup(sys.argv, test_one_input)
atheris.Fuzz()
