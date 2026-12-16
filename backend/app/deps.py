"""Wspólne zależności. Plik należy do Epiku 2.

Pozostałe epiki tylko importują get_current_user i get_project.
"""

import os

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Project, User
from app.services.auth.tokens import TokenNotConfigured, read_token

DEMO_EMAIL = "specjalista@demo.pl"


def demo_mode() -> bool:
    """Tryb deweloperski: bez logowania działamy jako użytkownik demo. Domyślnie wyłączony."""
    return os.getenv("AUTH_DEMO", "false").lower() == "true"


bearer = HTTPBearer(auto_error=False, description="Token z POST /api/auth/login")


def _unauthorized(message: str) -> HTTPException:
    return HTTPException(
        status.HTTP_401_UNAUTHORIZED, message, headers={"WWW-Authenticate": "Bearer"}
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    """Użytkownik z tokena JWT. Bez tokena tylko w trybie demo działamy jako użytkownik demo."""
    if credentials is not None:
        try:
            user_id = read_token(credentials.credentials)
        except TokenNotConfigured as e:
            raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(e)) from None
        user = db.get(User, user_id) if user_id is not None else None
        # is_active sprawdzamy przy każdym żądaniu: zablokowane konto traci dostęp od razu
        if user is None or not user.is_active:
            raise _unauthorized("Sesja wygasła albo token jest nieprawidłowy. Zaloguj się ponownie")
        return user
    user = db.scalar(select(User).where(User.email == DEMO_EMAIL)) if demo_mode() else None
    if user is None:
        raise _unauthorized("Zaloguj się, aby kontynuować")
    return user


def can_see_project(user: User, project: Project) -> bool:
    return project.owner_id == user.id or user.role in ("manager", "admin")


def get_project(
    project_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> Project:
    """Projekt z adresu URL. Cudzy projekt wygląda tak samo jak nieistniejący (404)."""
    project = db.get(Project, project_id)
    if project is None or not can_see_project(user, project):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Projekt nie istnieje")
    return project


def get_editable_project(
    project: Project = Depends(get_project), user: User = Depends(get_current_user)
) -> Project:
    """Projekt, który wolno zmieniać: własny i nieprzekazany do weryfikacji."""
    if project.owner_id != user.id and user.role != "admin":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Nie możesz zmieniać tego projektu")
    if project.status in ("in_review", "approved"):
        raise HTTPException(status.HTTP_409_CONFLICT, "Projekt jest zablokowany do edycji")
    return project
