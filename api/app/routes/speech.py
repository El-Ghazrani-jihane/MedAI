from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from starlette.concurrency import run_in_threadpool
from app.routes.sessions import access, session

router = APIRouter(prefix="/v1")

@router.post("/sessions/{session_id}/transcribe")
async def transcribe(session_id: str, request: Request, audio: UploadFile = File(...), token: str = Depends(access)):
    await run_in_threadpool(session, request, session_id, token)
    service = request.app.state.asr
    if service is None:
        raise HTTPException(503, "Transcription locale non configurée")
    try:
        if (audio.content_type or "").split(";")[0].strip().lower() not in ("audio/webm", "audio/wav", "audio/x-wav", "audio/ogg", "audio/mp4", "audio/mpeg"):
            raise HTTPException(415, "Format audio non pris en charge")
        content = await audio.read(4 * 1024 * 1024 + 1)
        if not 0 < len(content) <= 4 * 1024 * 1024:
            raise HTTPException(413, "Audio vide ou trop volumineux")
        return await run_in_threadpool(service.transcribe, content)
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(503, "Transcription indisponible ; utilisez le texte ou les boutons")
    finally:
        await audio.close()


@router.get("/sessions/{session_id}/audio")
def approved_audio(session_id: str, request: Request, revision: int | None = None, token: str = Depends(access)):
    """Audio préenregistré uniquement, signé avec la fiche et recontrôlé."""
    import hashlib
    from pathlib import Path
    from app.config import settings
    from app.guardrails.protocols import digest
    from fastapi.responses import Response
    s = session(request, session_id, token)
    if revision is not None:
        from app.routes.sessions import check_revision
        check_revision(s, revision)
    try:
        p = request.app.state.registry.find(s.scenario, s.victim, s.language, s.subject) if s.scenario_confirmed and s.mode == "guidance" and not s.pending_guidance else None
        if not p or not p.applicable(s) or digest(p) != s.protocol_digest or not s.step_id:
            raise ValueError()
        ref = p.step(s.step_id).audio[s.language]
        path = Path(settings.APPROVED_AUDIO_DIR) / ref.filename
        if path.stat().st_size > 5 * 1024 * 1024:
            raise ValueError()
        content = path.read_bytes()
        if hashlib.sha256(content).hexdigest() != ref.sha256:
            raise ValueError()
        media = {"wav": "audio/wav", "mp3": "audio/mpeg", "ogg": "audio/ogg"}[path.suffix[1:]]
        return Response(content, media_type=media, headers={"Cache-Control": "no-store"})
    except Exception:
        raise HTTPException(404, "Audio approuvé indisponible")


@router.get("/sessions/{session_id}/reply-audio")
def reply_audio(session_id: str, request: Request, revision: int, token: str = Depends(access)):
    """Voix locale des questions fixes ; aucun texte libre fourni par le client."""
    from app.agent.graph import public_view
    from app.routes.sessions import check_revision, verified_view
    from app.services.tts import synthesize
    from fastapi.responses import Response
    s = session(request, session_id, token)
    check_revision(s, revision)
    # Aucune consigne clinique synthétisée : seulement l'audio signé de /audio.
    if s.mode == "guidance":
        raise HTTPException(409, "Utiliser uniquement l’audio approuvé")
    try:
        content = synthesize(verified_view(request, s)["message"], s.language)
        return Response(content, media_type="audio/wav", headers={"Cache-Control":"no-store"})
    except Exception:
        raise HTTPException(503, "Voix locale indisponible")
