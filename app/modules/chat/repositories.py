from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.chat.models import ChatMessage

MAX_HISTORY = 20


async def add_exchange(
    db: AsyncSession,
    conversation_id: str,
    user_id: int,
    question: str,
    answer: str,
    tools_used: list[str],
) -> None:
    """Save the user's question and the agent's answer together."""
    db.add(ChatMessage(conversation_id=conversation_id, user_id=user_id, role="user", content=question, tools_used=[]))
    db.add(
        ChatMessage(
            conversation_id=conversation_id,
            user_id=user_id,
            role="assistant",
            content=answer,
            tools_used=tools_used,
        )
    )
    await db.commit()


async def list_conversation(db: AsyncSession, conversation_id: str, user_id: int) -> list[ChatMessage]:
    """The messages of one conversation, only if it belongs to this user."""
    query = (
        select(ChatMessage)
        .where(ChatMessage.conversation_id == conversation_id, ChatMessage.user_id == user_id)
        .order_by(ChatMessage.id)
    )
    result = await db.scalars(query)
    return list(result)
