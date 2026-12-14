import asyncio

import httpx
from cvss import CVSS3, CVSS4

OSV_API_URL = "https://api.osv.dev/v1"
TIMEOUT_SECONDS = 30.0
MAX_PARALLEL = 10


async def query_batch(packages: list[tuple[str, str]], ecosystem: str = "PyPI") -> list[list[str]]:
    """For each (name, version) pair, return the list of OSV IDs that affect it."""
    queries = []
    for name, version in packages:
        queries.append(
            {"package": {"name": name, "ecosystem": ecosystem}, "version": version}
        )

    async with httpx.AsyncClient(timeout=TIMEOUT_SECONDS) as client:
        response = await client.post(f"{OSV_API_URL}/querybatch", json={"queries": queries})
    response.raise_for_status()

    results = response.json()["results"]
    vuln_ids = []
    for result in results:
        ids = [vuln["id"] for vuln in result.get("vulns", [])]
        vuln_ids.append(ids)
    return vuln_ids


async def get_vulnerabilities(osv_ids: list[str]) -> dict[str, dict]:
    """Download many vulnerability records at the same time (async + gather).

    A semaphore allows at most MAX_PARALLEL downloads at once, to be polite to OSV.dev.
    """
    semaphore = asyncio.Semaphore(MAX_PARALLEL)

    async with httpx.AsyncClient(base_url=OSV_API_URL, timeout=TIMEOUT_SECONDS) as client:

        async def fetch(osv_id: str) -> tuple[str, dict]:
            async with semaphore:
                response = await client.get(f"/vulns/{osv_id}")
                response.raise_for_status()
                return osv_id, response.json()

        results = await asyncio.gather(*(fetch(osv_id) for osv_id in osv_ids))

    return dict(results)


def find_cve_id(data: dict) -> str | None:
    all_ids = [data["id"]] + data.get("aliases", [])
    for vuln_id in all_ids:
        if vuln_id.startswith("CVE-"):
            return vuln_id
    return None


def find_cvss_score(data: dict) -> float | None:
    for item in data.get("severity", []):
        try:
            if item["type"] == "CVSS_V3":
                return float(CVSS3(item["score"]).base_score)
            if item["type"] == "CVSS_V4":
                return float(CVSS4(item["score"]).base_score)
        except Exception:
            continue
    return None


def score_to_severity(score: float | None) -> str:
    if score is None:
        return "UNKNOWN"
    if score >= 9.0:
        return "CRITICAL"
    if score >= 7.0:
        return "HIGH"
    if score >= 4.0:
        return "MEDIUM"
    if score > 0:
        return "LOW"
    return "UNKNOWN"


def find_fixed_version(data: dict, package_name: str) -> str | None:
    for affected in data.get("affected", []):
        name = affected.get("package", {}).get("name", "").lower()
        if name != package_name.lower():
            continue
        for version_range in affected.get("ranges", []):
            for event in version_range.get("events", []):
                if "fixed" in event:
                    return event["fixed"]
    return None


def to_vulnerability_info(data: dict, package_name: str) -> dict:
    """Turn a raw OSV record into the fields of our Vulnerability table."""
    extra = data.get("database_specific") or {}
    cvss_score = find_cvss_score(data)

    severity = str(extra.get("severity", "")).upper()
    if severity == "MODERATE":
        severity = "MEDIUM"
    if severity not in ("CRITICAL", "HIGH", "MEDIUM", "LOW"):
        severity = score_to_severity(cvss_score)

    cwe_ids = extra.get("cwe_ids") or []

    summary = data.get("summary") or data.get("details", "")[:300]

    return {
        "osv_id": data["id"],
        "cve_id": find_cve_id(data),
        "summary": summary,
        "severity": severity,
        "cvss_score": cvss_score,
        "cwe": cwe_ids[0] if cwe_ids else None,
        "fixed_version": find_fixed_version(data, package_name),
    }
