from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.error_handlers import register_exception_handlers
from app.db.session import get_async_db
from app.mcp_http import build_mcp_http_app
from app.mcp_server import mcp
from app.modules.auth.controllers import router as auth_router
from app.modules.products.controllers import router as products_router
from app.modules.scanner.controllers import router as scanner_router
from app.modules.incidents.controllers import router as incidents_router
from app.modules.chat.controllers import router as chat_router
from app.modules.knowledge.controllers import router as knowledge_router

STATIC_DIR = Path(__file__).parent / "static"

# MCP over HTTP is only switched on when MCP_API_KEY is set in .env
mcp_http_app = build_mcp_http_app() if settings.mcp_api_key else None


@asynccontextmanager
async def lifespan(app: FastAPI):
    if mcp_http_app is None:
        yield
        return
    # The MCP HTTP transport needs its session manager running while the app runs
    async with mcp.session_manager.run():
        yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)
register_exception_handlers(app)

app.include_router(auth_router, prefix="/api/v1")
app.include_router(products_router, prefix="/api/v1")
app.include_router(scanner_router, prefix="/api/v1")
app.include_router(incidents_router, prefix="/api/v1")
app.include_router(chat_router, prefix="/api/v1")
app.include_router(knowledge_router, prefix="/api/v1")

if mcp_http_app is not None:
    app.mount("/mcp", mcp_http_app)

# Frontend: plain HTML/CSS/JS files, served by FastAPI itself
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/", include_in_schema=False)
async def frontend():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/v1/health", tags=["health"])
async def health(db: AsyncSession = Depends(get_async_db)):
    await db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "ok"}