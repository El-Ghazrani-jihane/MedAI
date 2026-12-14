
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config import settings


# URL de connexion PostgreSQL
DATABASE_URL = (
    f"postgresql+psycopg://"
    f"{settings.POSTGRES_USER}:"
    f"{settings.POSTGRES_PASSWORD}@"
    f"{settings.POSTGRES_HOST}:"
    f"{settings.POSTGRES_PORT}/"
    f"{settings.POSTGRES_DB}"
)


# Création du moteur de connexion
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
)


# Création des sessions
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)
