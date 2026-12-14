from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings

# --- Sync (old). Removed at the end of Phase 2, when every module is async. ---
engine = create_engine(settings.database_url)

SessionLocal = sessionmaker(bind=engine, autoflush=False)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# --- Async (new) ---
# asyncpg driver: works with the default event loop on Windows too
async_engine = create_async_engine(settings.async_database_url)

# expire_on_commit=False: after commit, objects keep their values.
# (Reloading them would need an "await" on simple attribute access, which async can't do.)
AsyncSessionLocal = async_sessionmaker(async_engine, expire_on_commit=False, autoflush=False)


async def get_async_db():
    """FastAPI dependency: one async session per request, closed automatically."""
    async with AsyncSessionLocal() as session:
        yield session
