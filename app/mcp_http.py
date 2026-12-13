"""Serve the MCP server over HTTP at /mcp, protected by an API key.

An AI app connects to https://<your-server>/mcp and sends the header
    Authorization: Bearer <MCP_API_KEY>
If MCP_API_KEY is empty in .env, the HTTP endpoint is switched off (stdio still works).
"""
import secrets

from starlette.responses import JSONResponse

from app.core.config import settings
from app.mcp_server import mcp


class RequireApiKey:
    """A tiny ASGI middleware: reject every request without the right Bearer token."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            headers = dict(scope["headers"])
            auth = headers.get(b"authorization", b"").decode()
            expected = f"Bearer {settings.mcp_api_key}"
            # compare_digest: constant-time comparison, so the key can't be guessed by timing
            if not secrets.compare_digest(auth, expected):
                response = JSONResponse({"detail": "Invalid or missing MCP API key"}, status_code=401)
                await response(scope, receive, send)
                return
        await self.app(scope, receive, send)


def build_mcp_http_app():
    # stateless + JSON: every request stands alone, which is simplest to host.
    # host="0.0.0.0": we protect /mcp with the API key instead of "localhost only".
    app = mcp.streamable_http_app(
        streamable_http_path="/",
        stateless_http=True,
        json_response=True,
        host="0.0.0.0",
    )
    return RequireApiKey(app)
