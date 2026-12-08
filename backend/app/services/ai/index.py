"""Zapis fragmentów z wektorami w pgvector (US 4.2) i wyszukiwanie po podobieństwie."""

from dataclasses import dataclass

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models import Chunk, Document, DocumentPage
from app.services.ai.chunking import TextChunk, chunk_page
from app.services.ai.embeddings import embed


class NoText(ValueError):
    pass


def document_chunks(db: Session, document: Document) -> list[TextChunk]:
    query = select(DocumentPage).where(DocumentPage.document_id == document.id)
    pages = db.scalars(query.order_by(DocumentPage.page)).all()
    chunks = [chunk for page in pages for chunk in chunk_page(page.page, page.text)]
    if not chunks:
        raise NoText("Dokument nie ma jeszcze odczytanego tekstu")
    return chunks


def index_document(db: Session, document: Document) -> tuple[str, int]:
    """Dzieli dokument, liczy wektory i zapisuje je w tabeli chunks.

    Stare fragmenty dokumentu są zastępowane, więc ponowne wywołanie nie tworzy duplikatów.
    Wektory liczymy przed usunięciem starych: błąd dostawcy niczego nie kasuje.
    """
    chunks = document_chunks(db, document)
    result = embed([chunk.text for chunk in chunks])
    db.execute(delete(Chunk).where(Chunk.document_id == document.id))
    db.add_all(
        Chunk(
            document_id=document.id,
            page=chunk.page,
            position=chunk.position,
            text=chunk.text,
            embedding_model=result.model,
            embedding=vector,
        )
        for chunk, vector in zip(chunks, result.vectors)
    )
    db.commit()
    return result.model, len(chunks)


@dataclass(frozen=True)
class Hit:
    chunk: Chunk
    filename: str
    score: float  # podobieństwo kosinusowe: 1 = ten sam kierunek, 0 = brak związku


def search(db: Session, project_id: int, query: str, limit: int = 5) -> tuple[str, list[Hit]]:
    """Fragmenty projektu najbardziej podobne do pytania.

    Porównujemy tylko wektory z tego samego modelu, którym policzono pytanie.
    """
    result = embed([query])
    distance = Chunk.embedding.cosine_distance(result.vectors[0]).label("distance")
    rows = db.execute(
        select(Chunk, Document.filename, distance)
        .join(Document, Document.id == Chunk.document_id)
        .where(Document.project_id == project_id, Chunk.embedding_model == result.model)
        .order_by(distance, Chunk.id)
        .limit(limit)
    ).all()
    return result.model, [Hit(chunk, name, 1 - float(dist)) for chunk, name, dist in rows]
