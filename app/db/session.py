from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings

# asyncpg driver: works with the default event loop on Windows too.
# (Alembic and langchain-postgres keep the sync psycopg URL from settings.database_url.)
async_engine = create_async_engine(settings.async_database_url)

# expire_on_commit=False: after commit, objects keep their values.
# (Reloading them would need an "await" on simple attribute access, which async can't do.)
AsyncSessionLocal = async_sessionmaker(async_engine, expire_on_commit=False, autoflush=False)


async def get_async_db():
    """FastAPI dependency: one async session per request, closed automatically."""
    async with AsyncSessionLocal() as session:
        yield session
