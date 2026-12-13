from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import get_db
from app.modules.auth.controllers import router as auth_router
from app.modules.products.controllers import router as products_router
from app.modules.scanner.controllers import router as scanner_router
from app.modules.incidents.controllers import router as incidents_router
from app.modules.chat.controllers import router as chat_router

app = FastAPI(title=settings.app_name)

app.include_router(auth_router, prefix="/api/v1")
app.include_router(products_router, prefix="/api/v1")
app.include_router(scanner_router, prefix="/api/v1")
app.include_router(incidents_router, prefix="/api/v1")
app.include_router(chat_router, prefix="/api/v1")

@app.get("/health")
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "ok"}