"""Tokeny JWT (US 2.2).

Token jest podpisany, a nie zaszyfrowany: każdy może go odczytać, ale bez JWT_SECRET nie da się
go podrobić ani zmienić. Dlatego w środku jest tylko id użytkownika i daty, bez danych osobowych.
"""

import os
from datetime import datetime, timedelta, timezone

import jwt

ALGORITHM = "HS256"
LIFETIME = timedelta(hours=12)
MIN_SECRET_LENGTH = 32


class TokenNotConfigured(RuntimeError):
    pass


def _secret() -> str:
    secret = os.getenv("JWT_SECRET", "")
    if len(secret) < MIN_SECRET_LENGTH:
        raise TokenNotConfigured("Serwer nie ma ustawionego JWT_SECRET (min. 32 znaki) w .env")
    return secret


def create_token(user_id: int) -> str:
    now = datetime.now(timezone.utc)
    payload = {"sub": str(user_id), "iat": now, "exp": now + LIFETIME}
    return jwt.encode(payload, _secret(), algorithm=ALGORITHM)


def read_token(token: str) -> int | None:
    """Id użytkownika z ważnego tokena. Zły podpis, zła treść albo minięta data dają None."""
    secret = _secret()
    try:
        payload = jwt.decode(
            token, secret, algorithms=[ALGORITHM], options={"require": ["sub", "exp"]}
        )
        return int(payload["sub"])
    except (jwt.InvalidTokenError, ValueError):
        return None
