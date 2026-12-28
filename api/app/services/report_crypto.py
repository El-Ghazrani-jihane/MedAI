"""Chiffrement authentifié des copies PDF locales, clé hors PostgreSQL."""
import os
from pathlib import Path
import tempfile
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

def load_key(path, *, create=False):
    path=Path(path)
    if not path.exists() and create:
        path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
        # Le lien atomique évite un fichier partiellement écrit ou l'écrasement
        # de la clé en cas de création simultanée par deux processus.
        with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
            temporary=Path(f.name)
            f.write(os.urandom(32)); f.flush(); os.fsync(f.fileno())
        try:
            try: os.link(temporary,path)
            except FileExistsError: pass
        finally:
            temporary.unlink(missing_ok=True)
    data=path.read_bytes()
    if len(data)!=32:
        raise ValueError("Clé de chiffrement des bilans invalide")
    return data

def aad(owner, identifier, filename):
    return ("MedAI-report-v1\0"+owner+"\0"+identifier+"\0"+filename).encode("utf-8")

def encrypt_pdf(key, content, owner, identifier, filename):
    nonce=os.urandom(12)
    return nonce+AESGCM(key).encrypt(nonce,content,aad(owner,identifier,filename))

def decrypt_pdf(key, encrypted, owner, identifier, filename):
    return AESGCM(key).decrypt(encrypted[:12],encrypted[12:],aad(owner,identifier,filename))
