
from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import sessionmaker

from app.config import settings


# URL de connexion PostgreSQL
DATABASE_URL = URL.create("postgresql+psycopg",
    username=settings.POSTGRES_USER, password=settings.POSTGRES_PASSWORD,
    host=settings.POSTGRES_HOST, port=settings.POSTGRES_PORT, database=settings.POSTGRES_DB)



# Création du moteur de connexion
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    connect_args={"connect_timeout": 2},
)


# Création des sessions
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)
