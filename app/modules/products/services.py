from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.modules.products import repositories
from app.modules.products.models import Component, Product
from app.modules.products.schemas import ProductCreate, ProductUpdate


def create_product(db: Session, data: ProductCreate, owner_id: int) -> Product:
    if repositories.get_product_by_slug(db, data.slug) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A product with this slug already exists",
        )
    return repositories.create_product(db, data, owner_id)


def get_product_or_404(db: Session, product_id: int) -> Product:
    product = repositories.get_product(db, product_id)
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        )
    return product


def list_products(
    db: Session,
    search: str | None,
    on_eu_market: bool | None,
    skip: int,
    limit: int,
) -> list[Product]:
    return repositories.list_products(db, search, on_eu_market, skip, limit)


def update_product(db: Session, product_id: int, data: ProductUpdate) -> Product:
    product = get_product_or_404(db, product_id)
    return repositories.update_product(db, product, data)


def delete_product(db: Session, product_id: int) -> None:
    product = get_product_or_404(db, product_id)
    repositories.delete_product(db, product)


def list_components(db: Session, product_id: int) -> list[Component]:
    get_product_or_404(db, product_id)
    return repositories.list_components(db, product_id)
