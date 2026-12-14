from fastapi import APIRouter, Depends, File, Query, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_async_db
from app.modules.auth.dependencies import get_current_user, require_admin, require_engineer
from app.modules.auth.models import User
from app.modules.products import services
from app.modules.products.dependencies import get_product_or_404
from app.modules.products.models import Product
from app.modules.products.schemas import (
    ComponentRead,
    ProductCreate,
    ProductRead,
    ProductUpdate,
    SbomUploadResult,
)

router = APIRouter(prefix="/products", tags=["products"])


@router.post("", response_model=ProductRead, status_code=status.HTTP_201_CREATED)
async def create_product(
    data: ProductCreate,
    db: AsyncSession = Depends(get_async_db),
    admin: User = Depends(require_admin),
):
    return await services.create_product(db, data, owner_id=admin.id)


@router.get("", response_model=list[ProductRead])
async def list_products(
    search: str | None = None,
    on_eu_market: bool | None = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: AsyncSession = Depends(get_async_db),
    user: User = Depends(get_current_user),
):
    return await services.list_products(db, search, on_eu_market, skip, limit)


@router.get("/{product_id}", response_model=ProductRead)
async def get_product(
    product: Product = Depends(get_product_or_404),
    user: User = Depends(get_current_user),
):
    return product


@router.patch("/{product_id}", response_model=ProductRead)
async def update_product(
    data: ProductUpdate,
    product: Product = Depends(get_product_or_404),
    db: AsyncSession = Depends(get_async_db),
    admin: User = Depends(require_admin),
):
    return await services.update_product(db, product, data)


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_product(
    product: Product = Depends(get_product_or_404),
    db: AsyncSession = Depends(get_async_db),
    admin: User = Depends(require_admin),
):
    await services.delete_product(db, product)


@router.get("/{product_id}/components", response_model=list[ComponentRead])
async def list_components(
    product: Product = Depends(get_product_or_404),
    db: AsyncSession = Depends(get_async_db),
    user: User = Depends(get_current_user),
):
    return await services.list_components(db, product)


@router.post("/{product_id}/sbom", response_model=SbomUploadResult)
async def upload_sbom(
    file: UploadFile = File(...),
    product: Product = Depends(get_product_or_404),
    db: AsyncSession = Depends(get_async_db),
    user: User = Depends(require_engineer),
):
    content = await file.read()
    return await services.upload_sbom(db, product, content)
