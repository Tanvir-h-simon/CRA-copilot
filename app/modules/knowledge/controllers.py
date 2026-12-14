from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_async_db
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.models import User
from app.modules.knowledge import services
from app.modules.knowledge.dependencies import require_llm_key
from app.modules.knowledge.schemas import DocumentRead, SearchHit, SearchRequest

router = APIRouter(prefix="/knowledge", tags=["knowledge (RAG)"])


@router.get("/documents", response_model=list[DocumentRead])
async def list_documents(
    db: AsyncSession = Depends(get_async_db),
    user: User = Depends(get_current_user),
):
    """Which documents are in the knowledge base."""
    return await services.list_documents(db)


@router.post("/search", response_model=list[SearchHit], dependencies=[Depends(require_llm_key)])
async def search(data: SearchRequest, user: User = Depends(get_current_user)):
    """The retrieval step of RAG alone: the chunks closest in meaning to the question."""
    return await services.search(data.question, data.k)
