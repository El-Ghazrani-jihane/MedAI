"""Checks for cross-platform Docker startup diagnostics (no real model downloads)."""
import io
import os
from pathlib import Path
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch
import wave

from app.diagnostics import check_asr, check_bge, require_files, silence_wav, wait_qdrant


class DiagnosticsTests(unittest.TestCase):
    def test_wait_qdrant_retries_http_then_succeeds(self):
        seen = []
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                seen.append(self.path)
                self.send_response(503 if len(seen) == 1 else 200)
                self.end_headers()
            def log_message(self, *args):
                pass
        with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                wait_qdrant(f"http://127.0.0.1:{server.server_port}", attempts=3, interval=0)
            finally:
                server.shutdown()
                thread.join()
        self.assertEqual(seen, ["/collections", "/collections"])

    def test_missing_and_empty_models_are_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            (path / "pytorch_model.bin").write_bytes(b"")
            with self.assertRaises(RuntimeError):
                require_files(path, ("pytorch_model.bin", "sparse_linear.pt"))
            for name in ("pytorch_model.bin", "sparse_linear.pt"):
                (path / name).write_bytes(b"fixture")
            with patch.dict(os.environ, {"BGE_MODEL_PATH": folder}):
                check_bge()

    def test_asr_check_uses_valid_synthetic_audio(self):
        class FakeASR:
            def ready(self):
                return True
            def transcribe(self, audio):
                with wave.open(io.BytesIO(audio), "rb") as reader:
                    assert (reader.getnchannels(), reader.getsampwidth(), reader.getframerate(), reader.getnframes()) == (1, 2, 16000, 16000)
                    assert reader.readframes(16000) == bytes(32000)
                return {"text": "", "confirm_required": True}
        self.assertEqual(check_asr(FakeASR())["text"], "")
        self.assertTrue(silence_wav().startswith(b"RIFF"))


if __name__ == "__main__":
    unittest.main()
