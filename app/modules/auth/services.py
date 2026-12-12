from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password, verify_password
from app.modules.auth import repositories
from app.modules.auth.models import User
from app.modules.auth.schemas import UserCreate


def register_user(db: Session, data: UserCreate) -> User:
    email = data.email.lower()

    if repositories.get_user_by_email(db, email) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    # The very first user becomes admin, everyone after that is a viewer
    if repositories.count_users(db) == 0:
        role = "admin"
    else:
        role = "viewer"

    return repositories.create_user(db, email, hash_password(data.password), role)


def login(db: Session, email: str, password: str) -> str:
    user = repositories.get_user_by_email(db, email.lower())

    if user is None or not verify_password(password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User is disabled",
        )

    return create_access_token(user.id, user.role)


def list_users(db: Session) -> list[User]:
    return repositories.list_users(db)


def change_user_role(db: Session, user_id: int, role: str) -> User:
    user = repositories.get_user_by_id(db, user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    return repositories.update_user_role(db, user, role)
