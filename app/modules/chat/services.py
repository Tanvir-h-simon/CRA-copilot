import logging
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadGatewayError, NotFoundError, RateLimitError, ServiceUnavailableError
from app.integrations.llm.client import is_rate_limit_error
from app.modules.auth.models import User
from app.modules.chat import repositories
from app.modules.chat.agent import run_agent
from app.modules.chat.models import ChatMessage
from app.modules.chat.schemas import ChatRequest, ChatResponse

logger = logging.getLogger(__name__)

RATE_LIMIT_MESSAGE = "The AI model's usage limit is reached. Please try again later."


async def get_conversation_or_404(db: AsyncSession, user: User, conversation_id: str) -> list[ChatMessage]:
    messages = await repositories.list_conversation(db, conversation_id, user.id)
    if not messages:
        raise NotFoundError("Conversation not found")
    return messages


async def chat(db: AsyncSession, user: User, data: ChatRequest) -> ChatResponse:
    # 1. Build the history (multi-turn)
    if data.history:
        history = [m.model_dump() for m in data.history]
        conversation_id = data.conversation_id or str(uuid.uuid4())
    elif data.conversation_id:
        earlier = await get_conversation_or_404(db, user, data.conversation_id)
        history = [{"role": m.role, "content": m.content} for m in earlier[-repositories.MAX_HISTORY:]]
        conversation_id = data.conversation_id
    else:
        history = []
        conversation_id = str(uuid.uuid4())

    # 2. Run the agent (the tools it gets depend on the user's role)
    try:
        result = await run_agent(data.message, user.role, history)
    except RuntimeError as error:  # e.g. LLM_API_KEY missing
        raise ServiceUnavailableError(str(error))
    except Exception as error:
        if is_rate_limit_error(error):
            raise RateLimitError(RATE_LIMIT_MESSAGE)
        logger.exception("Agent failed")
        raise BadGatewayError("The AI model failed. Please try again.")

    # 3. Save the exchange and answer
    await repositories.add_exchange(
        db, conversation_id, user.id, data.message, result["answer"], result["tools_used"]
    )
    return ChatResponse(conversation_id=conversation_id, **result)
