from aven.corpus import IntentClassifier, load_corpus


def test_turkish_dialogue_corpus_has_4200_examples():
    examples = load_corpus()

    assert len(examples) == 4200
    assert all(example.text and example.intent for example in examples)


def test_corpus_keeps_new_conversation_intents_balanced():
    examples = load_corpus()
    counts = {intent: sum(example.intent == intent for example in examples) for intent in {
        "affection",
        "planning",
        "clarification",
        "frustration",
        "concern",
    }}

    assert counts == {
        "affection": 160,
        "planning": 160,
        "clarification": 160,
        "frustration": 160,
        "concern": 160,
    }


def test_classifier_understands_addressed_greeting_and_empathy():
    classifier = IntentClassifier(load_corpus())

    assert classifier.classify("merhaba aven") == "greeting"
    assert classifier.classify("benim moralim çok bozuk") == "empathy"


def test_classifier_understands_new_conversation_intents():
    classifier = IntentClassifier(load_corpus())

    assert classifier.classify("sana karşı güzel duygular besliyorum") == "affection"
    assert classifier.classify("bugün için bir plan çıkaralım") == "planning"
    assert classifier.classify("bunu daha sade şekilde açıklar mısın") == "clarification"
    assert classifier.classify("bu hata beni çıldırtıyor") == "frustration"
    assert classifier.classify("kardeşim hastanede, çok endişeliyim") == "concern"


def test_corpus_contains_a_combined_greeting_training_phrase():
    assert any(example.text == "merhaba nasılsın" for example in load_corpus())


def test_filler_words_do_not_override_an_unrelated_message():
    classifier = IntentClassifier(load_corpus())

    assert classifier.classify("ben bugün yoruldum") is None
