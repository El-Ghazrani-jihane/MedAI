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

@app.get("/health/qdrant")
def qdrant_health():
    from fastapi import HTTPException
    from app.services.qdrant_service import client

    db = None
    try:
        db = client(settings.QDRANT_URL)
        names = {c.name for c in db.get_collections().collections}
        return {"status": "OK", "knowledge_collection_ready": settings.QDRANT_KNOWLEDGE_COLLECTION in names,
                "protocol_collection_ready": settings.QDRANT_PROTOCOL_COLLECTION in names}
    except Exception:
        raise HTTPException(status_code=503, detail="Qdrant indisponible")
    finally:
        if db is not None:
            db.close()
