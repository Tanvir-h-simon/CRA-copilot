from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import settings

async_engine = create_async_engine(settings.async_database_url)

# expire_on_commit=False keeps attribute access after a commit free of implicit async IO
AsyncSessionLocal = async_sessionmaker(async_engine, expire_on_commit=False, autoflush=False)


async def get_async_db():
    async with AsyncSessionLocal() as session:
        yield session
