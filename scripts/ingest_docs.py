"""Index the CRA documents for RAG: PDF -> chunks -> embeddings -> pgvector.

Run (again whenever the PDFs change):  uv run python -m scripts.ingest_docs
"""
import time
from pathlib import Path

from app.modules.knowledge.splitter import load_and_split
from app.modules.knowledge.store import get_vector_store

DOCS_DIR = Path("data/docs")
# file name -> how the source is shown in answers
SOURCES = {
    "cra-regulation-2024-2847.pdf": "CRA (Regulation (EU) 2024/2847)",
}
# Gemini free tier allows 30,000 embedding tokens per minute.
# One chunk is about 400 tokens, so 20 chunks (~8,000 tokens) every 20 seconds stays safely below it.
BATCH_SIZE = 20
PAUSE_SECONDS = 20

documents = []
for file_name, source_name in SOURCES.items():
    path = DOCS_DIR / file_name
    if not path.exists():
        print(f"Missing: {path} (skipped)")
        continue
    docs = load_and_split(path, source_name)
    sections = {d.metadata["section"] for d in docs}
    print(f"{file_name}: {len(docs)} chunks from {len(sections)} sections")
    documents.extend(docs)

if not documents:
    raise SystemExit("No documents found. Put the PDFs in data/docs first.")

store = get_vector_store()
# Start fresh, so running the script twice doesn't create duplicates
store.delete_collection()
store.create_collection()

start = time.time()


def add_with_retry(batch, attempts: int = 4) -> None:
    for attempt in range(1, attempts + 1):
        try:
            store.add_documents(batch)
            return
        except Exception as error:
            if "429" not in str(error) or attempt == attempts:
                raise
            print("  rate limit hit, waiting 60 seconds and trying again ...")
            time.sleep(60)


for i in range(0, len(documents), BATCH_SIZE):
    batch = documents[i : i + BATCH_SIZE]
    add_with_retry(batch)
    print(f"  embedded {min(i + BATCH_SIZE, len(documents))}/{len(documents)}")
    if i + BATCH_SIZE < len(documents):
        time.sleep(PAUSE_SECONDS)
print(f"Done in {time.time() - start:.0f}s")
