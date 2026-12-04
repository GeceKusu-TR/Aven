"""Deterministic answer composition with source attribution."""

from __future__ import annotations

from dataclasses import dataclass

from .sources import SourceDocument, extract_relevant_sentences


@dataclass(frozen=True)
class Answer:
    text: str
    source_title: str
    source_url: str


def _natural_research_intro(question: str) -> str:
    clean = question.strip()
    if clean.endswith("?"):
        return f'"{clean}" sorusunu araştırdım.'
    return f'"{clean}" hakkında kaynaklara baktım.'


def compose_research_answer(
    question: str,
    document: SourceDocument,
    *,
    display_question: str | None = None,
) -> Answer:
    sentences = extract_relevant_sentences(document.text, question, limit=3)
    if not sentences:
        raise ValueError("Kaynak metni cevap oluşturmak için yetersiz.")

    summary = " ".join(sentences)[:1800].strip()
    spoken_question = display_question or question
    text = (
        f"{_natural_research_intro(spoken_question)}\n\n"
        f"{summary}\n\nKaynak: {document.title}\n{document.url}"
    )
    return Answer(
        text=text,
        source_title=document.title,
        source_url=document.url,
    )


def compose_research_comparison(
    question: str,
    documents: list[SourceDocument],
    *,
    limit: int = 3,
    display_question: str | None = None,
) -> str:
    """Compose a bounded, source-by-source deterministic research report."""

    if not documents:
        raise ValueError("Karşılaştırma için kaynak bulunamadı.")

    sections: list[str] = []
    for index, document in enumerate(documents[: max(1, limit)], start=1):
        sentences = extract_relevant_sentences(document.text, question, limit=2)
        if not sentences:
            continue
        summary = " ".join(sentences)[:900].strip()
        sections.append(
            f"{index}. {document.title} ({document.source})\n"
            f"{summary}\n"
            f"Kaynak: {document.url}"
        )

    if not sections:
        raise ValueError("Kaynaklarda karşılaştırılabilir bilgi bulunamadı.")

    spoken_question = display_question or question
    report = (
        f'Karşılaştırmalı araştırma: "{spoken_question.strip()}" için '
        f"farklı kaynakları karşılaştırdım.\n\n"
        + "\n\n".join(sections)
    )
    return report[:5000].rstrip()
