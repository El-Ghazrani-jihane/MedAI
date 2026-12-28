"""Commandes reproductibles dans Docker, sans code Python injecté par PowerShell.

Les contrôles ne chargent aucune donnée de patient et n'approuvent aucun protocole.
Seule la commande explicite install-whisper accède au dépôt public des poids.
"""
import argparse
import io
import json
import os
from pathlib import Path
import time
import urllib.request
import wave


def wait_qdrant(url: str, *, attempts: int = 60, interval: float = 2.0) -> None:
    # Pas de proxy HTTP du poste hôte pour les connexions internes Docker.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for attempt in range(attempts):
        try:
            with opener.open(url.rstrip("/") + "/collections", timeout=3) as response:
                if response.status == 200:
                    print("Qdrant joignable sur le réseau Docker.", flush=True)
                    return
        except OSError:
            pass
        if attempt + 1 < attempts:
            time.sleep(interval)
    raise RuntimeError("Qdrant indisponible sur rag_network")


def require_files(path: Path, filenames: tuple[str, ...]) -> None:
    missing = [name for name in filenames
               if not (path / name).is_file() or (path / name).stat().st_size == 0]
    if missing:
        raise RuntimeError("Fichiers du modèle absents ou vides : " + ", ".join(missing))


def check_bge() -> None:
    path = Path(os.getenv("BGE_MODEL_PATH", "/models/bge-m3"))
    require_files(path, ("pytorch_model.bin", "sparse_linear.pt"))
    print("Fichiers BGE-M3 disponibles ; aucun téléchargement nécessaire.", flush=True)


def install_whisper() -> None:
    from huggingface_hub import snapshot_download

    path = Path(os.getenv("ASR_MODEL_PATH", "/models/whisper"))
    snapshot_download(repo_id="Systran/faster-whisper-small", local_dir=str(path))
    require_files(path, ("model.bin", "config.json", "tokenizer.json"))
    print("Fichiers Whisper small installés.", flush=True)


def silence_wav() -> bytes:
    """Une seconde de silence PCM, sans données de personne."""
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as writer:
        writer.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        writer.writeframes(bytes(32000))
    return buffer.getvalue()


def check_audio_decoder(decoder=None) -> dict:
    """Vérifie le vrai décodeur avant le chargement des poids Whisper."""
    import numpy as np
    if decoder is None:
        from faster_whisper.audio import decode_audio
        decoder = decode_audio
    audio = decoder(io.BytesIO(silence_wav()), sampling_rate=16000)
    if audio.ndim != 1 or audio.size != 16000 or not np.isfinite(audio).all():
        raise RuntimeError("Décodage audio invalide (PCM mono 16 kHz attendu)")
    result = {"audio_decoder": "ok", "samples": int(audio.size), "sampling_rate": 16000}
    print(json.dumps(result), flush=True)
    return result


def check_asr(asr=None) -> dict:
    if asr is None:
        from app.config import settings
        from app.services.asr import LocalASR

        if not settings.ASR_ENABLED:
            raise RuntimeError("ASR_ENABLED doit être activé")
        asr = LocalASR(settings.ASR_MODEL_PATH)
    if not asr.ready():
        raise RuntimeError("Modèle ou module Whisper indisponible")
    result = asr.transcribe(silence_wav())
    if not isinstance(result.get("text"), str) or result.get("confirm_required") is not True:
        raise RuntimeError("Contrat ASR non respecté")
    # Le silence ne mesure ni la précision, ni les performances en darija.
    print(json.dumps({"asr": "ok", "test": "synthetic_silence",
                      "confirm_required": True}), flush=True)
    return result


def check_accounts_db(engine=None) -> None:
    """Vérification SQL réelle avec des données fictives supprimées en finally."""
    from uuid import uuid4
    from secrets import token_urlsafe
    from sqlalchemy import delete
    from app.services.accounts import AccountStore, users, tokens, conversations, messages, report_downloads, saved_reports, conversation_titles
    from app.schemas.agent import SessionState
    from app.agent.graph import now, public_view
    if engine is None:
        from app.database import engine
    store = AccountStore(engine)
    owners = []
    try:
        password = token_urlsafe(24)
        owner = store.register(f"test-{uuid4()}@example.invalid", password)
        owners.append(owner["id"])
        other = store.register(f"test-{uuid4()}@example.invalid", password)
        owners.append(other["id"])
        auth = store.issue(store.login(owner["email"], password))
        if store.identify(auth) != owner:
            raise RuntimeError("Authentification de test invalide")
        state = SessionState(id=str(uuid4()), language="fr", created_at=now(), history_owner=owner["id"])
        store.archive_start(owner["id"], state, public_view(state))
        state.revision = 1
        if not store.archive_turn(state, "Simulation non clinique", public_view(state)):
            raise RuntimeError("Archivage de test indisponible")
        archive = AccountStore(engine).detail(owner["id"], state.id)
        if len(archive["messages"]) != 3 or store.detail(other["id"], state.id) is not None:
            raise RuntimeError("Historique privé ou persistance non conforme")
        filename = f"MedAI-bilan-20000101-000000-{uuid4().hex[:12]}.pdf"
        report = store.record_report_download(owner["id"], filename)
        if AccountStore(engine).list_report_downloads(owner["id"], 50, 0)["items"] != [report] or store.list_report_downloads(other["id"], 50, 0)["items"]:
            raise RuntimeError("Historique des bilans non conforme")
        if store.remove_report_download(other["id"], report["id"]) or not store.remove_report_download(owner["id"], report["id"]):
            raise RuntimeError("Isolation des bilans non conforme")
        store.revoke(auth)
        if store.identify(auth) is not None:
            raise RuntimeError("Jeton non révoqué")
        if not store.remove(owner["id"], state.id):
            raise RuntimeError("Suppression de test indisponible")
    finally:
        # Ne vise que les identifiants aléatoires créés par cette sonde.
        if owners:
            with engine.begin() as conn:
                ids = conn.execute(conversations.select().where(conversations.c.owner_id.in_(owners))).mappings().all()
                if ids:
                    conn.execute(delete(messages).where(messages.c.conversation_id.in_([row["id"] for row in ids])))
                    conn.execute(delete(conversation_titles).where(conversation_titles.c.conversation_id.in_([row["id"] for row in ids])))
                conn.execute(delete(conversations).where(conversations.c.owner_id.in_(owners)))
                conn.execute(delete(report_downloads).where(report_downloads.c.owner_id.in_(owners)))
                conn.execute(delete(saved_reports).where(saved_reports.c.owner_id.in_(owners)))
                conn.execute(delete(tokens).where(tokens.c.owner_id.in_(owners)))
                conn.execute(delete(users).where(users.c.id.in_(owners)))
    print(json.dumps({"accounts": "ok", "history": "ok", "report_history": "ok", "owner_isolation": "ok", "test_data_removed": True}), flush=True)


def check_accounts_http(base="http://frontend") -> None:
    """Test HTTP du proxy, sans cookies, avec nettoyage de nos seules données fictives."""
    from uuid import uuid4
    from secrets import token_urlsafe
    import httpx
    from sqlalchemy import delete, select
    from app.database import engine
    from app.services.accounts import users, tokens, conversations, messages, report_downloads, saved_reports, conversation_titles
    email = f"test-{uuid4()}@example.invalid"
    credentials = {"email": email, "password": token_urlsafe(24)}
    action = {"X-MedAI-Action": "1"}
    session_id = None
    session_headers = {}
    with httpx.Client(base_url=base, timeout=20, trust_env=False) as client:
        def call(method, path, headers=None, **kwargs):
            client.cookies.clear()
            result = client.request(method, "/v1"+path, headers={**action, **(headers or {})}, **kwargs)
            result.raise_for_status()
            return result.json() if result.status_code != 204 else None
        try:
            registered = call("POST", "/accounts/register", json=credentials)
            auth = {"Authorization": "Bearer "+registered["account_token"]}
            if call("GET", "/accounts/me", auth)["email"] != email:
                raise RuntimeError("Compte HTTP non reconnu")
            state = call("POST", "/sessions", auth, json={"language":"fr","save_history":True})
            session_id = state["session_id"]
            session_headers = {"Authorization": "Bearer "+state["token"]}
            state = call("POST", f"/sessions/{session_id}/messages", session_headers,
                         json={"kind":"text","value":"Bonjour","revision":state["revision"]})
            if not state.get("history_saved"):
                raise RuntimeError("Conversation non archivée")
            client.cookies.clear()
            pdf = client.post("/v1/reports/export",headers={**action,**auth},
                              json={"session_id":session_id,"session_token":session_headers["Authorization"][7:],"revision":state["revision"]})
            pdf.raise_for_status()
            report_id=pdf.headers.get("X-MedAI-Report-Id")
            if not pdf.content.startswith(b"%PDF-") or pdf.headers.get("X-MedAI-Archive")!="saved" or not report_id:
                raise RuntimeError("Export PDF privé non conforme")
            report=call("GET","/reports/history",auth)["items"][0]
            if report["id"]!=report_id or not report["available"]:
                raise RuntimeError("Copie PDF absente")
            call("POST", "/accounts/logout", auth)
            client.cookies.clear()
            if client.get("/v1/accounts/me", headers=auth).status_code != 401:
                raise RuntimeError("Jeton non révoqué")
            logged = call("POST", "/accounts/login", json=credentials)
            auth2 = {"Authorization": "Bearer "+logged["account_token"]}
            history = call("GET", "/history", auth2)
            detail = call("GET", f"/history/{session_id}", auth2)
            if not any(item["id"] == session_id for item in history) or len(detail["messages"]) < 3:
                raise RuntimeError("Historique absent après reconnexion")
            if call("GET", "/reports/history", auth2)["items"] != [report]:
                raise RuntimeError("Bilan absent après reconnexion")
            client.cookies.clear()
            reopened = client.get("/v1/reports/history/"+report["id"]+"/pdf", headers=auth2)
            reopened.raise_for_status()
            if reopened.content!=pdf.content:
                raise RuntimeError("PDF récupéré différent de l'original")
            call("DELETE", "/reports/history/"+report["id"], auth2)
            call("DELETE", f"/history/{session_id}", auth2)
            call("POST", "/accounts/logout", auth2)
        finally:
            try:
                if session_id:
                    call("DELETE", f"/sessions/{session_id}", session_headers)
            finally:
                with engine.begin() as conn:
                    owner = conn.execute(select(users.c.id).where(users.c.email == email)).scalar_one_or_none()
                    if owner:
                        ids = list(conn.execute(select(conversations.c.id).where(conversations.c.owner_id == owner)).scalars())
                        if ids:
                            conn.execute(delete(messages).where(messages.c.conversation_id.in_(ids)))
                            conn.execute(delete(conversation_titles).where(conversation_titles.c.conversation_id.in_(ids)))
                        conn.execute(delete(conversations).where(conversations.c.owner_id == owner))
                        conn.execute(delete(report_downloads).where(report_downloads.c.owner_id == owner))
                        conn.execute(delete(saved_reports).where(saved_reports.c.owner_id == owner))
                        conn.execute(delete(tokens).where(tokens.c.owner_id == owner))
                        conn.execute(delete(users).where(users.c.id == owner))
    print(json.dumps({"http_auth":"ok","cookie_required":False,"history_after_relogin":"ok","report_history_after_relogin":"ok","test_data_removed":True}), flush=True)


def check_ollama() -> None:
    """Sonde du moteur complet, distincte du délai court du chatbot."""
    from app.config import settings
    from app.services.classifier import Classifier
    classifier = Classifier(settings.OLLAMA_BASE_URL, settings.OLLAMA_MODEL,
                            settings.OLLAMA_TIMEOUT_SECONDS, settings.CHAT_INTENT_TIMEOUT_SECONDS)
    before = time.perf_counter()
    _, method = classifier.classify("Simulation technique sans situation decrite")
    if method != "ollama":
        raise RuntimeError("Ollama n'a pas fourni de classification structurée : " + method)
    print(json.dumps({"ollama": "ok", "diagnostic_ms": round((time.perf_counter()-before)*1000),
                      "chat_intent_budget_seconds": classifier.interactive_timeout}), flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("wait-qdrant", "check-bge", "install-whisper", "check-audio-decoder", "check-asr", "check-accounts-db", "check-accounts-http", "check-ollama"))
    args = parser.parse_args()
    if args.command == "wait-qdrant":
        wait_qdrant(os.getenv("QDRANT_URL", "http://qdrant-rag:6333"))
    elif args.command == "check-bge":
        check_bge()
    elif args.command == "install-whisper":
        install_whisper()
    elif args.command == "check-audio-decoder":
        check_audio_decoder()
    elif args.command == "check-asr":
        check_asr()
    elif args.command == "check-accounts-db":
        check_accounts_db()
    elif args.command == "check-accounts-http":
        check_accounts_http()
    elif args.command == "check-ollama":
        check_ollama()


if __name__ == "__main__":
    main()
