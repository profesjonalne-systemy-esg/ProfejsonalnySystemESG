"""Epik 5: weryfikacja wskaźników."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user, get_editable_project, get_project
from app.models import AuditEntry, Metric, Project, User
from app.schemas.metric import MetricOut, MetricSource
from app.services.metrics import queries, source

router = APIRouter(prefix="/api/projects/{project_id}/metrics", tags=["metrics"])


@router.get("", response_model=list[MetricOut])
def list_metrics(project: Project = Depends(get_project), db: Session = Depends(get_db)):
    return queries.visible_metrics(db, project.id)


@router.get("/{metric_id}/source", response_model=MetricSource)
def metric_source(
    metric_id: int, project: Project = Depends(get_project), db: Session = Depends(get_db)
):
    """US 5.2: tekst strony, z której pochodzi wskaźnik, z zaznaczonym cytatem."""
    metric = db.get(Metric, metric_id)
    if metric is None or metric.project_id != project.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Wskaźnik nie istnieje")
    return source.metric_source(db, metric)


@router.post("/{metric_id}/approve", response_model=MetricOut)
def approve_metric(
    metric_id: int,
    project: Project = Depends(get_editable_project),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    metric = db.get(Metric, metric_id)
    if metric is None or metric.project_id != project.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Wskaźnik nie istnieje")
    if metric.status != "approved":
        db.add(
            AuditEntry(
                project_id=project.id,
                user_id=user.id,
                action="approve",
                entity="metric",
                entity_id=metric.id,
                before={"status": metric.status},
                after={"status": "approved", "value": metric.value, "unit": metric.unit},
            )
        )
        metric.status = "approved"
        metric.reviewed_by_id = user.id
        metric.reviewed_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(metric)
    return queries.one_metric(db, metric)
