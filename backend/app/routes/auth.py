"""Epik 2: rejestracja, logowanie."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import User
from app.schemas.auth import LoginIn, RegisterIn, TokenOut
from app.schemas.user import UserOut
from app.services.auth.passwords import DUMMY_HASH, hash_password, verify_password
from app.services.auth.tokens import LIFETIME, TokenNotConfigured, create_token

router = APIRouter(prefix="/api/auth", tags=["auth"])

EMAIL_TAKEN = "Konto z tym adresem e-mail już istnieje"
INVALID_LOGIN = "Nieprawidłowy e-mail lub hasło"


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(body: RegisterIn, db: Session = Depends(get_db)):
    """Nowe konto zawsze ma rolę specialist. Role nadaje administrator (US 2.3)."""
    if db.scalar(select(User.id).where(User.email == body.email)):
        raise HTTPException(status.HTTP_409_CONFLICT, EMAIL_TAKEN)
    user = User(
        email=body.email, full_name=body.full_name, password_hash=hash_password(body.password)
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:  # dwie rejestracje tego samego adresu w tej samej chwili
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, EMAIL_TAKEN) from None
    db.refresh(user)
    return user


@router.post("/login", response_model=TokenOut)
def login(body: LoginIn, db: Session = Depends(get_db)):
    """Zwraca token JWT. Wysyłaj go w nagłówku: Authorization: Bearer <token>."""
    user = db.scalar(select(User).where(User.email == body.email))
    # hash liczymy zawsze, także gdy konta nie ma, żeby czas odpowiedzi był podobny
    password_ok = verify_password(body.password, user.password_hash if user else DUMMY_HASH)
    if user is None or not password_ok or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, INVALID_LOGIN)
    try:
        token = create_token(user.id)
    except TokenNotConfigured as e:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(e)) from None
    return TokenOut(
        access_token=token,
        expires_in=int(LIFETIME.total_seconds()),
        user=UserOut.model_validate(user),
    )


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user
