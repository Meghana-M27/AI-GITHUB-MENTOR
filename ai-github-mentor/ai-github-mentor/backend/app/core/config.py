"""
Central application configuration.
All values are read from environment variables (see .env.example at repo root).
Never hardcode secrets here — this file only defines shape + safe defaults.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # --- App ---
    APP_NAME: str = "AI GitHub Mentor"
    ENV: str = "development"
    DEBUG: bool = True
    FRONTEND_URL: str = "http://localhost:5173"
    BACKEND_URL: str = "http://localhost:8000"

    # --- Database ---
    DATABASE_URL: str = "postgresql://mentor:mentor@postgres:5432/ai_github_mentor"

    # --- JWT ---
    JWT_SECRET_KEY: str = "change-this-secret-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days

    # --- GitHub OAuth ---
    GITHUB_CLIENT_ID: str = ""
    GITHUB_CLIENT_SECRET: str = ""
    GITHUB_OAUTH_REDIRECT_URI: str = "http://localhost:8000/api/auth/github/callback"

    # --- GitHub API ---
    GITHUB_API_BASE: str = "https://api.github.com"

    # --- AI / OpenRouter ---
    OPENROUTER_API_KEY: str = ""
    OPENROUTER_BASE_URL: str = "https://openrouter.ai/api/v1"
    AI_MODEL: str = "openai/gpt-4o-mini"
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"

    # --- Storage ---
    REPO_STORAGE_PATH: str = "app/storage/repos"
    CHROMA_PERSIST_PATH: str = "app/storage/chroma"

    # --- Limits ---
    MAX_REPO_SIZE_MB: int = 300
    MAX_FILES_TO_INDEX: int = 800
    CHUNK_SIZE: int = 1200
    CHUNK_OVERLAP: int = 150
    RATE_LIMIT_PER_MINUTE: int = 30

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
