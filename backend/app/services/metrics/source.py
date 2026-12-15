"""Źródło wskaźnika dla widoku Split-Screen (US 5.2): tekst strony i miejsce cytatu."""

import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Document, DocumentPage, Metric
from app.schemas.metric import MetricSource, SourcePart


def find_quote(text: str, quote: str | None) -> tuple[int, int] | None:
    """Położenie cytatu w tekście strony. Odstępy i wielkość liter mogą się różnić."""
    if not quote or not quote.strip():
        return None
    start = text.find(quote)
    if start >= 0:
        return start, start + len(quote)
    pattern = r"\s+".join(re.escape(word) for word in quote.split())
    match = re.search(pattern, text, flags=re.IGNORECASE)
    return (match.start(), match.end()) if match else None


def split_text(text: str, span: tuple[int, int] | None) -> list[SourcePart]:
    """Tekst w kawałkach, z zaznaczonym cytatem. Kawałki zamiast pozycji znaków, bo Python
    i JavaScript liczą znaki inaczej (np. emoji)."""
    if span is None:
        return [SourcePart(text=text, highlight=False)]
    start, end = span
    parts = [
        SourcePart(text=text[:start], highlight=False),
        SourcePart(text=text[start:end], highlight=True),
        SourcePart(text=text[end:], highlight=False),
    ]
    return [part for part in parts if part.text]


def metric_source(db: Session, metric: Metric) -> MetricSource:
    document = db.get(Document, metric.document_id) if metric.document_id else None
    page = None
    if document is not None and metric.page is not None:
        page = db.scalar(
            select(DocumentPage).where(
                DocumentPage.document_id == document.id, DocumentPage.page == metric.page
            )
        )
    span = find_quote(page.text, metric.quote) if page else None
    return MetricSource(
        metric_id=metric.id,
        document_id=document.id if document else None,
        document_name=document.filename if document else None,
        page=metric.page,
        page_label=page.label if page else None,
        quote=metric.quote,
        quote_found=span is not None,
        parts=split_text(page.text, span) if page else [],
    )
