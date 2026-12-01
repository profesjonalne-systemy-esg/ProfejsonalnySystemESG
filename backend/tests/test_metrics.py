from app.models import AuditEntry, Metric, Project


def url(project):
    return f"/api/projects/{project.id}/metrics"


def test_list_is_grouped_and_has_source(client, demo):
    rows = client.get(url(demo)).json()
    assert [r["pillar"] for r in rows] == ["E", "S", "S", "G", "G"]
    assert rows[0]["document_name"] == "faktura_energia.pdf"
    assert rows[0]["page"] == 1
    assert "412 350 kWh" in rows[0]["quote"]


def test_rejected_metrics_are_hidden(client, demo, db):
    metric = db.query(Metric).first()
    metric.status = "rejected"
    db.commit()
    assert metric.id not in [r["id"] for r in client.get(url(demo)).json()]


def test_approve_saves_who_and_when_once(client, demo, db):
    metric_id = client.get(url(demo)).json()[0]["id"]
    for _ in range(2):
        r = client.post(f"{url(demo)}/{metric_id}/approve")
        assert r.status_code == 200 and r.json()["status"] == "approved"
        assert r.json()["reviewed_at"]
    entry = db.query(AuditEntry).one()
    assert (entry.action, entry.entity_id, entry.user_id) == ("approve", metric_id, demo.owner_id)


def test_cannot_approve_in_locked_or_other_project(client, demo, db, as_user):
    metric_id = client.get(url(demo)).json()[0]["id"]
    other = Project(name="Inny", company_name="X", year=2025, owner_id=demo.owner_id)
    db.add(other)
    db.commit()
    assert client.post(f"{url(other)}/{metric_id}/approve").status_code == 404
    assert as_user("kierownik@demo.pl").post(f"{url(demo)}/{metric_id}/approve").status_code == 403
    demo.status = "in_review"
    db.commit()
    owner = as_user("specjalista@demo.pl")
    assert owner.post(f"{url(demo)}/{metric_id}/approve").status_code == 409
    assert owner.get(url(demo)).status_code == 200
