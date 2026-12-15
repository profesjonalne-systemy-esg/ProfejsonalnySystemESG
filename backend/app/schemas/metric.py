from datetime import datetime

from pydantic import BaseModel, ConfigDict


class MetricOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    indicator: str
    pillar: str
    name: str
    value: float
    unit: str
    document_id: int | None
    document_name: str | None
    page: int | None
    quote: str | None
    quote_verified: bool
    confidence: float | None
    status: str
    reviewed_at: datetime | None


class SourcePart(BaseModel):
    text: str
    highlight: bool


class MetricSource(BaseModel):
    """Podgląd źródła wskaźnika według śladu rewizyjnego (dokument, strona, cytat)."""

    metric_id: int
    document_id: int | None
    document_name: str | None
    page: int | None
    page_label: str | None
    quote: str | None
    quote_found: bool
    parts: list[SourcePart]  # pusta lista: brak tekstu strony (np. wartość wpisana ręcznie)
