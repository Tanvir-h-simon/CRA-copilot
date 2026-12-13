from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.modules.auth.dependencies import get_current_user, require_roles
from app.modules.auth.models import User
from app.modules.scanner import services
from app.modules.scanner.schemas import (
    FindingRead,
    FindingStatus,
    FindingStatusUpdate,
    ScanResult,
)

router = APIRouter(tags=["scanner"])


@router.post("/products/{product_id}/scan", response_model=ScanResult)
def scan_product(
    product_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "security_engineer")),
):
    return services.scan_product(db, product_id)


@router.get("/products/{product_id}/findings", response_model=list[FindingRead])
def list_findings(
    product_id: int,
    status: FindingStatus | None = None,
    only_kev: bool = False,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return services.list_findings(db, product_id, status, only_kev)


@router.patch("/findings/{finding_id}", response_model=FindingRead)
def update_finding(
    finding_id: int,
    data: FindingStatusUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "security_engineer")),
):
    return services.update_finding_status(db, finding_id, data.status)
