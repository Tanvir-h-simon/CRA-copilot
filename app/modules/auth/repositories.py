from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.auth.models import User

def get_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email))

def count_users(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(User))

def create_user(db: Session, email: str, password_hash: str, role: str) -> User:
    user = User(email=email, password_hash=password_hash, role=role)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user