"""Epik 4: silnik AI (RAG)."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import can_see_project, get_current_user, get_editable_project, get_project
from app.models import Document, Project, User
from app.models.ai import EMBEDDING_DIM
from app.schemas.ai import (
    ChunkPreview,
    ChunksPreview,
    ExtractedMetric,
    ExtractionOut,
    IndexResult,
    SearchHit,
    SearchResult,
)
from app.services.ai.client import LLMError, LLMNotConfigured
from app.services.ai.chunking import estimate_tokens
from app.services.ai.embeddings import EmbeddingError, embed
from app.services.ai.extraction import NoChunks, extract_project
from app.services.ai.index import NoText, document_chunks, index_document, search

router = APIRouter(prefix="/api", tags=["ai"])


def _visible_document(document_id: int, user: User, db: Session) -> Document:
    """Dokument z projektu, który użytkownik widzi. Cudzy wygląda jak nieistniejący (404)."""
    document = db.get(Document, document_id)
    project = db.get(Project, document.project_id) if document and document.project_id else None
    if project is None or not can_see_project(user, project):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Dokument nie istnieje")
    return document


@router.post("/documents/{document_id}/chunks/preview", response_model=ChunksPreview)
def preview_chunks(
    document_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Dzieli dokument i liczy wektory, ale ich nie zapisuje."""
    document = _visible_document(document_id, user, db)
    try:
        chunks = document_chunks(db, document)
        result = embed([chunk.text for chunk in chunks])
    except NoText as e:
        raise HTTPException(status.HTTP_409_CONFLICT, str(e)) from None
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


@router.post(
    "/documents/{document_id}/chunks",
    response_model=IndexResult,
    status_code=status.HTTP_201_CREATED,
)
def index_chunks(
    document_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """US 4.2: dzieli dokument i zapisuje fragmenty z wektorami w bazie (pgvector)."""
    document = _visible_document(document_id, user, db)
    try:
        model, count = index_document(db, document)
    except NoText as e:
        raise HTTPException(status.HTTP_409_CONFLICT, str(e)) from None
    except EmbeddingError as e:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(e)) from e
    return IndexResult(document_id=document.id, embedding_model=model, chunks=count)


@router.get("/projects/{project_id}/search", response_model=SearchResult)
def search_chunks(
    q: str = Query(min_length=2, max_length=500, description="Pytanie albo fraza"),
    limit: int = Query(5, ge=1, le=20),
    project: Project = Depends(get_project),
    db: Session = Depends(get_db),
):
    """Najbardziej podobne zapisane fragmenty z dokumentów projektu, z plikiem i stroną."""
    try:
        model, hits = search(db, project.id, q, limit)
    except EmbeddingError as e:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(e)) from e
    return SearchResult(
        embedding_model=model,
        hits=[
            SearchHit(
                document_id=hit.chunk.document_id,
                filename=hit.filename,
                page=hit.chunk.page,
                position=hit.chunk.position,
                text=hit.chunk.text,
                score=round(hit.score, 4),
            )
            for hit in hits
        ],
    )


@router.post("/projects/{project_id}/extract", response_model=ExtractionOut)
def extract_metrics(
    project: Project = Depends(get_editable_project), db: Session = Depends(get_db)
):
    """US 4.3: model językowy wyciąga wskaźniki GRI z zapisanych fragmentów dokumentów.

    Wskaźniki trafiają do weryfikacji (status pending) z plikiem, stroną i cytatem.
    """
    try:
        result = extract_project(db, project)
    except NoChunks as e:
        raise HTTPException(status.HTTP_409_CONFLICT, str(e)) from None
    except LLMNotConfigured as e:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(e)) from None
    except (LLMError, EmbeddingError) as e:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(e)) from e
    return ExtractionOut(
        model=result.model,
        created=len(result.created),
        metrics=[ExtractedMetric.model_validate(m, from_attributes=True) for m in result.created],
        rejected=result.rejected,
    )
