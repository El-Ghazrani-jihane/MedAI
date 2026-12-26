from uuid import uuid4, UUID
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Header, Request
from app.schemas.agent import StartSession, Turn, SessionState, Position, Observations
from app.agent.graph import now, public_view, reset_guidance
from app.services.session_store import SessionMissing, RevisionConflict
from app.services.bilan_service import bilan
from app.services.classifier import redact, SCENARIOS

router = APIRouter(prefix="/v1")

def metric(tasks, event):
    from app.config import settings
    if settings.METRICS_ENABLED:
        def safe_record():
            try:
                from app.services.metrics import record
                record(event)
            except Exception:
                # Un compteur indisponible ne doit jamais bloquer le chemin secours.
                pass
        tasks.add_task(safe_record)


def access(authorization: str | None = Header(default=None)):
    if not authorization or not authorization.startswith("Bearer ") or not 40 <= len(authorization[7:]) <= 64:
        raise HTTPException(401, "Jeton de session requis")
    return authorization[7:]

def session(request, session_id, token):
    try:
        session_id = str(UUID(session_id))
    except ValueError:
        raise HTTPException(404, "Session absente ou expirée")
    try:
        return request.app.state.store.load(str(session_id), token)
    except SessionMissing:
        raise HTTPException(404, "Session absente ou expirée")
    except Exception:
        raise HTTPException(503, "Session indisponible ; contactez les secours")

def save(request, state, token, expected):
    try:
        request.app.state.store.save(state, token, expected)
    except RevisionConflict:
        raise HTTPException(409, "Session modifiée ; actualisez avant de réessayer")
    except SessionMissing:
        raise HTTPException(404, "Session expirée")
    except Exception:
        raise HTTPException(503, "Session indisponible ; contactez les secours")

def check_revision(s, revision):
    if s.revision != revision:
        raise HTTPException(409, "Révision périmée")

@router.post("/sessions", status_code=201)
def start(body: StartSession, request: Request, tasks: BackgroundTasks):
    s = SessionState(id=str(uuid4()), created_at=now(), language=body.language)
    try:
        token = request.app.state.store.create(s)
    except Exception:
        raise HTTPException(503, "Session indisponible ; contactez les secours")
    metric(tasks, "opened")
    return {**public_view(s), "token": token}

@router.get("/sessions/{session_id}")
def get(session_id: str, request: Request, token: str = Depends(access)):
    s = session(request, session_id, token)
    # Reverify approved content on every retrieval, without advancing the graph.
    protocol = None
    if s.mode == "guidance" and s.scenario_confirmed:
        from app.guardrails.protocols import digest
        try:
            candidate = request.app.state.registry.find(s.scenario, s.victim, s.language)
            if candidate and candidate.applicable(s) and digest(candidate) == s.protocol_digest:
                protocol = candidate
        except Exception:
            pass
    return public_view(s, protocol)

@router.post("/sessions/{session_id}/messages")
def message(session_id: str, body: Turn, request: Request, tasks: BackgroundTasks, token: str = Depends(access)):
    s = session(request, session_id, token)
    check_revision(s, body.revision)
    if body.kind == "scenario" and body.value not in SCENARIOS:
        raise HTTPException(422, "Scénario interdit")
    result = request.app.state.graph.invoke({"session": s, "turn": body})
    save(request, result["session"], token, body.revision)
    metric(tasks, result["session"].mode)
    return result["response"]

@router.post("/sessions/{session_id}/position")
def location(session_id: str, body: Position, request: Request, token: str = Depends(access)):
    s = session(request, session_id, token)
    check_revision(s, body.revision)
    s.location = body.model_dump(exclude={"revision"})
    s.revision += 1
    save(request, s, token, body.revision)
    return {"revision": s.revision, "location": s.location}

@router.post("/sessions/{session_id}/observations")
def observe(session_id: str, body: Observations, request: Request, token: str = Depends(access)):
    s = session(request, session_id, token)
    check_revision(s, body.revision)
    if s.victim != body.victim or s.consciousness != body.consciousness or s.breathing_normal != body.breathing_normal:
        # Toute modification du bilan impose une nouvelle sélection explicite.
        reset_guidance(s)
        s.scenario_confirmed = False
    s.victim, s.consciousness, s.breathing_normal = body.victim, body.consciousness, body.breathing_normal
    s.reported_fields = ["victim", "consciousness", "breathing_normal"]
    s.circumstances = redact(body.circumstances)
    s.revision += 1
    save(request, s, token, body.revision)
    return {"revision": s.revision, "victim": s.victim, "mode": s.mode}

@router.get("/sessions/{session_id}/bilan")
def get_bilan(session_id: str, request: Request, token: str = Depends(access)):
    return bilan(session(request, session_id, token))

@router.delete("/sessions/{session_id}", status_code=204)
def close(session_id: str, request: Request, token: str = Depends(access)):
    session(request, session_id, token)
    try:
        request.app.state.store.delete(session_id, token)
    except (RevisionConflict, SessionMissing):
        raise HTTPException(409, "Session modifiée")
