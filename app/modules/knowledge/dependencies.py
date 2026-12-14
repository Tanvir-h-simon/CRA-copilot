from app.core.config import settings
from app.core.exceptions import ServiceUnavailableError


async def require_llm_key() -> None:
    if not settings.llm_api_key:
        raise ServiceUnavailableError("LLM_API_KEY is missing, search is not available")
