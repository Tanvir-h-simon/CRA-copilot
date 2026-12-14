from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_async_db
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.models import User
from app.modules.chat import services
from app.modules.chat.models import ChatMessage


async def get_conversation_or_404(
    conversation_id: str,
    db: AsyncSession = Depends(get_async_db),
    user: User = Depends(get_current_user),
) -> list[ChatMessage]:
    """Path dependency: the messages of one of the current user's conversations, or 404."""
    return await services.get_conversation_or_404(db, user, conversation_id)
