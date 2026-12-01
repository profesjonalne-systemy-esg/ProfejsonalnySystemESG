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
