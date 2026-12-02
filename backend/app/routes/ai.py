"""Epik 4: silnik AI (RAG)."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import can_see_project, get_current_user
from app.models import Document, DocumentPage, Project, User
from app.models.ai import EMBEDDING_DIM
from app.schemas.ai import ChunkPreview, ChunksPreview
from app.services.ai.chunking import chunk_page, estimate_tokens
from app.services.ai.embeddings import EmbeddingError, embed

router = APIRouter(prefix="/api", tags=["ai"])


@router.post("/documents/{document_id}/chunks/preview", response_model=ChunksPreview)
def preview_chunks(
    document_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Dzieli dokument i liczy wektory, ale ich nie zapisuje (zapis: US 4.2)."""
    document = db.get(Document, document_id)
    project = db.get(Project, document.project_id) if document and document.project_id else None
    if project is None or not can_see_project(user, project):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Dokument nie istnieje")
    query = select(DocumentPage).where(DocumentPage.document_id == document_id)
    pages = db.scalars(query.order_by(DocumentPage.page)).all()
    chunks = [chunk for page in pages for chunk in chunk_page(page.page, page.text)]
    if not chunks:
        raise HTTPException(status.HTTP_409_CONFLICT, "Dokument nie ma jeszcze odczytanego tekstu")
    try:
        result = embed([chunk.text for chunk in chunks])
    except EmbeddingError as e:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(e)) from e
    return ChunksPreview(
        embedding_model=result.model,
        dimensions=EMBEDDING_DIM,
        chunks=[
            ChunkPreview(
                page=c.page, position=c.position, tokens=estimate_tokens(c.text), text=c.text
            )
            for c in chunks
        ],
    )
