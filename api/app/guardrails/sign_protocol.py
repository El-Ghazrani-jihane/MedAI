"""Outil hors ligne pour un expert habilité, pas un mécanisme de validation clinique."""
import argparse
import base64
import json
from pathlib import Path
from getpass import getpass
from cryptography.hazmat.primitives.serialization import load_pem_private_key
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from app.guardrails.protocols import Protocol, SignedProtocol, canonical, verify_file

def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("payload", type=Path, help="Fiche renseignée et relue par l'expert")
    parser.add_argument("--private-key", required=True, type=Path)
    parser.add_argument("--trusted-keys", required=True, type=Path)
    parser.add_argument("--key-id", required=True)
    parser.add_argument("--output-directory", required=True, type=Path)
    parser.add_argument("--attest-reviewed", required=True, action="store_true")
    args = parser.parse_args()
    protocol = Protocol.model_validate_json(args.payload.read_bytes())
    password = getpass("Mot de passe de la clé privée (vide si non chiffrée) : ")
    key = load_pem_private_key(args.private_key.read_bytes(), password=password.encode() if password else None)
    if not isinstance(key, Ed25519PrivateKey):
        raise ValueError("Clé Ed25519 requise")
    envelope = SignedProtocol(payload=protocol, key_id=args.key_id,
        signature=base64.b64encode(key.sign(canonical(protocol))).decode())
    args.output_directory.mkdir(parents=True, exist_ok=True)
    path = args.output_directory / f"{protocol.fiche_id}__{protocol.version}.json"
    # Pas de modification silencieuse des révisions signées.
    with path.open("x", encoding="utf-8") as stream:
        stream.write(envelope.model_dump_json(indent=2))
    try:
        verify_file(path, args.trusted_keys)
    except Exception:
        path.unlink()
        raise
    print("Signature vérifiée. La responsabilité clinique reste celle du validateur autorisé.")

if __name__ == "__main__":
    run()
