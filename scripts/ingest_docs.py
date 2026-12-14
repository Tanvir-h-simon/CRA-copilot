"""Index the CRA documents for RAG: PDF -> chunks -> embeddings -> pgvector.

Run (again whenever the PDFs change):  uv run python -m scripts.ingest_docs
The logic lives in app/modules/knowledge/services.py; this script only starts it.
"""
import asyncio
import time
from pathlib import Path

import app.main  # noqa: F401  (loads all models)
from app.db.session import AsyncSessionLocal, async_engine
from app.modules.knowledge import services as knowledge_services

DOCS_DIR = Path("data/docs")
# file name -> how the source is shown in answers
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
