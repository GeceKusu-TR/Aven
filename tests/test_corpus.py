from aven.corpus import IntentClassifier, load_corpus


def test_turkish_dialogue_corpus_has_3400_examples():
    examples = load_corpus()

    assert len(examples) == 3400
    assert all(example.text and example.intent for example in examples)


def test_classifier_understands_addressed_greeting_and_empathy():
    classifier = IntentClassifier(load_corpus())

    assert classifier.classify("merhaba aven") == "greeting"
    assert classifier.classify("benim moralim çok bozuk") == "empathy"


def test_corpus_contains_a_combined_greeting_training_phrase():
    assert any(example.text == "merhaba nasılsın" for example in load_corpus())


def test_filler_words_do_not_override_an_unrelated_message():
    classifier = IntentClassifier(load_corpus())

    assert classifier.classify("ben bugün yoruldum") is None
