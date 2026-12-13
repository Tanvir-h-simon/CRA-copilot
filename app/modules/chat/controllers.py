from fastapi import APIRouter, Depends, HTTPException, status

from app.modules.auth.dependencies import get_current_user
from app.modules.auth.models import User
from app.modules.chat.agent import RATE_LIMIT_MESSAGE, is_rate_limit_error, run_agent
from app.modules.chat.schemas import ChatRequest, ChatResponse

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
def chat(data: ChatRequest, current_user: User = Depends(get_current_user)):
    # A normal "def" (not "async def"): FastAPI runs it in a worker thread,
    # so a slow LLM call doesn't block other requests.
    history = [m.model_dump() for m in data.history]
    try:
        result = run_agent(data.message, current_user.role, history)
    except RuntimeError as error:  # e.g. LLM_API_KEY missing
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(error))
    except Exception as error:  # LLM provider down, quota used up, ...
        if is_rate_limit_error(error):
            raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, RATE_LIMIT_MESSAGE)
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, f"The AI model failed: {error}")
    return ChatResponse(**result)
