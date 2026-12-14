"""Run every agent tool directly (no LLM) and show what the model will see.

Run:  uv run python -m scripts.tools_demo
"""
import asyncio
import json

import app.main  # noqa: F401  (loads all models)
from app.db.session import async_engine
from app.modules.chat.tools import (
    find_affected_products,
    get_product_security_summary,
    list_open_incidents,
    list_products,
    tools_for_role,
)


def show(title: str, text: str) -> None:
    print(f"\n=== {title}")
    print(text[:700])


async def main() -> None:
    # Tools are async now, so we call them with ainvoke() and await the result
    show("list_products", await list_products.ainvoke({}))
    show("find_affected_products CVE-2023-4863", await find_affected_products.ainvoke({"cve_id": "CVE-2023-4863"}))
    show("list_open_incidents", await list_open_incidents.ainvoke({}))
    show(
        "get_product_security_summary shop-backend",
        await get_product_security_summary.ainvoke({"product_slug": "shop-backend"}),
    )

    print("\n=== Tools a viewer gets:", [t.name for t in tools_for_role("viewer")])
    print("=== Tools an admin gets: ", [t.name for t in tools_for_role("admin")])

    print("\n=== What the LLM sees for find_affected_products:")
    print(json.dumps(find_affected_products.tool_call_schema.model_json_schema(), indent=2))
    await async_engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
