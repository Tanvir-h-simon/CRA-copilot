from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_async_db
from app.modules.auth.dependencies import get_current_user, require_engineer
from app.modules.auth.models import User
from app.modules.products.dependencies import get_product_or_404
from app.modules.products.models import Product
from app.modules.scanner import services
from app.modules.scanner.dependencies import get_finding_or_404
from app.modules.scanner.models import Finding
from app.modules.scanner.schemas import (
    FindingRead,
    FindingStatus,
    FindingStatusUpdate,
    ScanResult,
)

router = APIRouter(tags=["scanner"])


@router.post("/products/{product_id}/scan", response_model=ScanResult)
async def scan_product(
    product: Product = Depends(get_product_or_404),
    db: AsyncSession = Depends(get_async_db),
    user: User = Depends(require_engineer),
):
    return await services.scan_product(db, product)


@router.get("/products/{product_id}/findings", response_model=list[FindingRead])
async def list_findings(
    status: FindingStatus | None = None,
    only_kev: bool = False,
    product: Product = Depends(get_product_or_404),
    db: AsyncSession = Depends(get_async_db),
    user: User = Depends(get_current_user),
):
    return await services.list_findings(db, product, status, only_kev)


@router.patch("/findings/{finding_id}", response_model=FindingRead)
async def update_finding(
    data: FindingStatusUpdate,
    finding: Finding = Depends(get_finding_or_404),
    db: AsyncSession = Depends(get_async_db),
    user: User = Depends(require_engineer),
):
    return await services.update_finding_status(db, finding, data.status)
