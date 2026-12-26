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


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("wait-qdrant", "check-bge", "install-whisper", "check-audio-decoder", "check-asr"))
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


if __name__ == "__main__":
    main()
