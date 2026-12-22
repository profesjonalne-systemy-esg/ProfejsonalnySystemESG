"""US 3.3: odczyt tekstu z PDF. Pliki PDF budujemy w teście, żeby nie trzymać ich w repozytorium."""

from app.models import Document, DocumentPage


def make_pdf(*pages: str) -> bytes:
    """Najprostszy poprawny PDF: jedna linia tekstu na stronę (pusty tekst = strona bez tekstu)."""
    kids = " ".join(f"{3 + 2 * i} 0 R" for i in range(len(pages)))
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        f"<< /Type /Pages /Kids [{kids}] /Count {len(pages)} >>".encode(),
    ]
    font = 3 + 2 * len(pages)
    for i, text in enumerate(pages):
        content = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode() if text else b""
        objects.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents {4 + 2 * i} 0 R "
            f"/Resources << /Font << /F1 {font} 0 R >> >> >>".encode()
        )
        objects.append(b"<< /Length %d >>\nstream\n%s\nendstream" % (len(content), content))
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")

    out, offsets = b"%PDF-1.4\n", []
    for number, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n%s\nendobj\n" % (number, body)
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    out += b"".join(b"%010d 00000 n \n" % offset for offset in offsets)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (
        len(objects) + 1,
        xref,
    )
    return out


def upload(client, project, name, data):
    r = client.post(f"/api/projects/{project.id}/documents", files=[("files", (name, data))])
    assert r.status_code == 201
    return r.json()[0]


def pages(db, document_id):
    query = db.query(DocumentPage).filter(DocumentPage.document_id == document_id)
    return [(p.page, p.label, p.text) for p in query.order_by(DocumentPage.page)]


def test_pdf_text_is_saved_per_page(client, demo, db):
    pdf = make_pdf("Zuzycie energii: 1200 kWh", "Odpady: 15 Mg")
    doc = upload(client, demo, "raport.pdf", pdf)
    assert doc["status"] == "processing"  # odczyt rusza po wysłaniu odpowiedzi
    assert pages(db, doc["id"]) == [
        (1, "Strona 1", "Zuzycie energii: 1200 kWh"),
        (2, "Strona 2", "Odpady: 15 Mg"),
    ]
    listed = next(d for d in client.get(f"/api/projects/{demo.id}/documents").json())
    assert (listed["status"], listed["page_count"], listed["error"]) == ("processed", 2, None)


def test_pages_endpoint_returns_text_in_order(client, demo):
    doc = upload(client, demo, "raport.pdf", make_pdf("Pierwsza", "Druga"))
    r = client.get(f"/api/documents/{doc['id']}/pages")
    assert [(p["page"], p["text"]) for p in r.json()] == [(1, "Pierwsza"), (2, "Druga")]


def test_empty_page_keeps_real_page_numbers(client, demo, db):
    doc = upload(client, demo, "raport.pdf", make_pdf("Pierwsza", "", "Trzecia"))
    assert [page for page, _, _ in pages(db, doc["id"])] == [1, 3]


def test_scan_without_text_fails_with_message(client, demo, db):
    doc = upload(client, demo, "skan.pdf", make_pdf(""))
    saved = db.get(Document, doc["id"])
    assert saved.status == "failed"
    assert "OCR" in saved.error
    assert pages(db, doc["id"]) == []


def test_broken_pdf_fails_without_server_details(client, demo, db):
    doc = upload(client, demo, "zly.pdf", b"to nie jest pdf")
    saved = db.get(Document, doc["id"])
    assert saved.status == "failed"
    assert "uszkodzony" in saved.error
    assert "/" not in saved.error  # bez ścieżki na serwerze


def test_txt_in_utf8_and_windows_encoding(client, demo, db):
    doc = upload(client, demo, "dane.txt", "Zużycie wody: 300 m³".encode())
    assert pages(db, doc["id"]) == [(1, "Tekst", "Zużycie wody: 300 m³")]
    doc = upload(client, demo, "stary.txt", "Łączna liczba pracowników: 120".encode("cp1250"))
    assert pages(db, doc["id"])[0][2] == "Łączna liczba pracowników: 120"


def test_other_formats_wait_for_next_story(client, demo, db):
    doc = upload(client, demo, "dane.xlsx", b"PK")
    assert db.get(Document, doc["id"]).status == "uploaded"
    assert client.post(f"/api/documents/{doc['id']}/extract").status_code == 409


def test_extract_again_replaces_pages(client, demo, db, monkeypatch):
    doc = upload(client, demo, "raport.pdf", make_pdf("Stara wersja"))
    saved = db.get(Document, doc["id"])
    with open(saved.file_path, "wb") as f:
        f.write(make_pdf("Nowa wersja", "Dodatkowa strona"))
    r = client.post(f"/api/documents/{doc['id']}/extract")
    assert r.status_code == 200
    assert (r.json()["status"], r.json()["page_count"]) == ("processed", 2)
    assert [text for _, _, text in pages(db, doc["id"])] == ["Nowa wersja", "Dodatkowa strona"]


def test_access_rules(client, demo, as_user):
    doc = upload(client, demo, "raport.pdf", make_pdf("Tekst"))
    manager = as_user("kierownik@demo.pl")
    assert manager.get(f"/api/documents/{doc['id']}/pages").status_code == 200
    assert manager.post(f"/api/documents/{doc['id']}/extract").status_code == 403
    assert client.get("/api/documents/999999/pages").status_code == 404
