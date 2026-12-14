"""MCP over streamable HTTP, mounted at /mcp and protected by a Bearer API key."""

import secrets

from starlette.responses import JSONResponse

from app.core.config import settings
from app.mcp_server import mcp


class RequireApiKey:
    """ASGI middleware that rejects requests without the configured Bearer key."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            headers = dict(scope["headers"])
            auth = headers.get(b"authorization", b"").decode()
            expected = f"Bearer {settings.mcp_api_key}"
            if not secrets.compare_digest(auth, expected):
                response = JSONResponse(
                    {"detail": "Invalid or missing MCP API key"}, status_code=401
                )
                await response(scope, receive, send)
                return
        await self.app(scope, receive, send)


def build_mcp_http_app():
    # host="0.0.0.0" turns off the localhost-only guard; the API key protects the endpoint
    app = mcp.streamable_http_app(
        streamable_http_path="/",
        stateless_http=True,
        json_response=True,
        host="0.0.0.0",
    )
    return RequireApiKey(app)
