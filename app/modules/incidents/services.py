from datetime import datetime

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.modules.incidents import clocks, repositories
from app.modules.incidents.models import Incident
from app.modules.incidents.schemas import IncidentCreate, IncidentRead, IncidentUpdate
from app.modules.products import services as products_services
from app.modules.scanner import repositories as scanner_repositories
from app.modules.scanner.models import Vulnerability


def new_incident(product_id: int, vulnerability_id: int, aware_at: datetime) -> Incident:
    return Incident(
        product_id=product_id,
        vulnerability_id=vulnerability_id,
        status="open",
        aware_at=aware_at,
        early_warning_due=clocks.early_warning_deadline(aware_at),
        notification_due=clocks.notification_deadline(aware_at),
    )


def open_incidents_from_scan(db: Session, product_id: int) -> int:
    """After a scan: open an incident for every open KEV finding of an EU product.

    Does not commit: the scan commits everything together.
    """
    product = products_services.get_product_or_404(db, product_id)
    if not product.on_eu_market:
        return 0  # the CRA only applies to products sold in the EU

    kev_findings = scanner_repositories.list_findings(db, product_id, status="open", only_kev=True)
    opened = 0
    for finding in kev_findings:
        existing = repositories.find_incident(db, product_id, finding.vulnerability_id)
        if existing is None:
            incident = new_incident(product_id, finding.vulnerability_id, clocks.utc_now())
            repositories.create_incident(db, incident)
            opened += 1
    return opened


def to_incident_read(incident: Incident) -> IncidentRead:
    now = clocks.utc_now()
    deadline_name, deadline_at = clocks.next_deadline(
        incident.status,
        incident.early_warning_due,
        incident.notification_due,
        incident.final_report_due,
    )
    left = clocks.hours_left(deadline_at, now)

    return IncidentRead(
        id=incident.id,
        product_id=incident.product_id,
        product_name=incident.product.name,
        vulnerability_id=incident.vulnerability_id,
        cve_id=incident.vulnerability.cve_id,
        severity=incident.vulnerability.severity,
        status=incident.status,
        aware_at=incident.aware_at,
        early_warning_due=incident.early_warning_due,
        notification_due=incident.notification_due,
        fix_available_at=incident.fix_available_at,
        final_report_due=incident.final_report_due,
        next_deadline=deadline_name,
        next_deadline_at=deadline_at,
        hours_left=left,
        overdue=left is not None and left < 0,
    )


def get_incident_or_404(db: Session, incident_id: int) -> Incident:
    incident = repositories.get_incident(db, incident_id)
    if incident is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident not found",
        )
    return incident


def create_incident(db: Session, data: IncidentCreate) -> IncidentRead:
    products_services.get_product_or_404(db, data.product_id)
    if db.get(Vulnerability, data.vulnerability_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vulnerability not found",
        )
    if repositories.find_incident(db, data.product_id, data.vulnerability_id) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An incident for this product and vulnerability already exists",
        )

    aware_at = data.aware_at or clocks.utc_now()
    incident = new_incident(data.product_id, data.vulnerability_id, aware_at)
    repositories.create_incident(db, incident)
    db.commit()
    db.refresh(incident)
    return to_incident_read(incident)


def list_incidents(
    db: Session,
    product_id: int | None,
    status_filter: str | None,
    open_only: bool,
) -> list[IncidentRead]:
    incidents = repositories.list_incidents(db, product_id, status_filter, open_only)
    return [to_incident_read(incident) for incident in incidents]


def get_incident(db: Session, incident_id: int) -> IncidentRead:
    return to_incident_read(get_incident_or_404(db, incident_id))


def update_incident(db: Session, incident_id: int, data: IncidentUpdate) -> IncidentRead:
    incident = get_incident_or_404(db, incident_id)

    if data.status is not None:
        incident.status = data.status
    if data.fix_available_at is not None:
        incident.fix_available_at = data.fix_available_at
        incident.final_report_due = clocks.final_report_deadline(data.fix_available_at)

    db.commit()
    db.refresh(incident)
    return to_incident_read(incident)


def delete_incident(db: Session, incident_id: int) -> None:
    incident = get_incident_or_404(db, incident_id)
    repositories.delete_incident(db, incident)
