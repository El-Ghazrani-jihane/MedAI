
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


# Chemin vers le fichier .env situé à la racine du projet
BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):

    # PostgreSQL
    POSTGRES_DB: str
    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    POSTGRES_HOST: str
    POSTGRES_PORT: int

    # Qdrant
    QDRANT_HOST: str
    QDRANT_PORT: int
    QDRANT_URL: str
    QDRANT_COLLECTION: str
    QDRANT_KNOWLEDGE_COLLECTION: str = "medai_knowledge_v1"
    QDRANT_PROTOCOL_COLLECTION: str = "medai_protocols_v1"

    # Redis
    REDIS_HOST: str
    REDIS_PORT: int
    REDIS_URL: str

    # Ollama
    OLLAMA_BASE_URL: str
    OLLAMA_MODEL: str

    # Application
    APP_NAME: str
    APP_ENV: str
    API_HOST: str
    API_PORT: int

    model_config = SettingsConfigDict(
    env_file=str(BASE_DIR / ".env"),
    env_file_encoding="utf-8",
    case_sensitive=True,
    extra="ignore"
)


# Instance globale de configuration
settings = Settings()

