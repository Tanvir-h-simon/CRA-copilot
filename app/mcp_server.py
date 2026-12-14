"""MCP server exposing CRA Copilot to other AI clients.

stdio: python -m app.mcp_server
HTTP:  mounted at /mcp by app.main when MCP_API_KEY is set
"""

from mcp.server.mcpserver import MCPServer

from app.modules.chat import tools

mcp = MCPServer(
    name="cra-copilot",
    instructions=(
        "Tools for a company's product security team: which products are affected by a CVE, "
        "open EU Cyber Resilience Act incidents and their reporting deadlines, and search in the CRA text. "
        "Never invent deadlines; use the tools."
    ),
)


# MCP clients are not app users, so only read-only tools are exposed
@mcp.tool()
async def list_products() -> str:
    """List all products with their slug, version and whether they are sold on the EU market."""
    return await tools.list_products.ainvoke({})


@mcp.tool()
async def find_affected_products(cve_id: str) -> str:
    """Find which products are affected by a CVE (e.g. "CVE-2023-4863"), with versions, fixed version and KEV status."""
    return await tools.find_affected_products.ainvoke({"cve_id": cve_id})


@mcp.tool()
async def list_open_incidents() -> str:
    """List open EU CRA incidents with the next report due, its deadline (UTC) and hours left."""
    return await tools.list_open_incidents.ainvoke({})


@mcp.tool()
async def get_product_security_summary(product_slug: str) -> str:
    """Security overview of one product (slug, e.g. "shop-backend"): findings by severity, KEV CVEs, open incidents."""
    return await tools.get_product_security_summary.ainvoke({"product_slug": product_slug})


@mcp.tool()
async def search_cra_documents(question: str) -> str:
    """Search the official EU Cyber Resilience Act text. Returns relevant passages with their Article; cite them."""
    return await tools.search_cra_documents.ainvoke({"question": question})


@mcp.resource("cra://incidents/open", mime_type="application/json")
async def open_incidents_resource() -> str:
    """All open CRA incidents with their deadlines."""
    return await tools.list_open_incidents.ainvoke({})


@mcp.resource("cra://products", mime_type="application/json")
async def products_resource() -> str:
    """All products of the company."""
    return await tools.list_products.ainvoke({})


@mcp.prompt()
def draft_early_warning(product_slug: str) -> str:
    """Draft the 24-hour CRA early warning for a product's open incident."""
    return (
        f"Draft the EU Cyber Resilience Act early warning notification for the product '{product_slug}'.\n"
        "1. Use get_product_security_summary and list_open_incidents to get the incident, CVE and deadline.\n"
        "2. Use search_cra_documents to find what an early warning must contain (Article 14).\n"
        "3. Write the draft with: product, vulnerability, deadline, and every element the law requires.\n"
        "Cite the CRA articles you used. Mark anything you don't know as [TO FILL IN]."
    )


if __name__ == "__main__":
    mcp.run()
