"""Odczyt tekstu z wgranych plików do tabeli document_pages (US 3.3).

Każda strona PDF to osobny wiersz z numerem strony, dzięki czemu wskaźnik wyciągnięty
z tekstu ma później ślad rewizyjny: plik i stronę. XLSX i DOCX dojdą w US 3.4, skany (OCR)
w US 3.5.
"""

from pathlib import Path

import pdfplumber
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import Document, DocumentPage

UNREADABLE = "Nie udało się odczytać pliku. Plik może być uszkodzony albo chroniony hasłem."
NO_TEXT = "Plik nie zawiera tekstu do odczytania (np. skan). Odczyt skanów (OCR) dojdzie w US 3.5."


class ExtractionError(Exception):
    """Komunikat trafia do użytkownika, dlatego nie zawiera ścieżek ani szczegółów technicznych."""


def _pdf(path: str) -> list[str]:
    with pdfplumber.open(path) as pdf:
        return [page.extract_text() or "" for page in pdf.pages]


def _txt(path: str) -> list[str]:
    data = Path(path).read_bytes()
    try:
        return [data.decode("utf-8-sig")]
    except UnicodeDecodeError:  # starsze pliki z Windows
        return [data.decode("cp1250", errors="replace")]


READERS = {".pdf": _pdf, ".txt": _txt}


def can_extract(filename: str) -> bool:
    return Path(filename).suffix.lower() in READERS


def extract(db: Session, document: Document) -> int:
    """Zapisuje tekst stron dokumentu (stare strony zastępuje). Zwraca liczbę zapisanych stron."""
    reader = READERS[Path(document.filename).suffix.lower()]
    try:
        texts = reader(document.file_path)
    except Exception as e:  # pdfplumber rzuca różne wyjątki dla uszkodzonych plików
        raise ExtractionError(UNREADABLE) from e
    # numer strony zostaje taki jak w pliku, nawet gdy pusta strona jest pominięta
    pages = [(number, text.strip()) for number, text in enumerate(texts, 1) if text.strip()]
    if not pages:
        raise ExtractionError(NO_TEXT)
    label = "Strona {}" if len(texts) > 1 or document.filename.lower().endswith(".pdf") else "Tekst"
    db.execute(delete(DocumentPage).where(DocumentPage.document_id == document.id))
    db.add_all(
        DocumentPage(document_id=document.id, page=number, label=label.format(number), text=text)
        for number, text in pages
    )
    return len(pages)


def process(db: Session, document: Document) -> None:
    """Odczyt z zapisem statusu: processed albo failed z komunikatem w polu error."""
    try:
        extract(db, document)
        document.status, document.error = "processed", None
    except ExtractionError as e:
        db.rollback()
        document.status, document.error = "failed", str(e)
    db.commit()


def process_in_background(document_ids: list[int]) -> None:
    """Uruchamiane po wysłaniu odpowiedzi na upload, dlatego ma własne połączenie z bazą."""
    with SessionLocal() as db:
        for document_id in document_ids:
            document = db.get(Document, document_id)
            if document is not None:
                process(db, document)
