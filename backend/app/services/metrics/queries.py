from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Document, Metric
from app.schemas.metric import MetricOut


def _out(metric: Metric, document_name: str | None) -> MetricOut:
    fields = {c.key: getattr(metric, c.key) for c in Metric.__table__.columns}
    return MetricOut.model_validate({**fields, "document_name": document_name})


def visible_metrics(db: Session, project_id: int) -> list[MetricOut]:
    """Wskaźniki projektu bez odrzuconych (US 5.4), w kolejności E, S, G."""
    query = (
        select(Metric, Document.filename)
        .outerjoin(Document, Document.id == Metric.document_id)
        .where(Metric.project_id == project_id, Metric.status != "rejected")
        .order_by(Metric.pillar, Metric.indicator, Metric.id)
    )
    order = {"E": 0, "S": 1, "G": 2}
    rows = sorted(db.execute(query).all(), key=lambda row: order.get(row[0].pillar, 3))
    return [_out(metric, name) for metric, name in rows]


def one_metric(db: Session, metric: Metric) -> MetricOut:
    document = db.get(Document, metric.document_id) if metric.document_id else None
    return _out(metric, document.filename if document else None)
