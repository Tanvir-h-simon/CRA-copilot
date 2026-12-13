import httpx
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.integrations.kev import client as kev_client
from app.integrations.osv import client as osv_client
from app.modules.incidents import services as incidents_services
from app.modules.products import repositories as products_repositories
from app.modules.products import services as products_services
from app.modules.scanner import repositories
from app.modules.scanner.models import Finding
from app.modules.scanner.schemas import ScanResult


def scan_product(db: Session, product_id: int) -> ScanResult:
    products_services.get_product_or_404(db, product_id)
    components = products_repositories.list_components(db, product_id)
    if len(components) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This product has no components. Upload an SBOM first.",
        )

    # 1. Ask the outside world (OSV.dev and CISA KEV)
    packages = [(c.package_name, c.version) for c in components]
    try:
        osv_ids_per_component = osv_client.query_batch(packages)
        kev_ids = kev_client.get_kev_cve_ids()

        # download details only for vulnerabilities we don't know yet
        all_ids = {osv_id for ids in osv_ids_per_component for osv_id in ids}
        unknown_ids = [
            osv_id for osv_id in all_ids
            if repositories.get_vulnerability_by_osv_id(db, osv_id) is None
        ]
        records = osv_client.get_vulnerabilities(unknown_ids)
    except httpx.HTTPError:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Could not reach OSV.dev or CISA KEV. Try again later.",
        )

    # 2. Save vulnerabilities and findings
    findings_total = 0
    new_findings = 0
    kev_cve_ids = set()

    for component, osv_ids in zip(components, osv_ids_per_component):
        seen_cves = set()  # OSV often lists the same CVE twice (GHSA + PYSEC)

        for osv_id in osv_ids:
            vulnerability = repositories.get_vulnerability_by_osv_id(db, osv_id)
            if vulnerability is None:
                info = osv_client.to_vulnerability_info(records[osv_id], component.package_name)
                vulnerability = repositories.create_vulnerability(db, info, in_kev=False)

            if vulnerability.cve_id is not None:
                if vulnerability.cve_id in seen_cves:
                    continue
                seen_cves.add(vulnerability.cve_id)

            # KEV can change every day, so we update the flag on every scan
            vulnerability.in_kev = vulnerability.cve_id in kev_ids
            if vulnerability.in_kev:
                kev_cve_ids.add(vulnerability.cve_id)

            finding = repositories.get_finding(db, component.id, vulnerability.id)
            if finding is None:
                repositories.create_finding(db, component.id, vulnerability.id)
                new_findings += 1
            findings_total += 1

    # 3. CRA: open incidents for actively exploited vulnerabilities
    db.flush()
    incidents_opened = incidents_services.open_incidents_from_scan(db, product_id)

    db.commit()

    return ScanResult(
        product_id=product_id,
        components_scanned=len(components),
        findings_total=findings_total,
        new_findings=new_findings,
        kev_cve_ids=sorted(kev_cve_ids),
        incidents_opened=incidents_opened,
    )


def list_findings(
    db: Session,
    product_id: int,
    status_filter: str | None,
    only_kev: bool,
) -> list[Finding]:
    products_services.get_product_or_404(db, product_id)
    return repositories.list_findings(db, product_id, status_filter, only_kev)


def update_finding_status(db: Session, finding_id: int, new_status: str) -> Finding:
    finding = repositories.get_finding_by_id(db, finding_id)
    if finding is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Finding not found",
        )
    finding.status = new_status
    db.commit()
    db.refresh(finding)
    return finding
