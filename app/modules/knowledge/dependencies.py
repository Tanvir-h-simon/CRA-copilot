from app.core.config import settings
from app.core.exceptions import ServiceUnavailableError


async def require_llm_key() -> None:
    """Search needs the embedding model: answer 503 early if no API key is configured."""
    if not settings.llm_api_key:
        raise ServiceUnavailableError("LLM_API_KEY is missing, search is not available")
