"""Podział tekstu na fragmenty. Długość w tokenach jest szacowana (ok. 3 znaki polskiego tekstu)."""

import math
import re
from dataclasses import dataclass

CHUNK_TOKENS = 500
OVERLAP_TOKENS = 50
CHARS_PER_TOKEN = 3


@dataclass(frozen=True)
class TextChunk:
    page: int
    position: int
    text: str


def estimate_tokens(text: str) -> int:
    return math.ceil(len(text) / CHARS_PER_TOKEN)


def _pieces(text: str, limit: int) -> list[str]:
    """Linie, a gdy linia jest za długa: zdania, a w ostateczności kawałki o stałej długości."""
    pieces = []
    for line in text.splitlines(keepends=True):
        if estimate_tokens(line) <= limit:
            pieces.append(line)
            continue
        for sentence in re.split(r"(?<=[.!?;])(?=\s)", line):
            size = limit * CHARS_PER_TOKEN
            pieces += [sentence[i : i + size] for i in range(0, len(sentence), size)]
    return pieces


def chunk_page(
    page: int, text: str, limit: int = CHUNK_TOKENS, overlap: int = OVERLAP_TOKENS
) -> list[TextChunk]:
    """Fragment nigdy nie łączy dwóch stron, dzięki czemu znamy stronę każdego cytatu."""
    chunks: list[TextChunk] = []
    current: list[str] = []
    fresh = False  # czy current zawiera coś poza zakładką z poprzedniego fragmentu

    def flush() -> None:
        body = "".join(current).strip()
        if body:
            chunks.append(TextChunk(page, len(chunks), body))

    for piece in _pieces(text, limit):
        if fresh and estimate_tokens("".join(current) + piece) > limit:
            flush()
            tail: list[str] = []
            for previous in reversed(current):
                if estimate_tokens(previous + "".join(tail)) > overlap:
                    break
                tail.insert(0, previous)
            # zakładka jest pomijana, gdy razem z nowym kawałkiem przekroczyłaby limit
            current = tail if estimate_tokens("".join(tail) + piece) <= limit else []
            fresh = False
        current.append(piece)
        fresh = True
    if fresh:
        flush()
    return chunks
