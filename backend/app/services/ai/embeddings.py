"""Zamiana tekstu na wektory.

Dostawca zależy od klucza w .env: OpenAI, potem Gemini, a bez klucza prosty wektor lokalny
(działa na słowach, nie na znaczeniu; tylko do pracy lokalnej i testów). Wektorów z różnych
modeli nie wolno porównywać, dlatego model jest zapisywany przy każdym fragmencie, a błąd
dostawcy przerywa pracę zamiast po cichu przełączać się na inny model.
"""

import hashlib
import math
import os
import re
from dataclasses import dataclass

from app.models.ai import EMBEDDING_DIM

OPENAI_MODEL = "text-embedding-3-small"
GEMINI_MODEL = "gemini-embedding-001"
LOCAL_MODEL = "local-hash"
BATCH = 64


class EmbeddingError(RuntimeError):
    pass


@dataclass(frozen=True)
class Embeddings:
    model: str
    vectors: list[list[float]]


def _normalize(vector: list[float]) -> list[float]:
    length = math.sqrt(sum(x * x for x in vector))
    return [x / length for x in vector] if length else vector


def _local(texts: list[str]) -> list[list[float]]:
    vectors = []
    for text in texts:
        vector = [0.0] * EMBEDDING_DIM
        for word in re.findall(r"\w+", text.lower()):
            digest = int.from_bytes(hashlib.sha256(word.encode()).digest()[:8], "big")
            vector[digest % EMBEDDING_DIM] += 1.0 if digest >> 63 else -1.0
        vectors.append(_normalize(vector))
    return vectors


def _openai(texts: list[str], key: str) -> list[list[float]]:
    from openai import OpenAI

    client = OpenAI(api_key=key)
    response = client.embeddings.create(model=OPENAI_MODEL, input=texts, dimensions=EMBEDDING_DIM)
    return [item.embedding for item in response.data]


def _gemini(texts: list[str], key: str) -> list[list[float]]:
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=key)
    config = types.EmbedContentConfig(output_dimensionality=EMBEDDING_DIM)
    response = client.models.embed_content(model=GEMINI_MODEL, contents=texts, config=config)
    return [_normalize(list(item.values)) for item in response.embeddings]


def embed(texts: list[str]) -> Embeddings:
    openai_key, gemini_key = os.getenv("OPENAI_API_KEY"), os.getenv("GEMINI_API_KEY")
    if openai_key:
        model, call = OPENAI_MODEL, lambda batch: _openai(batch, openai_key)
    elif gemini_key:
        model, call = GEMINI_MODEL, lambda batch: _gemini(batch, gemini_key)
    else:
        model, call = LOCAL_MODEL, _local

    vectors: list[list[float]] = []
    try:
        for i in range(0, len(texts), BATCH):
            vectors += call(texts[i : i + BATCH])
    except Exception as e:
        raise EmbeddingError(f"Dostawca embeddingów zwrócił błąd: {type(e).__name__}") from e
    if len(vectors) != len(texts) or any(len(v) != EMBEDDING_DIM for v in vectors):
        raise EmbeddingError("Dostawca zwrócił nieoczekiwaną liczbę lub długość wektorów")
    return Embeddings(model, vectors)
