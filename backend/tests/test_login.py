from datetime import datetime, timedelta, timezone

import jwt
import pytest

from app.models import User

SECRET = "sekret-tylko-do-testow-" + "x" * 32


@pytest.fixture(autouse=True)
def secret(monkeypatch):
    monkeypatch.setenv("JWT_SECRET", SECRET)


def login(anon, email="specjalista@demo.pl", password="Demo1234"):
    return anon.post("/api/auth/login", json={"email": email, "password": password})


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


def test_login_returns_working_token(anon, demo):
    r = login(anon, email=" Specjalista@Demo.pl ")
    assert r.status_code == 200
    body = r.json()
    assert body["token_type"] == "bearer"
    assert body["expires_in"] == 12 * 3600
    assert body["user"]["email"] == "specjalista@demo.pl"
    me = anon.get("/api/auth/me", headers=bearer(body["access_token"]))
    assert me.status_code == 200
    assert me.json()["email"] == "specjalista@demo.pl"


def test_token_has_only_user_id_and_dates(anon, demo):
    token = login(anon).json()["access_token"]
    payload = jwt.decode(token, SECRET, algorithms=["HS256"])
    assert set(payload) == {"sub", "iat", "exp"}


@pytest.mark.parametrize("path", ["/api/auth/me", "/api/projects", "/api/projects/{id}/metrics"])
def test_protected_endpoints_require_token(anon, demo, path):
    url = path.format(id=demo.id)
    assert anon.get(url).status_code == 401
    token = login(anon).json()["access_token"]
    assert anon.get(url, headers=bearer(token)).status_code == 200


@pytest.mark.parametrize(
    "email, password",
    [
        ("specjalista@demo.pl", "Zle12345"),
        ("nikogo-takiego@demo.pl", "Demo1234"),
        ("to-nie-jest-email", "Demo1234"),
        ("specjalista@demo.pl", "x" * 100),
    ],
)
def test_wrong_login_gives_one_message(anon, demo, email, password):
    r = login(anon, email, password)
    assert r.status_code == 401
    assert r.json()["detail"] == "Nieprawidłowy e-mail lub hasło"


def test_bad_expired_and_forged_tokens_are_rejected(anon, demo, db):
    user_id = db.query(User).filter(User.email == "specjalista@demo.pl").one().id
    now = datetime.now(timezone.utc)
    expired = jwt.encode(
        {"sub": str(user_id), "exp": now - timedelta(minutes=1)}, SECRET, algorithm="HS256"
    )
    forged = jwt.encode(
        {"sub": str(user_id), "exp": now + timedelta(hours=1)}, "inny-" + SECRET, algorithm="HS256"
    )
    no_user = jwt.encode({"sub": "999999", "exp": now + timedelta(hours=1)}, SECRET, "HS256")
    for token in ("abc", expired, forged, no_user):
        r = anon.get("/api/auth/me", headers=bearer(token))
        assert r.status_code == 401
        assert r.headers["www-authenticate"] == "Bearer"


def test_blocked_account_loses_access_at_once(anon, demo, db):
    token = login(anon).json()["access_token"]
    user = db.query(User).filter(User.email == "specjalista@demo.pl").one()
    user.is_active = False
    db.commit()
    assert anon.get("/api/auth/me", headers=bearer(token)).status_code == 401
    assert login(anon).status_code == 401


def test_missing_secret_is_reported(anon, demo, monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "za-krotki")
    r = login(anon)
    assert r.status_code == 503
    assert "JWT_SECRET" in r.json()["detail"]


def test_demo_mode_still_works_without_token(anon, demo, monkeypatch):
    monkeypatch.setenv("AUTH_DEMO", "true")
    assert anon.get("/api/auth/me").json()["email"] == "specjalista@demo.pl"
    # zły token nie przełącza po cichu na użytkownika demo
    assert anon.get("/api/auth/me", headers=bearer("abc")).status_code == 401
