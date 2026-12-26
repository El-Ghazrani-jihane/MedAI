"""Synthèse locale de phrases déterministes non cliniques."""
import shutil
import subprocess

def ready():
    return shutil.which("espeak-ng") is not None

def synthesize(text, language):
    if not ready() or not text or len(text) > 1400:
        raise ValueError("TTS indisponible")
    voice = "fr" if language == "fr" else "ar"
    result = subprocess.run(["espeak-ng", "-v", voice, "-s", "132", "-p", "47", "-g", "3", "--stdout", "--stdin"],
                            input=text.encode("utf-8"), capture_output=True, check=True, timeout=8)
    if not result.stdout.startswith(b"RIFF") or len(result.stdout) > 4*1024*1024:
        raise ValueError("Audio invalide")
    return result.stdout
