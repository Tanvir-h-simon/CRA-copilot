"""The vector store: our chunks + their embeddings, saved in Postgres (pgvector).

langchain-postgres creates and manages two tables by itself:
  langchain_pg_collection  (one row per collection, ours is "cra_docs")
  langchain_pg_embedding   (one row per chunk: text, metadata, vector)
"""
from langchain_postgres import PGVector

from app.core.config import settings
from app.integrations.llm.client import get_embeddings

_store: PGVector | None = None


def get_vector_store() -> PGVector:
    global _store
    if _store is None:
        _store = PGVector(
            embeddings=get_embeddings(),
            connection=settings.database_url,
            collection_name=settings.rag_collection,
            embedding_length=settings.embedding_dimensions,
            use_jsonb=True,
        )
    return _store


def search(query: str, k: int = 5) -> list[dict]:
    """Find the k chunks whose meaning is closest to the question.

    score = cosine distance: 0 means identical meaning, bigger means less similar.
    """
    results = get_vector_store().similarity_search_with_score(query, k=k)
    return [
        {
            "source": doc.metadata.get("source"),
            "section": doc.metadata.get("section"),
            "title": doc.metadata.get("title"),
            "text": doc.page_content,
            "distance": round(score, 3),
        }
        for doc, score in results
    ]
