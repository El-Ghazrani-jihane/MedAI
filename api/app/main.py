from fastapi import FastAPI
from app.config import settings

app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0"
)


@app.get("/")
def home():
    return {
        "message": "Bienvenue dans MedAI",
        "environment": settings.APP_ENV
    }


@app.get("/health")
def health():
    return {
        "status": "OK"
    }