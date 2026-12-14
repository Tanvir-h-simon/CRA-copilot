from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestError, ConflictError, NotFoundError, PayloadTooLargeError
from app.modules.products import repositories
from app.modules.products.models import Component, Product
from app.modules.products.sbom import parse_requirements
from app.modules.products.schemas import ProductCreate, ProductUpdate, SbomUploadResult

MAX_SBOM_BYTES = 1_000_000  # 1 MB


async def create_product(db: AsyncSession, data: ProductCreate, owner_id: int) -> Product:
    if await repositories.get_product_by_slug(db, data.slug) is not None:
        raise ConflictError("A product with this slug already exists")
    return await repositories.create_product(db, data, owner_id)


async def get_product_or_404(db: AsyncSession, product_id: int) -> Product:
    product = await repositories.get_product(db, product_id)
    if product is None:
        raise NotFoundError("Product not found")
    return product


async def get_product_by_slug_or_404(db: AsyncSession, slug: str) -> Product:
    product = await repositories.get_product_by_slug(db, slug)
    if product is None:
        raise NotFoundError(f"No product with slug '{slug}'")
    return product


async def list_products(
    db: AsyncSession,
    search: str | None,
    on_eu_market: bool | None,
    skip: int,
    limit: int,
) -> list[Product]:
    return await repositories.list_products(db, search, on_eu_market, skip, limit)


async def update_product(db: AsyncSession, product: Product, data: ProductUpdate) -> Product:
    return await repositories.update_product(db, product, data)


async def delete_product(db: AsyncSession, product: Product) -> None:
    await repositories.delete_product(db, product)


async def list_components(db: AsyncSession, product: Product) -> list[Component]:
    return await repositories.list_components(db, product.id)


async def replace_sbom(db: AsyncSession, product: Product, text: str) -> SbomUploadResult:
    """Parse a requirements.txt text and replace the product's components."""
    packages, skipped = parse_requirements(text)
    if len(packages) == 0:
        raise BadRequestError("No pinned packages found. Use lines like: django==3.2.0")

    await repositories.replace_components(db, product.id, packages)
    return SbomUploadResult(
        product_id=product.id,
        components_saved=len(packages),
        skipped_lines=skipped,
    )


async def upload_sbom(db: AsyncSession, product: Product, content: bytes) -> SbomUploadResult:
    if len(content) > MAX_SBOM_BYTES:
        raise PayloadTooLargeError("File is too large (max 1 MB)")

    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError:
        raise BadRequestError("File must be a UTF-8 text file")

    return await replace_sbom(db, product, text)
