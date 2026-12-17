"""US 4.3: wyciąganie wskaźników GRI z dokumentów przez model językowy (RAG).

Dla każdego tematu GRI:
1. wyszukujemy w pgvector kilka najbliższych fragmentów dokumentów projektu (US 4.2),
2. wysyłamy je do modelu z promptem, numerując je F1, F2…,
3. model zwraca JSON z wartością, jednostką, numerem fragmentu i dokładnym cytatem,
4. sprawdzamy odpowiedź i zapisujemy wskaźniki do weryfikacji (status pending).

Plik i stronę bierzemy z fragmentu wskazanego przez model, a nie z jego słów,
więc model nie może wymyślić źródła. Cytat sprawdzamy w tekście fragmentu.
"""

import json
import re
from dataclasses import dataclass, field

from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models import Chunk, Document, Metric, Project
from app.services.ai import client
from app.services.ai.gri import TOPICS, Topic
from app.services.ai.index import Hit, search

FRAGMENTS_PER_TOPIC = 4

SYSTEM = """Jesteś analitykiem raportowania ESG według standardów GRI.
Wyciągasz liczby wyłącznie z podanych fragmentów dokumentów firmy budowlanej.
Zasady:
- Nie zgaduj i nie licz szacunków. Jeśli fragmenty nie zawierają wartości, zwróć pustą listę.
- quote to dokładny, nieprzetłumaczony cytat z fragmentu (jedna linia lub zdanie), \
w którym jest ta liczba.
- fragment to numer fragmentu, z którego pochodzi cytat, np. "F2".
- value to liczba (kropka dziesiętna, bez spacji i jednostki). Przelicz jednostki tylko wtedy, \
gdy polecenie o to prosi.
- confidence od 0 do 1: jak bardzo cytat jednoznacznie podaje tę wartość.
Odpowiadasz wyłącznie obiektem JSON."""

PROMPT = """Wskaźnik: {code} {title}
Szukane dane: {hint}

Fragmenty dokumentów:
{fragments}

Zwróć JSON w formacie:
{{"metrics": [{{"indicator": "{code}", "name": "krótka polska nazwa", "value": 0, \
"unit": "jednostka", "fragment": "F1", "quote": "dokładny cytat", "confidence": 0.9}}]}}"""


class NoChunks(ValueError):
    pass


class FoundMetric(BaseModel):
    """Jeden wskaźnik w odpowiedzi modelu. Pola spoza schematu są ignorowane."""

    indicator: str
    name: str = Field(min_length=1, max_length=255)
    value: float
    unit: str = Field(min_length=1, max_length=40)
    fragment: str
    quote: str = Field(min_length=1)
    confidence: float = Field(ge=0, le=1)


@dataclass
class ExtractionResult:
    model: str
    created: list[Metric] = field(default_factory=list)
    rejected: list[str] = field(default_factory=list)  # dlaczego odrzuciliśmy część odpowiedzi


def build_prompt(topic: Topic, hits: list[Hit]) -> str:
    fragments = "\n\n".join(
        f"[F{i}] plik: {hit.filename}, strona {hit.chunk.page}\n{hit.chunk.text}"
        for i, hit in enumerate(hits, 1)
    )
    return PROMPT.format(code=topic.code, title=topic.title, hint=topic.hint, fragments=fragments)


def parse_response(text: str) -> list[dict]:
    """Lista surowych wskaźników z odpowiedzi. Zdejmuje ``` które modele lubią dodawać."""
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    data = json.loads(text)
    items = data.get("metrics") if isinstance(data, dict) else None
    if not isinstance(items, list):
        raise ValueError("brak listy metrics")
    return items


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def _check(raw: dict, topic: Topic, hits: list[Hit]) -> tuple[FoundMetric, Hit]:
    found = FoundMetric.model_validate(raw)
    if found.indicator.strip().upper() != topic.code.upper():
        raise ValueError(f"wskaźnik {found.indicator} spoza tematu {topic.code}")
    number = re.fullmatch(r"\s*F?(\d+)\s*", found.fragment, re.IGNORECASE)
    if not number or not 1 <= int(number.group(1)) <= len(hits):
        raise ValueError(f"nieistniejący fragment {found.fragment}")
    return found, hits[int(number.group(1)) - 1]


def extract_topic(
    db: Session, project: Project, topic: Topic, approved: set, result: ExtractionResult
) -> None:
    _, hits = search(db, project.id, topic.query, FRAGMENTS_PER_TOPIC)
    if not hits:
        return
    answer = client.complete(
        task="gri", system=SYSTEM, prompt=build_prompt(topic, hits), json_mode=True
    )
    try:
        items = parse_response(answer)
    except ValueError as e:  # json.JSONDecodeError też jest ValueError
        result.rejected.append(f"{topic.code}: odpowiedź nie jest poprawnym JSON ({e})")
        return
    for raw in items:
        try:
            found, hit = _check(raw, topic, hits)
        except (ValidationError, ValueError, TypeError) as e:
            reason = e.errors()[0]["msg"] if isinstance(e, ValidationError) else str(e)
            result.rejected.append(f"{topic.code}: {reason}")
            continue
        if (topic.code, found.value) in approved:
            result.rejected.append(f"{topic.code}: {found.name} jest już zatwierdzony")
            continue
        metric = Metric(
            project_id=project.id,
            document_id=hit.chunk.document_id,
            indicator=topic.code,
            pillar=topic.pillar,
            name=found.name.strip(),
            value=found.value,
            unit=found.unit.strip(),
            page=hit.chunk.page,
            quote=found.quote.strip(),
            quote_verified=_normalize(found.quote) in _normalize(hit.chunk.text),
            confidence=found.confidence,
        )
        db.add(metric)
        result.created.append(metric)


def extract_project(db: Session, project: Project) -> ExtractionResult:
    """Wyciąga wskaźniki z całego projektu.

    Niezatwierdzone wskaźniki z dokumentów (wynik poprzedniego uruchomienia) są zastępowane,
    zatwierdzone i wpisane ręcznie zostają. Zapis dopiero na końcu: błąd modelu w połowie
    niczego nie kasuje.
    """
    has_chunks = db.scalar(
        select(Chunk.id).join(Document).where(Document.project_id == project.id).limit(1)
    )
    if not has_chunks:
        raise NoChunks(
            "Projekt nie ma zapisanych fragmentów. Najpierw: POST /api/documents/{id}/chunks"
        )
    result = ExtractionResult(model=client.model_name())
    approved = set(
        db.execute(
            select(Metric.indicator, Metric.value).where(
                Metric.project_id == project.id, Metric.status == "approved"
            )
        ).all()
    )
    try:
        db.execute(
            delete(Metric).where(
                Metric.project_id == project.id,
                Metric.status == "pending",
                Metric.document_id.is_not(None),
            )
        )
        for topic in TOPICS:
            extract_topic(db, project, topic, approved, result)
        db.commit()
    except Exception:
        db.rollback()
        raise
    for metric in result.created:
        db.refresh(metric)
    return result
