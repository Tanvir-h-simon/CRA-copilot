from datetime import datetime, timedelta, timezone

import httpx

KEV_URL = "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"
CACHE_HOURS = 12

_cached_ids: set[str] = set()
_cached_at: datetime | None = None


def download_kev_cve_ids() -> set[str]:
    response = httpx.get(KEV_URL, timeout=60.0, follow_redirects=True)
    response.raise_for_status()
    data = response.json()
    return {item["cveID"] for item in data["vulnerabilities"]}


def get_kev_cve_ids() -> set[str]:
    """Return the KEV CVE IDs, downloading them at most every CACHE_HOURS hours."""
    global _cached_ids, _cached_at

    now = datetime.now(timezone.utc)
    if _cached_at is None or now - _cached_at > timedelta(hours=CACHE_HOURS):
        _cached_ids = download_kev_cve_ids()
        _cached_at = now

    return _cached_ids
