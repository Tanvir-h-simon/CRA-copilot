from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.products.models import Component, Product
from app.modules.products.schemas import ProductCreate, ProductUpdate


async def create_product(db: AsyncSession, data: ProductCreate, owner_id: int) -> Product:
    product = Product(**data.model_dump(), owner_id=owner_id)
    db.add(product)
    await db.commit()
    await db.refresh(product)
    return product


async def get_product(db: AsyncSession, product_id: int) -> Product | None:
    return await db.get(Product, product_id)


async def get_product_by_slug(db: AsyncSession, slug: str) -> Product | None:
    return await db.scalar(select(Product).where(Product.slug == slug))


async def list_products(
    db: AsyncSession,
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
    result = await db.scalars(query)
    return list(result)


async def update_product(db: AsyncSession, product: Product, data: ProductUpdate) -> Product:
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(product, field, value)
    await db.commit()
    await db.refresh(product)
    return product


async def delete_product(db: AsyncSession, product: Product) -> None:
    await db.delete(product)
    await db.commit()


async def list_components(db: AsyncSession, product_id: int) -> list[Component]:
    query = (
        select(Component)
        .where(Component.product_id == product_id)
        .order_by(Component.package_name)
    )
    result = await db.scalars(query)
    return list(result)


async def replace_components(
    db: AsyncSession, product_id: int, packages: list[tuple[str, str]]
) -> None:
    await db.execute(delete(Component).where(Component.product_id == product_id))
    for name, version in packages:
        db.add(
            Component(
                product_id=product_id,
                package_name=name,
                version=version,
                ecosystem="PyPI",
                is_direct=True,
            )
        )
    await db.commit()
