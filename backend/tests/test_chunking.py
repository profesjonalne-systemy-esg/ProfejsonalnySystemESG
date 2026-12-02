import pytest

from app.models import Document, DocumentPage
from app.services.ai import embeddings
from app.services.ai.chunking import chunk_page, estimate_tokens
from app.services.ai.embeddings import EMBEDDING_DIM, EmbeddingError, embed


@pytest.fixture(autouse=True)
def no_keys(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)


def test_short_page_is_one_chunk():
    [chunk] = chunk_page(3, "Razem zużycie: 412 350 kWh")
    assert (chunk.page, chunk.position, chunk.text) == (3, 0, "Razem zużycie: 412 350 kWh")


def test_empty_page_has_no_chunks():
    assert chunk_page(1, " \n\n ") == []


@pytest.mark.parametrize(
    "text",
    [
        "\n".join(f"Wiersz {i}: zużycie {i * 10} kWh" for i in range(400)),
        "Zdanie o odpadach i emisjach na budowie. " * 300,
        "x" * 9000,
        "a" * 1490 + "\n" + "b" * 1490 + "\n" + "c" * 120 + "\n" + "d" * 1490,
    ],
)
def test_chunks_respect_limit_and_lose_nothing(text):
    chunks = chunk_page(1, text)
    assert len(chunks) > 1
    assert all(estimate_tokens(c.text) <= 500 for c in chunks)
    assert [c.position for c in chunks] == list(range(len(chunks)))
    joined = " ".join(c.text for c in chunks)
    assert all(line.strip() in joined for line in text.splitlines() if len(line) <= 1400)
    assert len("".join(joined.split())) >= len("".join(text.split()))


def test_neighbouring_chunks_overlap():
    chunks = chunk_page(1, "\n".join(f"Wiersz numer {i}" for i in range(400)))
    for previous, following in zip(chunks, chunks[1:]):
        assert following.text.splitlines()[0] in previous.text


def test_local_vectors_are_repeatable_and_rank_shared_words_higher():
    result = embed(["zużycie energii na budowie", "energii zużycie", "wypadki przy pracy"])
    assert result.model == "local-hash"
    assert all(len(v) == EMBEDDING_DIM for v in result.vectors)
    assert embed(["energii zużycie"]).vectors[0] == result.vectors[1]

    def similarity(a, b):
        return sum(x * y for x, y in zip(a, b))

    a, b, c = result.vectors
    assert similarity(a, b) > similarity(a, c)


def test_provider_error_does_not_fall_back(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test")

    def boom(texts, key):
        raise TimeoutError

    monkeypatch.setattr(embeddings, "_openai", boom)
    with pytest.raises(EmbeddingError):
        embed(["tekst"])


def test_wrong_vector_size_is_rejected(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test")
    monkeypatch.setattr(embeddings, "_openai", lambda texts, key: [[1.0, 2.0] for _ in texts])
    with pytest.raises(EmbeddingError):
        embed(["tekst"])


def test_preview_endpoint(client, demo, db, as_user):
    doc = db.query(Document).filter(Document.filename == "faktura_energia.pdf").one()
    r = client.post(f"/api/documents/{doc.id}/chunks/preview")
    assert r.status_code == 200
    assert r.json()["dimensions"] == EMBEDDING_DIM
    assert "412 350 kWh" in r.json()["chunks"][0]["text"]
    assert client.post("/api/documents/999999/chunks/preview").status_code == 404
    db.query(DocumentPage).filter(DocumentPage.document_id == doc.id).delete()
    db.commit()
    assert client.post(f"/api/documents/{doc.id}/chunks/preview").status_code == 409
