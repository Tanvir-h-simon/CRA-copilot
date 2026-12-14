from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_async_db
from app.modules.incidents import services
from app.modules.incidents.models import Incident


async def get_incident_or_404(
    incident_id: int,
    db: AsyncSession = Depends(get_async_db),
) -> Incident:
    return await services.get_incident_or_404(db, incident_id)
