"""Transcription locale facultative, jamais de réponse médicale."""
from pathlib import Path
import tempfile
from threading import Lock

class LocalASR:
    def __init__(self, model_path: str):
        self.model_path = Path(model_path)
        self.model = None
        self.lock = Lock()

    def ready(self):
        from importlib.util import find_spec
        required = ("model.bin", "config.json", "tokenizer.json")
        return find_spec("faster_whisper") is not None and all(
            (self.model_path / name).is_file() and (self.model_path / name).stat().st_size > 0
            for name in required
        )

    def transcribe(self, audio: bytes):
        if not self.model_path.is_dir():
            raise RuntimeError("Modèle Whisper local absent")
        if not 0 < len(audio) <= 4 * 1024 * 1024:
            raise ValueError("Audio vide ou trop volumineux")
        # Une seule inférence simultanée sur CPU. Aucun fichier audio persistant.
        with self.lock, tempfile.TemporaryDirectory() as folder:
            if self.model is None:
                from faster_whisper import WhisperModel
                self.model = WhisperModel(str(self.model_path), device="cpu", compute_type="int8", local_files_only=True)
            path = Path(folder) / "audio"
            path.write_bytes(audio)
            segments, info = self.model.transcribe(str(path), beam_size=1, vad_filter=True,
                                                   condition_on_previous_text=False)
            if info.duration > 30:
                raise ValueError("Audio limité à 30 secondes")
            transcript = " ".join(s.text.strip() for s in segments).strip()
            return {"text": transcript[:1000], "language_detected": info.language,
                    "language_probability": info.language_probability, "confirm_required": True}
