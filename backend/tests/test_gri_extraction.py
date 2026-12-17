"""US 4.3: prompty GRI. Model językowy zastępujemy funkcją testową, która odpowiada JSON-em."""

import json

import pytest

from app.models import Document, Metric
from app.services.ai import client as llm
from app.services.ai.extraction import build_prompt, parse_response
from app.services.ai.gri import TOPICS


@pytest.fixture(autouse=True)
def no_keys(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)


def index_all(http, db, project):
    for document in db.query(Document).filter(Document.project_id == project.id):
        assert http.post(f"/api/documents/{document.id}/chunks").status_code == 201


def fragment_with(prompt: str, text: str) -> str:
    """Numer fragmentu (F1, F2…), w którym jest dany tekst."""
    for block in prompt.split("[F")[1:]:
        number, body = block.split("]", 1)
        if text in body:
            return f"F{number}"
    return ""


def fake_model(monkeypatch, answers):
    """answers: {kod GRI: funkcja(prompt) -> lista wskaźników}. Pozostałe tematy: pusta lista."""
    calls = []

    def complete(*, task, system, prompt, json_mode=False):
        calls.append((task, prompt, json_mode))
        code = next(t.code for t in TOPICS if f"Wskaźnik: {t.code} " in prompt)
        return json.dumps({"metrics": answers.get(code, lambda p: [])(prompt)})

    # klucza nie ustawiamy: wektory w testach liczy model lokalny
    monkeypatch.setattr(llm, "model_name", lambda: llm.GEMINI_CHAT_MODEL)
    monkeypatch.setattr(llm, "complete", complete)
    return calls


def energy(prompt):
    return [
        {
            "indicator": "GRI 302-1",
            "name": "Energia elektryczna",
            "value": 412.35,
            "unit": "MWh",
            "fragment": fragment_with(prompt, "412 350 kWh"),
            "quote": "Razem zużycie energii czynnej: 412 350 kWh",
            "confidence": 0.95,
        }
    ]


def test_metrics_are_saved_with_file_page_and_verified_quote(client, demo, db, monkeypatch):
    index_all(client, db, demo)
    calls = fake_model(monkeypatch, {"GRI 302-1": energy})
    r = client.post(f"/api/projects/{demo.id}/extract")
    assert r.status_code == 200
    body = r.json()
    assert (body["model"], body["created"], body["rejected"]) == ("gemini-2.5-flash", 1, [])
    faktura = db.query(Document).filter(Document.filename == "faktura_energia.pdf").one()
    [metric] = body["metrics"]
    assert (metric["document_id"], metric["page"], metric["value"]) == (faktura.id, 1, 412.35)
    assert metric["quote_verified"] is True
    assert len(calls) == len(TOPICS)
    assert all(task == "gri" and json_mode for task, _, json_mode in calls)


def test_prompt_lists_numbered_fragments_with_file_and_page(client, demo, db, monkeypatch):
    index_all(client, db, demo)
    calls = fake_model(monkeypatch, {})
    client.post(f"/api/projects/{demo.id}/extract")
    prompt = next(p for _, p, _ in calls if "GRI 302-1" in p)
    assert "[F1] plik: " in prompt and ", strona 1" in prompt
    assert '"indicator": "GRI 302-1"' in prompt


def test_quote_not_in_fragment_is_saved_as_unverified(client, demo, db, monkeypatch):
    index_all(client, db, demo)

    def invented(prompt):
        return [{**energy(prompt)[0], "quote": "Zużycie energii: 999 MWh"}]

    fake_model(monkeypatch, {"GRI 302-1": invented})
    [metric] = client.post(f"/api/projects/{demo.id}/extract").json()["metrics"]
    assert metric["quote_verified"] is False


def test_bad_answers_are_rejected_with_reason(client, demo, db, monkeypatch):
    index_all(client, db, demo)

    def bad(prompt):
        good = energy(prompt)[0]
        return [
            {**good, "fragment": "F9"},
            {**good, "indicator": "GRI 305-1"},
            {**good, "value": "dużo"},
            {**good, "confidence": 3},
            good,
        ]

    fake_model(monkeypatch, {"GRI 302-1": bad})
    body = client.post(f"/api/projects/{demo.id}/extract").json()
    assert body["created"] == 1
    assert len(body["rejected"]) == 4
    assert any("F9" in reason for reason in body["rejected"])


def test_rerun_replaces_pending_and_keeps_approved(client, demo, db, monkeypatch):
    index_all(client, db, demo)
    approved = db.query(Metric).filter(Metric.name == "Wypadki przy pracy").one()
    client.post(f"/api/projects/{demo.id}/metrics/{approved.id}/approve")
    fake_model(monkeypatch, {"GRI 302-1": energy})
    client.post(f"/api/projects/{demo.id}/extract")
    client.post(f"/api/projects/{demo.id}/extract")
    names = sorted(m.name for m in db.query(Metric).filter(Metric.project_id == demo.id))
    assert names == ["Energia elektryczna", "Wypadki przy pracy"]


def test_errors(client, demo, db, monkeypatch, as_user):
    url = f"/api/projects/{demo.id}/extract"
    assert client.post(url).status_code == 409  # brak zapisanych fragmentów
    index_all(client, db, demo)
    r = client.post(url)  # brak klucza
    assert r.status_code == 503 and "GEMINI_API_KEY" in r.json()["detail"]
    assert as_user("kierownik@demo.pl").post(url).status_code == 403


def test_provider_error_keeps_old_metrics(client, demo, db, monkeypatch):
    index_all(client, db, demo)

    def broken(system, prompt, json_mode, key):
        raise TimeoutError()

    monkeypatch.setattr(llm, "_provider", lambda: (llm.GEMINI_CHAT_MODEL, broken, "klucz"))
    before = db.query(Metric).count()
    r = client.post(f"/api/projects/{demo.id}/extract")
    assert r.status_code == 502 and "TimeoutError" in r.json()["detail"]
    assert db.query(Metric).count() == before


def test_provider_is_chosen_by_key(monkeypatch):
    with pytest.raises(llm.LLMNotConfigured):
        llm.complete(task="test", system="s", prompt="p")
    monkeypatch.setenv("GEMINI_API_KEY", "klucz-gemini")
    seen = []
    monkeypatch.setattr(llm, "_gemini", lambda *args: seen.append(args) or "odpowiedź")
    assert llm.complete(task="test", system="s", prompt="p", json_mode=True) == "odpowiedź"
    assert seen == [("s", "p", True, "klucz-gemini")]
    monkeypatch.setenv("OPENAI_API_KEY", "klucz-openai")
    assert llm.model_name() == llm.OPENAI_CHAT_MODEL
    monkeypatch.setattr(llm, "_gemini", lambda *args: "  ")
    monkeypatch.delenv("OPENAI_API_KEY")
    with pytest.raises(llm.LLMError):
        llm.complete(task="test", system="s", prompt="p")


def test_parse_response_accepts_code_fences():
    text = '```json\n{"metrics": [{"indicator": "GRI 2-9"}]}\n```'
    assert parse_response(text) == [{"indicator": "GRI 2-9"}]
    with pytest.raises(ValueError):
        parse_response('{"wynik": []}')


def test_every_topic_builds_a_prompt():
    for topic in TOPICS:
        assert topic.code in build_prompt(topic, [])
