"""Try the retrieval step alone (no chat model): which chunks match a question?

Run:  uv run python -m scripts.rag_search "What must the early warning contain?"
"""
import asyncio
import sys

from app.modules.knowledge import services as knowledge_services


async def main() -> None:
    question = sys.argv[1] if len(sys.argv) > 1 else "When must a manufacturer report an actively exploited vulnerability?"
    print(f"Question: {question}\n")
    hits = await knowledge_services.search(question, k=5)
    for i, hit in enumerate(hits, start=1):
        print(f"{i}. {hit.section}: {hit.title}  (distance {hit.distance})")
        print("   " + hit.text[:250].replace("\n", " ") + " ...\n")


if __name__ == "__main__":
    asyncio.run(main())
