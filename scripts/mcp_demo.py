"""Test the MCP server like an AI app would: start it over stdio and call it.

Run:  uv run python -m scripts.mcp_demo
"""
import asyncio
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main() -> None:
    # Start "python -m app.mcp_server" as a child process, exactly like Claude Desktop does
    params = StdioServerParameters(command=sys.executable, args=["-m", "app.mcp_server"])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            tools = await session.list_tools()
            print("Tools:    ", [t.name for t in tools.tools])
            resources = await session.list_resources()
            print("Resources:", [str(r.uri) for r in resources.resources])
            prompts = await session.list_prompts()
            print("Prompts:  ", [p.name for p in prompts.prompts])

            result = await session.call_tool("find_affected_products", {"cve_id": "CVE-2023-4863"})
            print("\nfind_affected_products ->", result.content[0].text[:300], "...")

            resource = await session.read_resource("cra://incidents/open")
            print("\ncra://incidents/open ->", resource.contents[0].text[:300], "...")


asyncio.run(main())
