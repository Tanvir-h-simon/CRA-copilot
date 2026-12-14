from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_async_db
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.models import User
from app.modules.chat import services
from app.modules.chat.dependencies import get_conversation_or_404
from app.modules.chat.models import ChatMessage
from app.modules.chat.schemas import ChatMessageRead, ChatRequest, ChatResponse

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
async def chat(
    data: ChatRequest,
    db: AsyncSession = Depends(get_async_db),
    current_user: User = Depends(get_current_user),
):
    return await services.chat(db, current_user, data)


@router.get("/conversations/{conversation_id}", response_model=list[ChatMessageRead])
async def get_conversation(messages: list[ChatMessage] = Depends(get_conversation_or_404)):
    return messages
