from aven.answer import (
    compose_research_answer,
    compose_research_comparison,
    compose_research_paragraph,
)
from aven.sources import SourceDocument


def test_comparison_answer_keeps_multiple_relevant_sources_bounded():
    documents = [
        SourceDocument(
            title="Ankara - Wikipedia",
            url="https://example.test/ankara",
            text="Ankara Türkiye'nin başkentidir. Şehir İç Anadolu Bölgesi'ndedir.",
            source="Wikipedia",
        ),
        SourceDocument(
            title="Ankara şehir rehberi",
            url="https://example.test/rehber",
            text="Ankara Türkiye'nin merkezinde yer alır. Kentte müzeler bulunur.",
            source="Web",
        ),
    ]

    answer = compose_research_comparison("Ankara Türkiye", documents)

    assert "Karşılaştırmalı araştırma" in answer
    assert "Ankara - Wikipedia" in answer
    assert "Ankara şehir rehberi" in answer
    assert "https://example.test/ankara" in answer
    assert "https://example.test/rehber" in answer
    assert len(answer) <= 5000


def test_comparison_answer_rejects_empty_sources():
    try:
        compose_research_comparison("Ankara", [])
    except ValueError as exc:
        assert "kaynak" in str(exc).lower()
    else:
        raise AssertionError("Empty comparisons must fail explicitly")


def test_research_answer_does_not_add_a_research_intro_sentence():
    document = SourceDocument(
        title="Ankara",
        url="https://example.test/ankara",
        text="Ankara Türkiye'nin başkentidir.",
    )

    answer = compose_research_answer("Ankara nedir?", document)

    assert answer.text.startswith("Ankara Türkiye'nin başkentidir.")
    assert "sorusunu araştırdım" not in answer.text
    assert "hakkında kaynaklara baktım" not in answer.text


def test_research_paragraph_merges_sources_without_printing_links():
    documents = [
        SourceDocument(
            title="Ankara - Wikipedia",
            url="https://example.test/ankara",
            text="Ankara Türkiye'nin başkentidir. Şehir İç Anadolu Bölgesi'ndedir.",
        ),
        SourceDocument(
            title="Ankara şehir rehberi",
            url="https://example.test/rehber",
            text="Ankara'da müzeler ve parklar bulunur. Kent kültürel etkinlikleriyle bilinir.",
            source="Web",
        ),
    ]

    answer = compose_research_paragraph(
        "Ankara nedir?",
        documents,
        display_question="Ankara nedir?",
    )

    assert "Ankara Türkiye'nin başkentidir." in answer.text
    assert "Ankara'da müzeler ve parklar bulunur." in answer.text
    assert "https://" not in answer.text
    assert "Kaynak:" not in answer.text
