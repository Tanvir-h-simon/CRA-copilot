from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError, UnauthorizedError
from app.core.security import create_access_token, hash_password, verify_password
from app.modules.auth import repositories
from app.modules.auth.models import User
from app.modules.auth.schemas import UserCreate


async def register_user(db: AsyncSession, data: UserCreate) -> User:
    email = data.email.lower()

    if await repositories.get_user_by_email(db, email) is not None:
        raise ConflictError("Email already registered")

    is_first_user = await repositories.count_users(db) == 0
    if not is_first_user and not settings.allow_registration:
        raise ForbiddenError("Registration is closed. Ask an admin for an account")

    # The first account bootstraps the system as admin
    role = "admin" if is_first_user else "viewer"

    return await repositories.create_user(db, email, hash_password(data.password), role)


async def login(db: AsyncSession, email: str, password: str) -> str:
    user = await repositories.get_user_by_email(db, email.lower())

    # One message for both cases, so registered emails can't be probed
    if user is None or not verify_password(password, user.password_hash):
        raise UnauthorizedError("Incorrect email or password")

    if not user.is_active:
        raise ForbiddenError("User is disabled")

    return create_access_token(user.id, user.role)


async def get_user_or_404(db: AsyncSession, user_id: int) -> User:
    user = await repositories.get_user_by_id(db, user_id)
    if user is None:
        raise NotFoundError("User not found")
    return user


async def list_users(db: AsyncSession) -> list[User]:
    return await repositories.list_users(db)


async def change_user_role(db: AsyncSession, user: User, role: str) -> User:
    return await repositories.update_user_role(db, user, role)
