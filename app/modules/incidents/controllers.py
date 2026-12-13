from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.modules.auth.dependencies import get_current_user, require_roles
from app.modules.auth.models import User
from app.modules.incidents import services
from app.modules.incidents.schemas import (
    IncidentCreate,
    IncidentRead,
    IncidentStatus,
    IncidentUpdate,
)

router = APIRouter(prefix="/incidents", tags=["incidents"])


@router.get("", response_model=list[IncidentRead])
def list_incidents(
    product_id: int | None = None,
    status: IncidentStatus | None = None,
    open_only: bool = False,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return services.list_incidents(db, product_id, status, open_only)


@router.post("", response_model=IncidentRead, status_code=status.HTTP_201_CREATED)
def create_incident(
    data: IncidentCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "security_engineer")),
):
    return services.create_incident(db, data)


@router.get("/{incident_id}", response_model=IncidentRead)
def get_incident(
    incident_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return services.get_incident(db, incident_id)


@router.patch("/{incident_id}", response_model=IncidentRead)
def update_incident(
    incident_id: int,
    data: IncidentUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "security_engineer")),
):
    return services.update_incident(db, incident_id, data)


@router.delete("/{incident_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_incident(
    incident_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("admin")),
):
    services.delete_incident(db, incident_id)
