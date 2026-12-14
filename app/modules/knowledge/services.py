import asyncio
from collections.abc import Callable
from pathlib import Path

from langchain_core.documents import Document as LangchainDocument
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadGatewayError, RateLimitError, ServiceUnavailableError
from app.integrations.llm.client import is_rate_limit_error
from app.modules.knowledge import repositories, store
from app.modules.knowledge.models import Document
from app.modules.knowledge.schemas import SearchHit
from app.modules.knowledge.splitter import load_and_split

# About 8,000 tokens per batch keeps ingestion under the Gemini free-tier limit of 30,000/min
BATCH_SIZE = 20
PAUSE_SECONDS = 20


async def search(question: str, k: int = 5) -> list[SearchHit]:
    """Return the k chunks closest to the question. PGVector is sync, so it runs in a thread."""
    try:
        hits = await asyncio.to_thread(store.search, question, k)
    except RuntimeError as error:
        raise ServiceUnavailableError(str(error)) from None
    except Exception as error:
        if is_rate_limit_error(error):
            raise RateLimitError(
                "The embedding model's usage limit is reached. Try again later."
            ) from None
        raise BadGatewayError("The embedding model failed. Try again later.") from error
    return [SearchHit(**hit) for hit in hits]


async def list_documents(db: AsyncSession) -> list[Document]:
    return await repositories.list_documents(db)


async def _embed_with_retry(
    batch: list[LangchainDocument],
    attempts: int = 4,
    on_progress: Callable[[str], None] = print,
) -> None:
    vector_store = store.get_vector_store()
    for attempt in range(1, attempts + 1):
        try:
            await asyncio.to_thread(vector_store.add_documents, batch)
            return
        except Exception as error:
            if not is_rate_limit_error(error) or attempt == attempts:
                raise
            on_progress("  rate limit hit, waiting 60 seconds and trying again ...")
            await asyncio.sleep(60)


async def ingest_all(
    db: AsyncSession,
    docs_dir: Path,
    sources: dict[str, str],
    on_progress: Callable[[str], None] = print,
) -> list[Document]:
    """Rebuild the knowledge base from scratch. Safe to run again.

    sources maps a file name in docs_dir to the source name cited in answers.
    """
    chunks_per_file = {}
    for file_name, source_name in sources.items():
        path = docs_dir / file_name
        if not path.exists():
            on_progress(f"Missing: {path} (skipped)")
            continue
        docs = await asyncio.to_thread(load_and_split, path, source_name)
        sections = {d.metadata["section"] for d in docs}
        on_progress(f"{file_name}: {len(docs)} chunks from {len(sections)} sections")
        chunks_per_file[file_name] = docs

    if not chunks_per_file:
        raise ServiceUnavailableError("No documents found. Put the PDFs in data/docs first.")

    vector_store = store.get_vector_store()
    await asyncio.to_thread(vector_store.delete_collection)
    await asyncio.to_thread(vector_store.create_collection)
    await repositories.delete_all_documents(db)

    created = []
    for file_name, docs in chunks_per_file.items():
        for i in range(0, len(docs), BATCH_SIZE):
            await _embed_with_retry(docs[i : i + BATCH_SIZE], on_progress=on_progress)
            on_progress(f"  {file_name}: embedded {min(i + BATCH_SIZE, len(docs))}/{len(docs)}")
            if i + BATCH_SIZE < len(docs):
                await asyncio.sleep(PAUSE_SECONDS)
        created.append(
            await repositories.create_document(db, file_name, sources[file_name], len(docs))
        )
    return created
