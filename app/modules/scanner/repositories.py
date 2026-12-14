from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.products.models import Component, Product
from app.modules.scanner.models import Finding, Vulnerability


async def get_vulnerability(db: AsyncSession, vulnerability_id: int) -> Vulnerability | None:
    return await db.get(Vulnerability, vulnerability_id)


async def get_vulnerability_by_osv_id(db: AsyncSession, osv_id: str) -> Vulnerability | None:
    return await db.scalar(select(Vulnerability).where(Vulnerability.osv_id == osv_id))


async def list_known_osv_ids(db: AsyncSession, osv_ids: set[str]) -> set[str]:
    """Which of these OSV IDs are already in our database? (one query instead of one per ID)"""
    if not osv_ids:
        return set()
    result = await db.scalars(select(Vulnerability.osv_id).where(Vulnerability.osv_id.in_(osv_ids)))
    return set(result)


async def create_vulnerability(db: AsyncSession, info: dict, in_kev: bool) -> Vulnerability:
    vulnerability = Vulnerability(**info, in_kev=in_kev)
    db.add(vulnerability)
    await db.flush()
    return vulnerability


async def get_finding(db: AsyncSession, component_id: int, vulnerability_id: int) -> Finding | None:
    query = select(Finding).where(
        Finding.component_id == component_id,
        Finding.vulnerability_id == vulnerability_id,
    )
    return await db.scalar(query)


async def create_finding(db: AsyncSession, component_id: int, vulnerability_id: int) -> Finding:
    finding = Finding(component_id=component_id, vulnerability_id=vulnerability_id)
    db.add(finding)
    await db.flush()
    return finding


async def get_finding_by_id(db: AsyncSession, finding_id: int) -> Finding | None:
    return await db.get(Finding, finding_id)


async def list_findings(
    db: AsyncSession,
    product_id: int,
    status: str | None,
    only_kev: bool,
) -> list[Finding]:
    query = (
        select(Finding)
        .join(Finding.component)
        .join(Finding.vulnerability)
        .where(Component.product_id == product_id)
    )
    if status is not None:
        query = query.where(Finding.status == status)
    if only_kev:
        query = query.where(Vulnerability.in_kev.is_(True))
    query = query.order_by(
        Vulnerability.in_kev.desc(),
        Vulnerability.cvss_score.desc().nulls_last(),
    )
    result = await db.scalars(query)
    return list(result)


async def list_findings_by_cve(db: AsyncSession, cve_id: str) -> list[Finding]:
    """All findings, in all products, for one CVE (e.g. "CVE-2023-4863")."""
    query = (
        select(Finding)
        .join(Finding.component)
        .join(Component.product)
        .join(Finding.vulnerability)
        .where(Vulnerability.cve_id == cve_id)
        .order_by(Product.name)
    )
    result = await db.scalars(query)
    return list(result)


async def update_finding_status(db: AsyncSession, finding: Finding, status: str) -> Finding:
    finding.status = status
    await db.commit()
    await db.refresh(finding)
    return finding
