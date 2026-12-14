from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "CRA Copilot"

    database_url: str

    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    llm_api_key: str = ""
    llm_model: str = "gemini-3.8-flash"

    embedding_model: str = "gemini-embedding-2-preview"
    embedding_dimensions: int = 768
    rag_collection: str = "cra_docs"

    # Empty disables the MCP HTTP endpoint at /mcp
    mcp_api_key: str = ""

    # With false, only the very first account can register itself
    allow_registration: bool = True

    # Used by scripts/seed_demo.py; empty generates a random password
    seed_admin_password: str = ""

    @field_validator("database_url")
    @classmethod
    def use_psycopg_driver(cls, url: str) -> str:
        # Hosting providers hand out plain postgres:// URLs
        for prefix in ("postgres://", "postgresql://"):
            if url.startswith(prefix):
                return "postgresql+psycopg://" + url.removeprefix(prefix)
        return url

    @property
    def async_database_url(self) -> str:
        return self.database_url.replace("+psycopg", "+asyncpg", 1)


settings = Settings()
