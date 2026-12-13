from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.modules.products.schemas import ComponentRead

FindingStatus = Literal["open", "fixed", "not_affected"]


class VulnerabilityRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    osv_id: str
    cve_id: str | None
    summary: str
    severity: str
    cvss_score: float | None
    cwe: str | None
    fixed_version: str | None
    in_kev: bool


class FindingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: str
    found_at: datetime
    component: ComponentRead
    vulnerability: VulnerabilityRead


class FindingStatusUpdate(BaseModel):
    status: FindingStatus


class ScanResult(BaseModel):
    product_id: int
    components_scanned: int
    findings_total: int
    new_findings: int
    kev_cve_ids: list[str]
    incidents_opened: int
