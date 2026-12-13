from langchain_google_genai import ChatGoogleGenerativeAI

from app.core.config import settings

_chat_model: ChatGoogleGenerativeAI | None = None


def get_chat_model() -> ChatGoogleGenerativeAI:
    """Create the LangChain chat model the first time it is needed, then reuse it."""
    global _chat_model
    if _chat_model is None:
        if not settings.llm_api_key:
            raise RuntimeError("LLM_API_KEY is missing in .env")
        _chat_model = ChatGoogleGenerativeAI(
            model=settings.llm_model,
            google_api_key=settings.llm_api_key,
            temperature=0,
        )
    return _chat_model