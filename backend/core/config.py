from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import model_validator
from functools import lru_cache
from typing import Literal

class Settings(BaseSettings):

    llm_provider: Literal["openai", "groq"] = "groq"

    openai_api_key: str = ""
    openai_model: str = "gpt-4o"
    openai_model_fast: str = "gpt-4o-mini"

    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"
    groq_model_fast: str = "llama-3.1-8b-instant"

    database_url: str = "sqlite+aiosqlite:///./teachinator.db"

    secret_key: str = "dev-secret-key-change-in-production"

    google_client_id: str = ""
    google_client_secret: str = ""
    google_redirect_uri: str = "http://localhost:8000/api/auth/google/callback"

    frontend_url: str = "http://localhost:5173"

    cookie_secure: bool = False

    allowed_origins: str = "http://localhost:5173"

    rate_limit_per_minute: int = 10

    log_level: str = "INFO"

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False)

    @model_validator(mode="after")
    def check_api_key(self) -> "Settings":
        if self.llm_provider == "openai" and not self.openai_api_key:
            raise ValueError("OPENAI_API_KEY is required when LLM_PROVIDER=openai")
        if self.llm_provider == "groq" and not self.groq_api_key:
            raise ValueError("GROQ_API_KEY is required when LLM_PROVIDER=groq")
        return self

    @property
    def allowed_origins_list(self) -> list[str]:
        return [o.strip() for o in self.allowed_origins.split(",")]

    @property
    def active_model(self) -> str:
        return self.groq_model if self.llm_provider == "groq" else self.openai_model

    @property
    def active_model_fast(self) -> str:
        return self.groq_model_fast if self.llm_provider == "groq" else self.openai_model_fast

    @property
    def active_api_key(self) -> str:
        return self.groq_api_key if self.llm_provider == "groq" else self.openai_api_key

    @property
    def active_base_url(self) -> str | None:
        return "https://api.groq.com/openai/v1" if self.llm_provider == "groq" else None

@lru_cache
def get_settings() -> Settings:
    return Settings()
