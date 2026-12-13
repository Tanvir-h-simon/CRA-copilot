from fastapi import APIRouter, Depends, File, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.modules.auth.dependencies import get_current_user, require_roles
from app.modules.auth.models import User
from app.modules.products import services
from app.modules.products.schemas import (
    ComponentRead,
    ProductCreate,
    ProductRead,
    ProductUpdate,
    SbomUploadResult,
)

router = APIRouter(prefix="/products", tags=["products"])


@router.post("", response_model=ProductRead, status_code=status.HTTP_201_CREATED)
def create_product(
    data: ProductCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("admin")),
):
    return services.create_product(db, data, owner_id=admin.id)


@router.get("", response_model=list[ProductRead])
def list_products(
    search: str | None = None,
    on_eu_market: bool | None = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return services.list_products(db, search, on_eu_market, skip, limit)


@router.get("/{product_id}", response_model=ProductRead)
def get_product(
    product_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return services.get_product_or_404(db, product_id)


@router.patch("/{product_id}", response_model=ProductRead)
def update_product(
    product_id: int,
    data: ProductUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("admin")),
):
    return services.update_product(db, product_id, data)


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(
    product_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("admin")),
):
    services.delete_product(db, product_id)


@router.get("/{product_id}/components", response_model=list[ComponentRead])
def list_components(
    product_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return services.list_components(db, product_id)


@router.post("/{product_id}/sbom", response_model=SbomUploadResult)
def upload_sbom(
    product_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "security_engineer")),
):
    content = file.file.read()
    return services.upload_sbom(db, product_id, content)
