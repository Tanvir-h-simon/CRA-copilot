from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_async_db
from app.modules.products import services
from app.modules.products.models import Product


async def get_product_or_404(
    product_id: int,
    db: AsyncSession = Depends(get_async_db),
) -> Product:
    """Path dependency: turns {product_id} into a Product, or answers 404."""
    return await services.get_product_or_404(db, product_id)
