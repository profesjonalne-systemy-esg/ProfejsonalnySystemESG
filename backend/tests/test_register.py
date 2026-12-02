import pytest

from app.models import User

DATA = {"email": "Jan@Firma.pl", "password": "Haslo1234", "full_name": "Jan Kowalski"}


def test_register_creates_specialist(anon):
    r = anon.post("/api/auth/register", json={**DATA, "role": "admin"})
    assert r.status_code == 201
    assert r.json()["email"] == "jan@firma.pl"
    assert r.json()["role"] == "specialist"
    assert "password" not in r.text


def test_password_is_hashed_with_bcrypt(anon, db):
    anon.post("/api/auth/register", json=DATA)
    user = db.query(User).one()
    assert user.password_hash != DATA["password"]
    assert user.password_hash.startswith("$2b$")


def test_duplicate_email_ignores_case(anon):
    anon.post("/api/auth/register", json=DATA)
    r = anon.post("/api/auth/register", json={**DATA, "email": "JAN@firma.PL"})
    assert r.status_code == 409


@pytest.mark.parametrize(
    "change",
    [
        {"email": "to-nie-email"},
        {"password": "krotk1"},
        {"password": "samelitery"},
        {"password": "12345678"},
        {"password": "ą1" * 40},
        {"full_name": "  "},
    ],
)
def test_invalid_data_is_rejected(anon, change):
    assert anon.post("/api/auth/register", json={**DATA, **change}).status_code == 422
