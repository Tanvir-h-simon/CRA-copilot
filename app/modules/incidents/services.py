from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError
from app.modules.incidents import clocks, repositories
from app.modules.incidents.models import Incident
from app.modules.incidents.schemas import IncidentCreate, IncidentRead, IncidentUpdate
from app.modules.products import services as products_services
from app.modules.products.models import Product
from app.modules.scanner import repositories as scanner_repositories


def new_incident(product_id: int, vulnerability_id: int, aware_at: datetime) -> Incident:
    return Incident(
        product_id=product_id,
        vulnerability_id=vulnerability_id,
        status="open",
        aware_at=aware_at,
        early_warning_due=clocks.early_warning_deadline(aware_at),
        notification_due=clocks.notification_deadline(aware_at),
    )


async def open_incidents_from_scan(db: AsyncSession, product: Product) -> int:
    """After a scan: open an incident for every open KEV finding of an EU product.

    Does not commit: the scan commits everything together.
    """
    if not product.on_eu_market:
        return 0  # the CRA only applies to products sold in the EU

    kev_findings = await scanner_repositories.list_findings(db, product.id, status="open", only_kev=True)
    opened = 0
    for finding in kev_findings:
        existing = await repositories.find_incident(db, product.id, finding.vulnerability_id)
        if existing is None:
            incident = new_incident(product.id, finding.vulnerability_id, clocks.utc_now())
            await repositories.add_incident(db, incident)
            opened += 1
    return opened


def to_incident_read(incident: Incident) -> IncidentRead:
    """Add the live clock fields (next report, hours left) to an incident. Pure Python, no AI."""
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


async def get_incident_or_404(db: AsyncSession, incident_id: int) -> Incident:
    incident = await repositories.get_incident(db, incident_id)
    if incident is None:
        raise NotFoundError("Incident not found")
    return incident


async def create_incident(db: AsyncSession, data: IncidentCreate) -> IncidentRead:
    await products_services.get_product_or_404(db, data.product_id)
    if await scanner_repositories.get_vulnerability(db, data.vulnerability_id) is None:
        raise NotFoundError("Vulnerability not found")
    if await repositories.find_incident(db, data.product_id, data.vulnerability_id) is not None:
        raise ConflictError("An incident for this product and vulnerability already exists")

    aware_at = data.aware_at or clocks.utc_now()
    incident = new_incident(data.product_id, data.vulnerability_id, aware_at)
    incident = await repositories.save_incident(db, incident)
    return to_incident_read(incident)


async def list_incidents(
    db: AsyncSession,
    product_id: int | None,
    status_filter: str | None,
    open_only: bool,
) -> list[IncidentRead]:
    incidents = await repositories.list_incidents(db, product_id, status_filter, open_only)
    return [to_incident_read(incident) for incident in incidents]


async def update_incident(db: AsyncSession, incident: Incident, data: IncidentUpdate) -> IncidentRead:
    if data.status is not None:
        incident.status = data.status
    if data.fix_available_at is not None:
        incident.fix_available_at = data.fix_available_at
        incident.final_report_due = clocks.final_report_deadline(data.fix_available_at)

    incident = await repositories.save_incident(db, incident)
    return to_incident_read(incident)


async def delete_incident(db: AsyncSession, incident: Incident) -> None:
    await repositories.delete_incident(db, incident)
