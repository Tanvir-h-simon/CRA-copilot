from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.incidents.models import Incident


def get_incident(db: Session, incident_id: int) -> Incident | None:
    return db.get(Incident, incident_id)


def find_incident(db: Session, product_id: int, vulnerability_id: int) -> Incident | None:
    query = select(Incident).where(
        Incident.product_id == product_id,
        Incident.vulnerability_id == vulnerability_id,
    )
    return db.scalar(query)


def create_incident(db: Session, incident: Incident) -> Incident:
    db.add(incident)
    db.flush()
    return incident


def list_incidents(
    db: Session,
    product_id: int | None,
    status: str | None,
    open_only: bool,
) -> list[Incident]:
    query = select(Incident)
    if product_id is not None:
        query = query.where(Incident.product_id == product_id)
    if status is not None:
        query = query.where(Incident.status == status)
    if open_only:
        query = query.where(Incident.status.not_in(["final_report_sent", "closed"]))
    query = query.order_by(Incident.early_warning_due)
    return list(db.scalars(query))


def delete_incident(db: Session, incident: Incident) -> None:
    db.delete(incident)
    db.commit()
