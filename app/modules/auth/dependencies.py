import jwt
from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import decode_access_token
from app.db.session import get_async_db
from app.modules.auth import repositories, services
from app.modules.auth.models import User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_async_db),
) -> User:
    """Check the JWT and load the user from the database (so the role is always current)."""
    try:
        payload = decode_access_token(token)  # also checks the expiry ("exp")
        user_id = int(payload["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise UnauthorizedError()

    user = await repositories.get_user_by_id(db, user_id)
    if user is None or not user.is_active:
        raise UnauthorizedError()

    return user


def require_roles(*allowed_roles: str):
    """Build a dependency that only lets users with one of these roles through."""

    async def checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_roles:
            raise ForbiddenError("You don't have permission for this action")
        return current_user

    return checker


# Ready-made role checks, used by every module
require_admin = require_roles("admin")
require_engineer = require_roles("admin", "security_engineer")


async def get_user_or_404(user_id: int, db: AsyncSession = Depends(get_async_db)) -> User:
    return await services.get_user_or_404(db, user_id)
