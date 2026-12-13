from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.modules.products.models import Component, Product
from app.modules.products.schemas import ProductCreate, ProductUpdate


def create_product(db: Session, data: ProductCreate, owner_id: int) -> Product:
    product = Product(**data.model_dump(), owner_id=owner_id)
    db.add(product)
    db.commit()
    db.refresh(product)
    return product


def get_product(db: Session, product_id: int) -> Product | None:
    return db.get(Product, product_id)


def get_product_by_slug(db: Session, slug: str) -> Product | None:
    return db.scalar(select(Product).where(Product.slug == slug))


def list_products(
    db: Session,
    search: str | None,
    on_eu_market: bool | None,
    skip: int,
    limit: int,
) -> list[Product]:
    query = select(Product)
    if search:
        query = query.where(Product.name.ilike(f"%{search}%"))
    if on_eu_market is not None:
        query = query.where(Product.on_eu_market == on_eu_market)
    query = query.order_by(Product.id).offset(skip).limit(limit)
    return list(db.scalars(query))


def update_product(db: Session, product: Product, data: ProductUpdate) -> Product:
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(product, field, value)
    db.commit()
    db.refresh(product)
    return product


def delete_product(db: Session, product: Product) -> None:
    db.delete(product)
    db.commit()


def list_components(db: Session, product_id: int) -> list[Component]:
    query = (
        select(Component)
        .where(Component.product_id == product_id)
        .order_by(Component.package_name)
    )
    return list(db.scalars(query))


def replace_components(db: Session, product_id: int, packages: list[tuple[str, str]]) -> None:
    db.execute(delete(Component).where(Component.product_id == product_id))
    for name, version in packages:
        component = Component(
            product_id=product_id,
            package_name=name,
            version=version,
            ecosystem="PyPI",
            is_direct=True,
        )
        db.add(component)
    db.commit()
