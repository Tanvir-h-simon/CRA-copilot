import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadGatewayError, BadRequestError, NotFoundError
from app.integrations.kev import client as kev_client
from app.integrations.osv import client as osv_client
from app.modules.incidents import services as incidents_services
from app.modules.products import repositories as products_repositories
from app.modules.products.models import Product
from app.modules.scanner import repositories
from app.modules.scanner.models import Finding
from app.modules.scanner.schemas import ScanResult


async def scan_product(db: AsyncSession, product: Product) -> ScanResult:
    components = await products_repositories.list_components(db, product.id)
    if len(components) == 0:
        raise BadRequestError("This product has no components. Upload an SBOM first.")

    # 1. Ask the outside world (OSV.dev and CISA KEV)
    packages = [(c.package_name, c.version) for c in components]
    try:
        osv_ids_per_component = await osv_client.query_batch(packages)
        kev_ids = await kev_client.get_kev_cve_ids()

        # download details only for vulnerabilities we don't know yet
        all_ids = {osv_id for ids in osv_ids_per_component for osv_id in ids}
        known_ids = await repositories.list_known_osv_ids(db, all_ids)
        records = await osv_client.get_vulnerabilities(sorted(all_ids - known_ids))
    except httpx.HTTPError:
        raise BadGatewayError("Could not reach OSV.dev or CISA KEV. Try again later.")

    # 2. Save vulnerabilities and findings
    findings_total = 0
    new_findings = 0
    kev_cve_ids = set()

    for component, osv_ids in zip(components, osv_ids_per_component):
        seen_cves = set()  # OSV often lists the same CVE twice (GHSA + PYSEC)

        for osv_id in osv_ids:
            vulnerability = await repositories.get_vulnerability_by_osv_id(db, osv_id)
            if vulnerability is None:
                info = osv_client.to_vulnerability_info(records[osv_id], component.package_name)
                vulnerability = await repositories.create_vulnerability(db, info, in_kev=False)

            if vulnerability.cve_id is not None:
                if vulnerability.cve_id in seen_cves:
                    continue
                seen_cves.add(vulnerability.cve_id)

            # KEV can change every day, so we update the flag on every scan
            vulnerability.in_kev = vulnerability.cve_id in kev_ids
            if vulnerability.in_kev:
                kev_cve_ids.add(vulnerability.cve_id)

            finding = await repositories.get_finding(db, component.id, vulnerability.id)
            if finding is None:
                await repositories.create_finding(db, component.id, vulnerability.id)
                new_findings += 1
            findings_total += 1

    # 3. CRA: open incidents for actively exploited vulnerabilities
    await db.flush()
    incidents_opened = await incidents_services.open_incidents_from_scan(db, product)

    # everything above is saved together (one transaction)
    await db.commit()

    return ScanResult(
        product_id=product.id,
        components_scanned=len(components),
        findings_total=findings_total,
        new_findings=new_findings,
        kev_cve_ids=sorted(kev_cve_ids),
        incidents_opened=incidents_opened,
    )


async def list_findings(
    db: AsyncSession,
    product: Product,
    status_filter: str | None,
    only_kev: bool,
) -> list[Finding]:
    return await repositories.list_findings(db, product.id, status_filter, only_kev)


async def get_finding_or_404(db: AsyncSession, finding_id: int) -> Finding:
    finding = await repositories.get_finding_by_id(db, finding_id)
    if finding is None:
        raise NotFoundError("Finding not found")
    return finding


async def update_finding_status(db: AsyncSession, finding: Finding, new_status: str) -> Finding:
    return await repositories.update_finding_status(db, finding, new_status)
