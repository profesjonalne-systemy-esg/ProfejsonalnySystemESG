"""Epik 3: wgrywanie i przetwarzanie plików."""

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import can_see_project, get_current_user, get_editable_project, get_project
from app.models import Document, DocumentPage, Project, User
from app.schemas.document import DocumentOut, PageOut
from app.services.documents import extraction, storage

router = APIRouter(prefix="/api", tags=["documents"])


def _out(db: Session, document: Document) -> DocumentOut:
    count = db.scalar(select(func.count()).where(DocumentPage.document_id == document.id))
    return DocumentOut.model_validate(document).model_copy(update={"page_count": count})


def _visible_document(document_id: int, user: User, db: Session) -> tuple[Document, Project]:
    """Dokument z projektu, który użytkownik widzi. Cudzy wygląda jak nieistniejący (404)."""
    document = db.get(Document, document_id)
    project = db.get(Project, document.project_id) if document and document.project_id else None
    if project is None or not can_see_project(user, project):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Dokument nie istnieje")
    return document, project


@router.get("/projects/{project_id}/documents", response_model=list[DocumentOut])
def list_documents(project: Project = Depends(get_project), db: Session = Depends(get_db)):
    pages = (
        select(DocumentPage.document_id, func.count().label("n"))
        .group_by(DocumentPage.document_id)
        .subquery()
    )
    query = (
        select(Document, func.coalesce(pages.c.n, 0))
        .outerjoin(pages, pages.c.document_id == Document.id)
        .where(Document.project_id == project.id)
        .order_by(Document.id.desc())
    )
    return [
        DocumentOut.model_validate(document).model_copy(update={"page_count": count})
        for document, count in db.execute(query).all()
    ]


@router.post(
    "/projects/{project_id}/documents",
    response_model=list[DocumentOut],
    status_code=status.HTTP_201_CREATED,
)
def upload_documents(
    background: BackgroundTasks,
    files: list[UploadFile] = File(...),
    project: Project = Depends(get_editable_project),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # najpierw sprawdzamy wszystkie pliki, żeby błąd w jednym nie zostawił połowy wgranej
    checked = []
    try:
        for upload in files:
            name = storage.clean_name(upload.filename)
            ext = storage.extension(name)
            checked.append((name, ext, storage.read_limited(upload.file, name)))
    except storage.UnsupportedType as e:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, str(e)) from None
    except storage.TooLarge as e:
        raise HTTPException(413, str(e)) from None

    documents = [
        Document(
            filename=name,
            file_path=storage.save(data, ext),
            # PDF i TXT od razu idą do odczytu tekstu (US 3.3), reszta czeka na US 3.4
            status="processing" if extraction.can_extract(name) else "uploaded",
            project_id=project.id,
            uploaded_by_id=user.id,
            mime_type=storage.MIME_TYPES[ext],
            size_bytes=len(data),
        )
        for name, ext, data in checked
    ]
    db.add_all(documents)
    db.commit()
    for document in documents:
        db.refresh(document)
    # odczyt rusza po wysłaniu odpowiedzi, więc duży PDF nie blokuje paska postępu
    to_read = [d.id for d in documents if d.status == "processing"]
    if to_read:
        background.add_task(extraction.process_in_background, to_read)
    return documents


@router.post("/documents/{document_id}/extract", response_model=DocumentOut)
def extract_document(
    document_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """Ponowny odczyt tekstu (np. po poprawce w kodzie). Działa od razu, bez czekania w tle."""
    document, project = _visible_document(document_id, user, db)
    get_editable_project(project, user)
    if not extraction.can_extract(document.filename):
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Odczyt tego formatu jeszcze nie działa (XLSX, DOCX: US 3.4)"
        )
    extraction.process(db, document)
    db.refresh(document)
    return _out(db, document)


@router.get("/documents/{document_id}/pages", response_model=list[PageOut])
def document_pages(
    document_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """Odczytany tekst dokumentu, strona po stronie."""
    document, _ = _visible_document(document_id, user, db)
    query = (
        select(DocumentPage)
        .where(DocumentPage.document_id == document.id)
        .order_by(DocumentPage.page)
    )
    return db.scalars(query).all()
