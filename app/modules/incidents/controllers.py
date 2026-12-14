from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_async_db
from app.modules.auth.dependencies import get_current_user, require_admin, require_engineer
from app.modules.auth.models import User
from app.modules.incidents import services
from app.modules.incidents.dependencies import get_incident_or_404
from app.modules.incidents.models import Incident
from app.modules.incidents.schemas import (
    IncidentCreate,
    IncidentRead,
    IncidentStatus,
    IncidentUpdate,
)

router = APIRouter(prefix="/incidents", tags=["incidents"])


@router.get("", response_model=list[IncidentRead])
async def list_incidents(
    product_id: int | None = None,
    status: IncidentStatus | None = None,
    open_only: bool = False,
    db: AsyncSession = Depends(get_async_db),
    user: User = Depends(get_current_user),
):
    return await services.list_incidents(db, product_id, status, open_only)


@router.post("", response_model=IncidentRead, status_code=status.HTTP_201_CREATED)
async def create_incident(
    data: IncidentCreate,
    db: AsyncSession = Depends(get_async_db),
    user: User = Depends(require_engineer),
):
    return await services.create_incident(db, data)


@router.get("/{incident_id}", response_model=IncidentRead)
async def get_incident(
    incident: Incident = Depends(get_incident_or_404),
    user: User = Depends(get_current_user),
):
    return services.to_incident_read(incident)


@router.patch("/{incident_id}", response_model=IncidentRead)
async def update_incident(
    data: IncidentUpdate,
    incident: Incident = Depends(get_incident_or_404),
    db: AsyncSession = Depends(get_async_db),
    user: User = Depends(require_engineer),
):
    return await services.update_incident(db, incident, data)


@router.delete("/{incident_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_incident(
    incident: Incident = Depends(get_incident_or_404),
    db: AsyncSession = Depends(get_async_db),
    admin: User = Depends(require_admin),
):
    await services.delete_incident(db, incident)
