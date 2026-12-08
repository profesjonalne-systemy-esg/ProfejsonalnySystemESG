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
