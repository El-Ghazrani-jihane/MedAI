from pathlib import Path
import os
os.environ["LANGSMITH_TRACING"] = "false"
os.environ["LANGCHAIN_TRACING_V2"] = "false"
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from app.config import settings
from app.agent.graph import build_graph
from app.guardrails.protocols import Registry
from app.services.qdrant_service import client, KNOWLEDGE, PROTOCOLS
from app.services.classifier import Classifier
from app.services.session_store import RedisStore
from app.services.asr import LocalASR
from app.routes.sessions import router
from app.routes.speech import router as speech_router
from app.routes.accounts import router as accounts_router
from app.services.accounts import AccountStore

def create_app(*, store=None, classifier=None, registry=None, asr=None, db=None, accounts=None):
    app = FastAPI(title=settings.APP_NAME, version="3.0.0",
                  docs_url="/docs" if settings.APP_ENV == "development" else None,
                  redoc_url=None)
    # Aucun service réseau n'est contacté à l'import. Connexion effectuée à la demande.
    db = db if db is not None else client(settings.QDRANT_URL, timeout=3)
    store = store if store is not None else RedisStore(settings.REDIS_URL, settings.SESSION_TTL_SECONDS)
    classifier = classifier if classifier is not None else Classifier(settings.OLLAMA_BASE_URL, settings.OLLAMA_MODEL, settings.OLLAMA_TIMEOUT_SECONDS, settings.CHAT_INTENT_TIMEOUT_SECONDS)
    registry = registry if registry is not None else Registry(db, Path(settings.APPROVED_PROTOCOL_DIR), Path(settings.TRUSTED_REVIEWERS_FILE))
    app.state.store, app.state.registry, app.state.db = store, registry, db
    app.state.graph = build_graph(classifier, registry)
    app.state.asr = asr if asr is not None else LocalASR(settings.ASR_MODEL_PATH) if settings.ASR_ENABLED else None
    if accounts is None:
        from app.database import engine
        accounts = AccountStore(engine)
    app.state.accounts = accounts
    app.include_router(accounts_router)
    app.include_router(router)
    app.include_router(speech_router)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request, exc):
        # Ne jamais renvoyer le texte personnel brut contenu dans une erreur Pydantic.
        return JSONResponse({"detail": "Données de requête non valides"}, status_code=422)


    @app.middleware("http")
    async def protect(request: Request, call_next):
        # Pas de CORS ouvert ni de journalisation du corps. Sessions privées.
        if request.url.path.startswith("/v1/"):
            length = request.headers.get("content-length")
            limit = 5 * 1024 * 1024 if request.url.path.endswith("/transcribe") else 16_384
            if length and (not length.isdigit() or int(length) > limit):
                return JSONResponse({"detail": "Requête trop volumineuse"}, status_code=413)
            if isinstance(store, RedisStore):
                from hashlib import sha256
                from time import time
                from starlette.concurrency import run_in_threadpool
                # Limitation best-effort par adresse/vue du proxy, sans conserver l'IP brute.
                key = ("medai:auth-rate:" if request.url.path in ("/v1/accounts/login", "/v1/accounts/register") else "medai:rate:") + sha256((request.client.host if request.client else "unknown").encode()).hexdigest() + ":" + str(int(time() / 60))
                def allow():
                    with store.redis.pipeline(transaction=True) as p:
                        n, _ = p.incr(key).expire(key, 120).execute()
                    return n <= (12 if request.url.path in ("/v1/accounts/login", "/v1/accounts/register") else 120)
                try:
                    if not await run_in_threadpool(allow):
                        return JSONResponse({"detail": "Limite atteinte ; contactez les secours"}, status_code=429)
                except Exception:
                    return JSONResponse({"detail": "Service indisponible ; contactez les secours"}, status_code=503)
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    @app.get("/")
    def home():
        return {"message": "MedAI", "mode": "prototype", "environment": settings.APP_ENV}

    @app.get("/health")
    def health():
        return {"status": "OK", "version": app.version}

    @app.get("/health/qdrant")
    def qdrant_health():
        try:
            names = {c.name for c in db.get_collections().collections}
            return {"status": "OK", "knowledge_collection_ready": KNOWLEDGE in names, "protocol_collection_ready": PROTOCOLS in names}
        except Exception:
            return JSONResponse({"status": "unavailable"}, status_code=503)

    @app.get("/health/postgres")
    def postgres_health():
        try:
            from sqlalchemy import text
            from app.database import engine
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))
            return {"status": "OK"}
        except Exception:
            return JSONResponse({"status": "unavailable"}, status_code=503)

    @app.get("/v1/health")
    def full_health():
        qdrant = {"documentary_collection": KNOWLEDGE, "protocol_collection": PROTOCOLS,
                  "documentary_points": None, "protocol_index_points": None,
                  "status": "unavailable", "error_type": None}
        try:
            names = {c.name for c in db.get_collections().collections}
            for name, field in ((KNOWLEDGE, "documentary_points"), (PROTOCOLS, "protocol_index_points")):
                if name in names:
                    qdrant[field] = db.count(name, exact=True).count
            qdrant["status"] = "ok" if {KNOWLEDGE, PROTOCOLS} <= names else "missing_collections"
        except Exception as exc:
            # Uniquement le type d'erreur : pas d'URL avec secret, ni de contenu.
            qdrant["error_type"] = type(exc).__name__
        try:
            redis_ok = bool(store.redis.ping()) if isinstance(store, RedisStore) else False
        except Exception:
            redis_ok = False
        ollama_ready = classifier.ready() if hasattr(classifier, "ready") else False
        asr_ready = bool(app.state.asr and getattr(app.state.asr, "ready", lambda: False)())
        from app.services.tts import ready as tts_ready
        from app.guardrails.privacy import ready as presidio_ready
        return {"version": app.version, "presidio_patterns_ready": presidio_ready(), "tts_ready": tts_ready(), "chat_intent_budget_seconds": getattr(classifier, "interactive_timeout", None),
                "status": "ok" if redis_ok and qdrant["status"] == "ok" and ollama_ready and asr_ready else "degraded",
                "qdrant": qdrant, "redis": redis_ok, "ollama_model": settings.OLLAMA_MODEL,
                "ollama_model_ready": ollama_ready, "asr_configured": app.state.asr is not None,
                "asr_model_ready": asr_ready,
                "clinical_readiness": "not_certified", "note": "Les points Qdrant ne constituent pas une validation clinique."}
    return app

app = create_app()
