from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings

from app.core.config import settings

_chat_model: ChatGoogleGenerativeAI | None = None
_embeddings: GoogleGenerativeAIEmbeddings | None = None


def _require_api_key() -> None:
    if not settings.llm_api_key:
        raise RuntimeError("LLM_API_KEY is missing in .env")


def get_chat_model() -> ChatGoogleGenerativeAI:
    """Create the LangChain chat model the first time it is needed, then reuse it."""
    global _chat_model
    if _chat_model is None:
        _require_api_key()
        _chat_model = ChatGoogleGenerativeAI(
            model=settings.llm_model,
            google_api_key=settings.llm_api_key,
        )
    return _chat_model


def get_embeddings() -> GoogleGenerativeAIEmbeddings:
    """The embedding model: turns text into a vector of numbers (768 of them).

    embed_documents() is used for our chunks, embed_query() for the user's question.
    """
    global _embeddings
    if _embeddings is None:
        _require_api_key()
        _embeddings = GoogleGenerativeAIEmbeddings(
            model=settings.embedding_model,
            google_api_key=settings.llm_api_key,
            output_dimensionality=settings.embedding_dimensions,
        )
    return _embeddings


def is_rate_limit_error(error: Exception) -> bool:
    """Gemini answers HTTP 429 / RESOURCE_EXHAUSTED when a quota is used up."""
    text = str(error)
    return "429" in text or "RESOURCE_EXHAUSTED" in text
