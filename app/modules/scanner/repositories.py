from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.products.models import Component, Product
from app.modules.scanner.models import Finding, Vulnerability


def get_vulnerability_by_osv_id(db: Session, osv_id: str) -> Vulnerability | None:
    return db.scalar(select(Vulnerability).where(Vulnerability.osv_id == osv_id))


def create_vulnerability(db: Session, info: dict, in_kev: bool) -> Vulnerability:
    vulnerability = Vulnerability(**info, in_kev=in_kev)
    db.add(vulnerability)
    db.flush()
    return vulnerability


def get_finding(db: Session, component_id: int, vulnerability_id: int) -> Finding | None:
    query = select(Finding).where(
        Finding.component_id == component_id,
        Finding.vulnerability_id == vulnerability_id,
    )
    return db.scalar(query)


def create_finding(db: Session, component_id: int, vulnerability_id: int) -> Finding:
    finding = Finding(component_id=component_id, vulnerability_id=vulnerability_id)
    db.add(finding)
    db.flush()
    return finding


def get_finding_by_id(db: Session, finding_id: int) -> Finding | None:
    return db.get(Finding, finding_id)


def list_findings(
    db: Session,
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
    return list(db.scalars(query))


def list_findings_by_cve(db: Session, cve_id: str) -> list[Finding]:
    """All findings, in all products, for one CVE (e.g. "CVE-2023-4863")."""
    query = (
        select(Finding)
        .join(Finding.component)
        .join(Component.product)
        .join(Finding.vulnerability)
        .where(Vulnerability.cve_id == cve_id)
        .order_by(Product.name)
    )
    return list(db.scalars(query))
