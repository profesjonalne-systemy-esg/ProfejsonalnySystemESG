"""Jedyne wejście do modelu językowego. Plik należy do Epiku 4.

Dostawca zależy od klucza w .env, tak jak przy wektorach: OpenAI, potem Gemini.
Bez klucza complete() rzuca LLMNotConfigured: nie udajemy odpowiedzi modelu.
Epik 5 (US 5.5) i Epik 6 (US 6.3) wywołują tylko complete() i obsługują oba wyjątki.
"""

import os

OPENAI_CHAT_MODEL = "gpt-4o-mini"
GEMINI_CHAT_MODEL = "gemini-2.5-flash"


class LLMNotConfigured(RuntimeError):
    """Brak klucza API w .env."""


class LLMError(RuntimeError):
    """Dostawca zwrócił błąd albo pustą odpowiedź."""


def _openai(system: str, prompt: str, json_mode: bool, key: str) -> str:
    from openai import OpenAI

    extra = {"response_format": {"type": "json_object"}} if json_mode else {}
    response = OpenAI(api_key=key).chat.completions.create(
        model=OPENAI_CHAT_MODEL,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": prompt}],
        temperature=0,
        **extra,
    )
    return response.choices[0].message.content or ""


def _gemini(system: str, prompt: str, json_mode: bool, key: str) -> str:
    from google import genai
    from google.genai import types

    config = types.GenerateContentConfig(
        system_instruction=system,
        temperature=0,
        response_mime_type="application/json" if json_mode else "text/plain",
    )
    response = genai.Client(api_key=key).models.generate_content(
        model=GEMINI_CHAT_MODEL, contents=prompt, config=config
    )
    return response.text or ""


def _provider():
    """(model, funkcja wywołania, klucz) według kluczy w .env."""
    if key := os.getenv("OPENAI_API_KEY"):
        return OPENAI_CHAT_MODEL, _openai, key
    if key := os.getenv("GEMINI_API_KEY"):
        return GEMINI_CHAT_MODEL, _gemini, key
    raise LLMNotConfigured("Brak klucza OPENAI_API_KEY albo GEMINI_API_KEY w pliku .env")


def model_name() -> str:
    return _provider()[0]


def complete(*, task: str, system: str, prompt: str, json_mode: bool = False) -> str:
    """Odpowiedź modelu jako tekst. task opisuje cel wywołania (np. "gri", "rewrite").

    json_mode=True prosi dostawcę o odpowiedź w formacie JSON.
    """
    _, call, key = _provider()
    try:
        text = call(system, prompt, json_mode, key)
    except Exception as e:
        raise LLMError(f"Model językowy zwrócił błąd: {type(e).__name__}") from e
    if not text.strip():
        raise LLMError("Model językowy zwrócił pustą odpowiedź")
    return text
