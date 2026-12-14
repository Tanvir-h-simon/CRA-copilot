"""Index the documents in data/docs into the pgvector knowledge base."""

import asyncio
import time
from pathlib import Path

import app.main  # noqa: F401  registers all models
from app.db.session import AsyncSessionLocal, async_engine
from app.modules.knowledge import services as knowledge_services

DOCS_DIR = Path("data/docs")
SOURCES = {
    "cra-regulation-2024-2847.pdf": "CRA (Regulation (EU) 2024/2847)",
}


async def main() -> None:
    start = time.time()
    async with AsyncSessionLocal() as db:
        documents = await knowledge_services.ingest_all(db, DOCS_DIR, SOURCES)
    await async_engine.dispose()
    for doc in documents:
        print(f"Indexed: {doc.file_name} ({doc.chunks} chunks)")
    print(f"Done in {time.time() - start:.0f}s")


if __name__ == "__main__":
    asyncio.run(main())
