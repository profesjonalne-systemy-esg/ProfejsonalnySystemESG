from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    status: str
    mime_type: str | None
    size_bytes: int | None
    error: str | None
    uploaded_at: datetime
    page_count: int = 0  # liczba stron z odczytanym tekstem (US 3.3)


class PageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    page: int
    label: str
    text: str
    is_ocr: bool
