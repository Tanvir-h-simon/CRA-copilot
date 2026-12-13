"""Step 6b check: run every agent tool directly (no LLM) and show what the model will see.

Run:  uv run python -m scripts.tools_demo
"""
import json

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


show("list_products", list_products.invoke({}))
show("find_affected_products CVE-2023-4863", find_affected_products.invoke({"cve_id": "CVE-2023-4863"}))
show("list_open_incidents", list_open_incidents.invoke({}))
show("get_product_security_summary shop-backend", get_product_security_summary.invoke({"product_slug": "shop-backend"}))

print("\n=== Tools a viewer gets:", [t.name for t in tools_for_role("viewer")])
print("=== Tools an admin gets: ", [t.name for t in tools_for_role("admin")])

print("\n=== What the LLM sees for find_affected_products:")
print(json.dumps(find_affected_products.tool_call_schema.model_json_schema(), indent=2))
