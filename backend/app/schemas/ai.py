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
