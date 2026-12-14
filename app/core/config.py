from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    # App
    app_name: str = "cra-copilot"
    environment: str = "dev"

    # Database
    postgres_user: str
    database_url: str
    postgres_password: str
    postgres_db: str

    # Auth
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    # LLM
    llm_api_key: str = ""
    llm_model: str = "gemini-3.8-flash"

    # RAG
    embedding_model: str = "gemini-embedding-2-preview"
    embedding_dimensions: int = 768
    rag_collection: str = "cra_docs"

    # MCP over HTTP (empty = /mcp is switched off)
    mcp_api_key: str = ""

    model_config = SettingsConfigDict(env_file=".env")

    @property
    def async_database_url(self) -> str:
        """Same database, async driver: postgresql+psycopg://... -> postgresql+asyncpg://..."""
        return self.database_url.replace("+psycopg", "+asyncpg")

settings = Settings()