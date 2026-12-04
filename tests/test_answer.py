from aven.answer import compose_research_answer, compose_research_comparison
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


def test_research_answer_starts_with_a_natural_full_sentence():
    document = SourceDocument(
        title="Ankara",
        url="https://example.test/ankara",
        text="Ankara Türkiye'nin başkentidir.",
    )

    answer = compose_research_answer("Ankara nedir?", document)

    assert '"Ankara nedir?" sorusunu araştırdım.' in answer.text
