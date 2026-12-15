from app.models import DocumentPage, Metric, User
from app.services.metrics.source import find_quote


def energy(db):
    return db.query(Metric).filter(Metric.name == "Energia elektryczna").one()


def url(project, metric):
    return f"/api/projects/{project.id}/metrics/{metric.id}/source"


def test_source_shows_page_with_highlighted_quote(client, demo, db):
    metric = energy(db)
    r = client.get(url(demo, metric))
    assert r.status_code == 200
    body = r.json()
    assert (body["document_name"], body["page"], body["page_label"]) == (
        "faktura_energia.pdf",
        1,
        "Strona 1",
    )
    assert body["quote_found"] is True
    page = db.query(DocumentPage).filter(DocumentPage.document_id == metric.document_id).one()
    assert "".join(part["text"] for part in body["parts"]) == page.text
    [marked] = [part["text"] for part in body["parts"] if part["highlight"]]
    assert marked == "Razem zużycie energii czynnej: 412 350 kWh"


def test_quote_is_found_despite_different_spaces(client, demo, db):
    metric = energy(db)
    page = db.query(DocumentPage).filter(DocumentPage.document_id == metric.document_id).one()
    page.text = page.text.replace("energii czynnej:", "ENERGII\n  czynnej:")
    db.commit()
    body = client.get(url(demo, metric)).json()
    assert body["quote_found"] is True
    assert [p["text"] for p in body["parts"] if p["highlight"]] == [
        "Razem zużycie ENERGII\n  czynnej: 412 350 kWh"
    ]


def test_missing_quote_and_manual_value(client, demo, db):
    metric = energy(db)
    metric.quote = "Tego zdania nie ma w dokumencie"
    db.commit()
    body = client.get(url(demo, metric)).json()
    assert body["quote_found"] is False
    assert [p["highlight"] for p in body["parts"]] == [False]

    manual = Metric(
        project_id=demo.id,
        indicator="GRI 303-5",
        pillar="E",
        name="Woda",
        value=1,
        unit="m3",
    )
    db.add(manual)
    db.commit()
    body = client.get(url(demo, manual)).json()
    assert (body["document_name"], body["parts"], body["quote_found"]) == (None, [], False)


def test_foreign_metric_is_hidden(client, demo, db, as_user):
    metric = energy(db)
    assert client.get(f"/api/projects/{demo.id}/metrics/999999/source").status_code == 404
    db.add(User(email="inny@demo.pl", full_name="Inny", password_hash="x"))
    db.commit()
    assert as_user("inny@demo.pl").get(url(demo, metric)).status_code == 404
    assert as_user("kierownik@demo.pl").get(url(demo, metric)).status_code == 200


def test_find_quote():
    assert find_quote("abc Razem 5 kWh", "Razem 5 kWh") == (4, 15)
    assert find_quote("Razem\n5   kwh", "razem 5 kWh") == (0, 13)
    assert find_quote("tekst", None) is None
    assert find_quote("tekst", "  ") is None
