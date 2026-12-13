from datetime import datetime
from typing import Literal

from pydantic import BaseModel

IncidentStatus = Literal[
    "open",
    "early_warning_sent",
    "notification_sent",
    "final_report_sent",
    "closed",
]


class IncidentCreate(BaseModel):
    product_id: int
    vulnerability_id: int
    aware_at: datetime | None = None  # default: now


class IncidentUpdate(BaseModel):
    status: IncidentStatus | None = None
    fix_available_at: datetime | None = None


class IncidentRead(BaseModel):
    id: int
    product_id: int
    product_name: str
    vulnerability_id: int
    cve_id: str | None
    severity: str
    status: str
    aware_at: datetime
    early_warning_due: datetime
    notification_due: datetime
    fix_available_at: datetime | None
    final_report_due: datetime | None
    next_deadline: str | None
    next_deadline_at: datetime | None
    hours_left: float | None
    overdue: bool
