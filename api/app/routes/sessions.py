from uuid import uuid4, UUID
from time import perf_counter
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Header, Request
from app.schemas.agent import StartSession, Turn, SessionState, Position, Observations
from app.agent.graph import now, public_view, reset_guidance, question_text, relevant_fields
from app.services.session_store import SessionMissing, RevisionConflict
from app.services.bilan_service import bilan
from app.services.conversation_titles import FALLBACK, session_title, pdf_filename
from app.services.report_response import pdf_response
from pydantic import BaseModel, ConfigDict, Field
from app.services.classifier import redact, SCENARIOS
from app.routes.accounts import account, require_action, account_token
from app.services.accounts import token_hash
from app.templates.messages import LABELS, OBS_LABELS, SUBJECT_LABELS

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
    s = SessionState(id=str(uuid4()), created_at=now(), language=body.language, conversation_title=FALLBACK[body.language])
    if body.save_history:
        require_action(request)
        s.history_owner = account(request)["id"]
        s.history_token_digest = token_hash(account_token(request))
    try:
        token = request.app.state.store.create(s)
    except Exception:
        raise HTTPException(503, "Session indisponible ; contactez les secours")
    metric(tasks, "opened")
    view = public_view(s)
    saved = False
    if s.history_owner:
        try:
            request.app.state.accounts.archive_start(s.history_owner, s, view)
            saved = True
        except Exception:
            pass  # L'assistance ne dépend pas de la persistance.
    return {**view, "token": token, "history_saved": saved}

def verified_view(request, s):
    # Reverify approved content on every retrieval, without advancing the graph.
    protocol = None
    if s.mode in ("guidance", "blocked") and s.scenario_confirmed:
        from app.guardrails.protocols import digest
        try:
            candidate = request.app.state.registry.find(s.scenario, s.victim, s.language, s.subject)
            if candidate and candidate.applicable(s) and (s.mode == "blocked" or digest(candidate) == s.protocol_digest):
                protocol = candidate
        except Exception:
            pass
    return public_view(s, protocol)

@router.get("/sessions/{session_id}")
def get(session_id: str, request: Request, token: str = Depends(access)):
    return verified_view(request, session(request, session_id, token))

@router.post("/sessions/{session_id}/messages")
def message(session_id: str, body: Turn, request: Request, tasks: BackgroundTasks, token: str = Depends(access)):
    started = perf_counter()
    s = session(request, session_id, token)
    check_revision(s, body.revision)
    if body.kind == "scenario" and body.value not in SCENARIOS:
        raise HTTPException(422, "Scénario interdit")
    result = request.app.state.graph.invoke({"session": s, "turn": body})
    result["session"].conversation_title = session_title(s, result["session"], body.value if body.kind == "text" and s.mode != "guidance" else "")
    save(request, result["session"], token, body.revision)
    metric(tasks, result["session"].mode)
    view = result["response"]
    if s.history_owner:
        value = body.value
        if body.kind == "scenario":
            value = LABELS[s.language][SCENARIOS.index(value)]
        elif body.kind == "subject":
            value = SUBJECT_LABELS[s.language][body.value]
        elif body.kind not in ("text", "answer"):
            value = {"call_confirm":"[Appel déclaré]", "repeat":"[Répéter]"}.get(body.kind, body.kind)
        try:
            view["history_saved"] = bool(s.history_token_digest) and request.app.state.accounts.archive_turn(result["session"], value, view,
                clinical=body.kind == "answer" or s.mode == "guidance")
        except Exception:
            view["history_saved"] = False
    view["conversation_title"] = result["session"].conversation_title
    view["response_ms"] = round((perf_counter() - started) * 1000)
    return view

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
    if s.subject == "self" and body.victim == "nourrisson":
        raise HTTPException(422, "Catégorie incompatible avec une auto-déclaration")
    s.victim, s.consciousness, s.breathing_normal = body.victim, body.consciousness if s.subject == "other" else "inconnu", body.breathing_normal
    s.reported_fields = list(relevant_fields(s))
    s.unanswered_fields = []
    s.triage_retries = 0
    s.pending_observation = None
    previous = s.model_copy(deep=True)
    s.circumstances = redact(body.circumstances)
    s.conversation_title = session_title(previous,s,body.circumstances)
    s.revision += 1
    save(request, s, token, body.revision)
    view = verified_view(request, s)
    if s.history_owner:
        # Ne conserver ni la localisation, ni les circonstances du formulaire.
        summary = " / ".join(question_text(s,key) + " " + OBS_LABELS[s.language][getattr(s,key)]
                            for key in relevant_fields(s))
        try:
            view["history_saved"] = bool(s.history_token_digest) and request.app.state.accounts.archive_turn(s, summary, view)
        except Exception:
            view["history_saved"] = False
    return view

@router.get("/sessions/{session_id}/bilan")
def get_bilan(session_id: str, request: Request, token: str = Depends(access)):
    return bilan(session(request, session_id, token))

def render_current_report(s):
    from app.services.bilan_pdf import render_bilan
    title = s.conversation_title or session_title(s,s)
    return pdf_filename(title), render_bilan(bilan(s),s.language)

@router.get("/sessions/{session_id}/bilan/pdf")
def get_bilan_pdf(session_id: str, request: Request, revision: int, token: str = Depends(access)):
    s = session(request, session_id, token)
    check_revision(s, revision)
    filename, content = render_current_report(s)
    return pdf_response(filename,content)

class ReportExport(BaseModel):
    model_config = ConfigDict(extra="forbid")
    session_id: UUID
    session_token: str = Field(min_length=40,max_length=64)
    revision: int = Field(ge=0)

@router.post("/reports/export")
def export_report(body: ReportExport, request: Request):
    require_action(request)
    owner = account(request)
    s = session(request,str(body.session_id),body.session_token)
    check_revision(s,body.revision)
    filename, content = render_current_report(s)
    try:
        saved = request.app.state.accounts.save_report_pdf(owner["id"],filename,content)
    except Exception:
        # Un échec de persistance ne bloque jamais le téléchargement du bilan.
        return pdf_response(filename,content,archive="failed")
    return pdf_response(filename,content,archive="saved",report_id=saved["id"])

@router.delete("/sessions/{session_id}", status_code=204)
def close(session_id: str, request: Request, token: str = Depends(access)):
    session(request, session_id, token)
    try:
        request.app.state.store.delete(session_id, token)
    except (RevisionConflict, SessionMissing):
        raise HTTPException(409, "Session modifiée")
