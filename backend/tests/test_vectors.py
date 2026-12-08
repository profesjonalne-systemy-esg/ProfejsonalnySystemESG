import pytest
from sqlalchemy import text

from app.models import Chunk, Document, DocumentPage, Project, User
from app.models.ai import EMBEDDING_DIM
from app.services.ai import embeddings


@pytest.fixture(autouse=True)
def no_keys(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)


def doc(db, name):
    return db.query(Document).filter(Document.filename == name).one()


def index_all(client, db, project_id):
    for document in db.query(Document).filter(Document.project_id == project_id):
        assert client.post(f"/api/documents/{document.id}/chunks").status_code == 201


def test_vectors_are_saved_in_vector_column_with_page_and_file(client, demo, db):
    faktura = doc(db, "faktura_energia.pdf")
    r = client.post(f"/api/documents/{faktura.id}/chunks")
    assert r.status_code == 201
    assert r.json() == {"document_id": faktura.id, "embedding_model": "local-hash", "chunks": 1}

    [chunk] = db.query(Chunk).all()
    assert (chunk.document_id, chunk.page, chunk.position) == (faktura.id, 1, 0)
    assert "412 350 kWh" in chunk.text
    assert len(chunk.embedding) == EMBEDDING_DIM
    assert db.execute(text("SELECT pg_typeof(embedding)::text FROM chunks")).scalar() == "vector"


def test_reindex_replaces_old_chunks(client, demo, db):
    faktura = doc(db, "faktura_energia.pdf")
    client.post(f"/api/documents/{faktura.id}/chunks")
    db.add(DocumentPage(document_id=faktura.id, page=2, label="Strona 2", text="Druga strona"))
    db.commit()
    assert client.post(f"/api/documents/{faktura.id}/chunks").json()["chunks"] == 2
    pages = [c.page for c in db.query(Chunk).order_by(Chunk.page)]
    assert pages == [1, 2]


def test_search_finds_document_and_page(client, demo, db):
    index_all(client, db, demo.id)
    r = client.get(f"/api/projects/{demo.id}/search", params={"q": "wypadki przy pracy"})
    assert r.status_code == 200
    hits = r.json()["hits"]
    assert len(hits) == 3
    assert (hits[0]["filename"], hits[0]["page"]) == ("statystyki_bhp.pdf", 1)
    assert hits[0]["score"] > hits[1]["score"]
    limited = client.get(f"/api/projects/{demo.id}/search", params={"q": "energia", "limit": 1})
    assert len(limited.json()["hits"]) == 1


def test_search_skips_other_models_and_other_projects(client, demo, db):
    index_all(client, db, demo.id)
    faktura = doc(db, "faktura_energia.pdf")
    other_model = Chunk(
        document_id=faktura.id,
        page=1,
        position=1,
        text="wypadki przy pracy",
        embedding_model="inny-model",
        embedding=[1.0] + [0.0] * (EMBEDDING_DIM - 1),
    )
    owner = User(email="obcy@demo.pl", full_name="Obcy", password_hash="x")
    db.add_all([other_model, owner])
    db.flush()
    project = Project(name="Obcy", company_name="Obca", year=2025, owner_id=owner.id)
    db.add(project)
    db.flush()
    foreign = Document(filename="obcy.pdf", file_path="x", project_id=project.id)
    db.add(foreign)
    db.flush()
    db.add(
        DocumentPage(document_id=foreign.id, page=1, label="Strona 1", text="Wypadki przy pracy")
    )
    db.commit()
    assert client.post(f"/api/documents/{foreign.id}/chunks").status_code == 404
    hits = client.get(f"/api/projects/{demo.id}/search", params={"q": "wypadki przy pracy"})
    hits = hits.json()["hits"]
    assert len(hits) == 3
    assert "obcy.pdf" not in [h["filename"] for h in hits]
    assert all(h["text"] != "wypadki przy pracy" for h in hits)


def test_errors(client, demo, db, as_user, monkeypatch):
    faktura = doc(db, "faktura_energia.pdf")
    assert client.post("/api/documents/999999/chunks").status_code == 404
    assert client.get(f"/api/projects/{demo.id}/search", params={"q": "a"}).status_code == 422

    client.post(f"/api/documents/{faktura.id}/chunks")

    def broken(texts):
        raise RuntimeError("limit")

    working = embeddings._local
    monkeypatch.setattr(embeddings, "_local", broken)
    assert client.post(f"/api/documents/{faktura.id}/chunks").status_code == 502
    assert db.query(Chunk).count() == 1  # błąd dostawcy nie skasował starych wektorów
    monkeypatch.setattr(embeddings, "_local", working)

    db.query(DocumentPage).filter(DocumentPage.document_id == faktura.id).delete()
    db.commit()
    assert client.post(f"/api/documents/{faktura.id}/chunks").status_code == 409

    db.add(User(email="inny@demo.pl", full_name="Inny", password_hash="x"))
    db.commit()
    stranger = as_user("inny@demo.pl")
    assert stranger.post(f"/api/documents/{faktura.id}/chunks").status_code == 404
    assert (
        stranger.get(f"/api/projects/{demo.id}/search", params={"q": "energia"}).status_code == 404
    )
