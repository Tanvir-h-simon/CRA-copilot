"""Agent tools. Docstrings are written for the model: they decide when a tool gets called.

Tools return JSON text, errors included, so the model can react to them.
"""

import json
from collections import Counter

from langchain_core.tools import tool

from app.core.exceptions import AppError
from app.db.session import AsyncSessionLocal
from app.modules.incidents import services as incidents_services
from app.modules.knowledge import services as knowledge_services
from app.modules.products import repositories as products_repositories
from app.modules.scanner import repositories as scanner_repositories
from app.modules.scanner import services as scanner_services


def to_json(data) -> str:
    return json.dumps(data, default=str)


@tool
async def list_products() -> str:
    """List all products of the company with their slug, version and whether they are sold on the EU market.
    Use this when the user asks which products exist, or when you need a product slug for another tool."""
    async with AsyncSessionLocal() as db:
        products = await products_repositories.list_products(db, None, None, skip=0, limit=100)
        return to_json(
            [
                {
                    "name": p.name,
                    "slug": p.slug,
                    "version": p.version,
                    "on_eu_market": p.on_eu_market,
                }
                for p in products
            ]
        )


@tool
async def find_affected_products(cve_id: str) -> str:
    """Find which of our products are affected by a vulnerability, given its CVE ID (for example "CVE-2023-4863").
    Returns the product, the vulnerable package and version, the fixed version, severity,
    whether it is actively exploited (CISA KEV) and the finding status."""
    cve_id = cve_id.strip().upper()
    async with AsyncSessionLocal() as db:
        findings = await scanner_repositories.list_findings_by_cve(db, cve_id)
        if not findings:
            return to_json(
                {
                    "cve_id": cve_id,
                    "affected": [],
                    "note": "No product is affected (based on the last scans).",
                }
            )
        return to_json(
            {
                "cve_id": cve_id,
                "summary": findings[0].vulnerability.summary,
                "affected": [
                    {
                        "product": f.component.product.name,
                        "product_slug": f.component.product.slug,
                        "on_eu_market": f.component.product.on_eu_market,
                        "package": f.component.package_name,
                        "installed_version": f.component.version,
                        "fixed_version": f.vulnerability.fixed_version,
                        "severity": f.vulnerability.severity,
                        "cvss_score": f.vulnerability.cvss_score,
                        "actively_exploited_kev": f.vulnerability.in_kev,
                        "finding_status": f.status,
                    }
                    for f in findings
                ],
            }
        )


@tool
async def list_open_incidents() -> str:
    """List all open EU Cyber Resilience Act incidents with the next report that is due
    (early_warning, notification or final_report), its deadline and the hours left.
    Negative hours_left means the deadline is already missed. Use this for questions about deadlines or what is urgent."""
    async with AsyncSessionLocal() as db:
        incidents = await incidents_services.list_incidents(db, None, None, open_only=True)
        return to_json(
            [
                {
                    "incident_id": i.id,
                    "product": i.product_name,
                    "cve_id": i.cve_id,
                    "severity": i.severity,
                    "status": i.status,
                    "next_report": i.next_deadline,
                    "next_deadline_utc": i.next_deadline_at,
                    "hours_left": i.hours_left,
                    "overdue": i.overdue,
                }
                for i in incidents
            ]
        )


@tool
async def get_product_security_summary(product_slug: str) -> str:
    """Get a security overview of one product (use the product slug, e.g. "shop-backend"):
    number of components, open findings per severity, actively exploited (KEV) vulnerabilities and open incidents."""
    async with AsyncSessionLocal() as db:
        product = await products_repositories.get_product_by_slug(db, product_slug)
        if product is None:
            return to_json(
                {
                    "error": f"No product with slug '{product_slug}'. Use list_products to see the slugs."
                }
            )

        components = await products_repositories.list_components(db, product.id)
        findings = await scanner_repositories.list_findings(
            db, product.id, status="open", only_kev=False
        )
        severity_counts = Counter(f.vulnerability.severity for f in findings)
        kev = sorted({f.vulnerability.cve_id for f in findings if f.vulnerability.in_kev})
        incidents = await incidents_services.list_incidents(db, product.id, None, open_only=True)

        return to_json(
            {
                "product": product.name,
                "version": product.version,
                "on_eu_market": product.on_eu_market,
                "components": len(components),
                "open_findings": len(findings),
                "open_findings_by_severity": dict(severity_counts),
                "actively_exploited_cves": kev,
                "open_incidents": [
                    {"cve_id": i.cve_id, "next_report": i.next_deadline, "hours_left": i.hours_left}
                    for i in incidents
                ],
            }
        )


@tool
async def scan_product(product_slug: str) -> str:
    """Run a new vulnerability scan for one product (use the product slug, e.g. "shop-backend").
    It checks all components against OSV.dev and CISA KEV and opens CRA incidents if needed.
    Only use this when the user explicitly asks for a new scan. It can take up to a minute."""
    async with AsyncSessionLocal() as db:
        product = await products_repositories.get_product_by_slug(db, product_slug)
        if product is None:
            return to_json(
                {
                    "error": f"No product with slug '{product_slug}'. Use list_products to see the slugs."
                }
            )
        try:
            result = await scanner_services.scan_product(db, product)
        except AppError as error:
            return to_json({"error": error.detail})
        return to_json(result.model_dump())


@tool
async def search_cra_documents(question: str) -> str:
    """Search the official text of the EU Cyber Resilience Act (CRA, Regulation (EU) 2024/2847) for what the law says.
    Use this for legal questions: obligations of manufacturers, reporting rules and what a report must contain,
    definitions, essential cybersecurity requirements (Annex I), support periods, penalties.
    Pass a clear, specific search question in English, e.g. "What must the early warning notification contain?".
    Returns the most relevant passages with their Article or Annex. Cite them in your answer."""
    try:
        hits = await knowledge_services.search(question, k=5)
    except AppError as error:
        return to_json({"error": f"Document search failed: {error.detail}"})
    if not hits:
        return to_json(
            {"results": [], "note": "No documents are indexed yet. Run scripts.ingest_docs."}
        )
    return to_json({"results": [hit.model_dump() for hit in hits]})


READ_TOOLS = [
    list_products,
    find_affected_products,
    list_open_incidents,
    get_product_security_summary,
    search_cra_documents,
]
WRITE_TOOLS = [scan_product]


def tools_for_role(role: str) -> list:
    """Only engineers and admins may let the agent start scans."""
    if role in ("admin", "security_engineer"):
        return READ_TOOLS + WRITE_TOOLS
    return READ_TOOLS
