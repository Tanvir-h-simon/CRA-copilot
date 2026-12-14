from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.incidents.models import Incident


async def get_incident(db: AsyncSession, incident_id: int) -> Incident | None:
    return await db.get(Incident, incident_id)


async def find_incident(db: AsyncSession, product_id: int, vulnerability_id: int) -> Incident | None:
    query = select(Incident).where(
        Incident.product_id == product_id,
        Incident.vulnerability_id == vulnerability_id,
    )
    return await db.scalar(query)


async def add_incident(db: AsyncSession, incident: Incident) -> Incident:
    """Add without commit (the scan commits everything together)."""
    db.add(incident)
    await db.flush()
    return incident


async def save_incident(db: AsyncSession, incident: Incident) -> Incident:
    """Commit and reload, so product and vulnerability are loaded too."""
    db.add(incident)
    await db.commit()
    await db.refresh(incident)
    return incident


async def list_incidents(
    db: AsyncSession,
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
    result = await db.scalars(query)
    return list(result)


async def delete_incident(db: AsyncSession, incident: Incident) -> None:
    await db.delete(incident)
    await db.commit()
