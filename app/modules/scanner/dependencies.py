from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_async_db
from app.modules.scanner import services
from app.modules.scanner.models import Finding


async def get_finding_or_404(
    finding_id: int,
    db: AsyncSession = Depends(get_async_db),
) -> Finding:
    """Path dependency: turns {finding_id} into a Finding, or answers 404."""
    return await services.get_finding_or_404(db, finding_id)
