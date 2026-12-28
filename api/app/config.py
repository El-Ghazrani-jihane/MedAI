
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


# Chemin vers le fichier .env situé à la racine du projet
BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):

    # PostgreSQL
    POSTGRES_DB: str = "MedAI"
    POSTGRES_USER: str = "medai"
    POSTGRES_PASSWORD: str = ""
    POSTGRES_HOST: str = "postgres"
    POSTGRES_PORT: int = 5432

    # Qdrant
    QDRANT_HOST: str = "qdrant"
    QDRANT_PORT: int = 6333
    QDRANT_URL: str = "http://qdrant:6333"
    QDRANT_COLLECTION: str = "MedAI"
    QDRANT_KNOWLEDGE_COLLECTION: str = "medai_knowledge_v1"
    QDRANT_PROTOCOL_COLLECTION: str = "medai_protocols_v1"

    # Redis
    REDIS_HOST: str = "redis"
    REDIS_PORT: int = 6379
    REDIS_URL: str = "redis://redis:6379/0"

    # Ollama
    OLLAMA_BASE_URL: str = "http://ollama:11434"
    OLLAMA_MODEL: str = "qwen2.5:3b"

    # Application
    APP_NAME: str = "MedAI"
    APP_ENV: str = "development"
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000

    REPORT_KEY_PATH: str = "/var/lib/medai-private/report.key"
    METRICS_ENABLED: bool = False
    SESSION_TTL_SECONDS: int = 1800
    OLLAMA_TIMEOUT_SECONDS: float = 20.0
    CHAT_INTENT_TIMEOUT_SECONDS: float = 4.0
    APPROVED_PROTOCOL_DIR: str = "/data/fiches/approuvees"
    TRUSTED_REVIEWERS_FILE: str = "/data/config/trusted_reviewers.json"
    APPROVED_AUDIO_DIR: str = "/data/audio/approuves"
    ASR_MODEL_PATH: str = "/models/whisper"
    ASR_ENABLED: bool = False

    model_config = SettingsConfigDict(
    env_file=str(BASE_DIR / ".env"),
    env_file_encoding="utf-8",
    case_sensitive=True,
    extra="ignore"
)


# Instance globale de configuration
settings = Settings()

