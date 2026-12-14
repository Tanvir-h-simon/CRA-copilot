from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_async_db
from app.modules.auth import services
from app.modules.auth.dependencies import get_current_user, get_user_or_404, require_admin
from app.modules.auth.models import User
from app.modules.auth.schemas import RoleUpdate, Token, UserCreate, UserRead

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
async def register(data: UserCreate, db: AsyncSession = Depends(get_async_db)):
    return await services.register_user(db, data)


@router.post("/login", response_model=Token)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_async_db),
):
    token = await services.login(db, form_data.username, form_data.password)
    return Token(access_token=token)


@router.get("/me", response_model=UserRead)
async def read_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.get("/users", response_model=list[UserRead])
async def read_users(
    db: AsyncSession = Depends(get_async_db),
    admin: User = Depends(require_admin),
):
    return await services.list_users(db)


@router.patch("/users/{user_id}/role", response_model=UserRead)
async def update_role(
    data: RoleUpdate,
    user: User = Depends(get_user_or_404),
    db: AsyncSession = Depends(get_async_db),
    admin: User = Depends(require_admin),
):
    return await services.change_user_role(db, user, data.role)
