from pydantic import BaseModel


class ChunkPreview(BaseModel):
    page: int
    position: int
    tokens: int
    text: str


class ChunksPreview(BaseModel):
    embedding_model: str
    dimensions: int
    chunks: list[ChunkPreview]


class IndexResult(BaseModel):
    document_id: int
    embedding_model: str
    chunks: int


class SearchHit(BaseModel):
    document_id: int
    filename: str
    page: int
    position: int
    text: str
    score: float


class SearchResult(BaseModel):
    embedding_model: str
    hits: list[SearchHit]


class ExtractedMetric(BaseModel):
    id: int
    indicator: str
    pillar: str
    name: str
    value: float
    unit: str
    document_id: int
    page: int
    quote: str
    quote_verified: bool
    confidence: float


class ExtractionOut(BaseModel):
    """Wynik US 4.3. rejected: odpowiedzi modelu, których nie zapisaliśmy, i powód."""

    model: str
    created: int
    metrics: list[ExtractedMetric]
    rejected: list[str]
