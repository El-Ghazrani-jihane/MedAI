"""Registre de fiches signées par un validateur de confiance.

Un statut JSON ne vaut jamais approbation. Les clés publiques sont provisionnées
hors du dépôt. Le code ne peut ni fabriquer ni signer une approbation.
"""
from __future__ import annotations
from pathlib import Path
from datetime import date
from typing import Literal
from uuid import UUID, uuid5, NAMESPACE_URL
import base64
import hashlib
import json
import re

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from pydantic import Field, model_validator
from app.schemas.agent import StrictModel, Scenario, Victim, Language, Answer, SessionState

ID = r"^[a-z0-9][a-z0-9_-]{0,79}$"
SHA = r"^[0-9a-f]{64}$"

class SourceRef(StrictModel):
    chunk_id: UUID
    source_sha256: str = Field(pattern=SHA)
    page: int = Field(ge=1)

class Choice(StrictModel):
    id: str = Field(pattern=ID)
    labels: dict[Language, str]
    next_step: str | None = Field(default=None, pattern=ID)
    @model_validator(mode="after")
    def labels_check(self):
        if not self.labels or any(not v.strip() or len(v) > 80 for v in self.labels.values()):
            raise ValueError("Libellés incomplets")
        return self

class AudioRef(StrictModel):
    filename: str = Field(pattern=r"^[a-zA-Z0-9_-]{1,100}\.(wav|mp3|ogg)$")
    sha256: str = Field(pattern=SHA)

class EntryConditions(StrictModel):
    consciousness: list[Answer] = Field(min_length=1, max_length=3)
    breathing_normal: list[Answer] = Field(min_length=1, max_length=3)

class Step(StrictModel):
    id: str = Field(pattern=ID)
    text: dict[Language, str]
    choices: list[Choice] = Field(max_length=8)
    sources: list[SourceRef] = Field(min_length=1, max_length=10)
    audio: dict[Language, AudioRef] = Field(default_factory=dict)
    metronome_bpm: int | None = Field(default=None, ge=1, le=240)
    @model_validator(mode="after")
    def check(self):
        if not self.text or any(not v.strip() or len(v) > 240 or len(v.split()) > 15 for v in self.text.values()):
            raise ValueError("Une consigne courte par langue, 15 mots max")
        if not set(self.audio).issubset(self.text):
            raise ValueError("Audio non associé à une langue de l'étape")
        if len({c.id for c in self.choices}) != len(self.choices):
            raise ValueError("Choix dupliqués")
        if any(set(c.labels) != set(self.text) for c in self.choices):
            raise ValueError("Les choix doivent être traduits dans les langues de l'étape")
        return self

class ProtocolContent(StrictModel):
    fiche_id: str = Field(pattern=ID)
    version: str = Field(pattern=ID)
    scenario: Scenario
    audience: Literal["grand_public", "grand_public_auto_secours"]
    victim_group: Literal["adulte", "enfant", "nourrisson"]
    reviewer: str = Field(min_length=3, max_length=120)
    reviewed_on: date
    valid_until: date
    entry_conditions: EntryConditions
    initial_step: str = Field(pattern=ID)
    steps: list[Step] = Field(min_length=1, max_length=80)
    @model_validator(mode="after")
    def check(self):
        lookup = {s.id: s for s in self.steps}
        if len(lookup) != len(self.steps) or self.initial_step not in lookup:
            raise ValueError("Étapes ou entrée invalides")
        if self.reviewed_on > date.today() or self.valid_until < date.today() or self.valid_until < self.reviewed_on:
            raise ValueError("Approbation hors période")
        languages = set(self.steps[0].text)
        for step in self.steps:
            if set(step.text) != languages or any(c.next_step is not None and c.next_step not in lookup for c in step.choices):
                raise ValueError("Langues ou transitions invalides")
        reached, todo = set(), [self.initial_step]
        while todo:
            n = todo.pop()
            if n in reached:
                continue
            reached.add(n)
            todo.extend(c.next_step for c in lookup[n].choices if c.next_step is not None)
        if reached != set(lookup):
            raise ValueError("Étapes inaccessibles")
        return self

class DraftProtocol(ProtocolContent):
    """Contrôle de forme d'une fiche non approuvée, incompatible avec le registre."""
    status: Literal["draft"]
    clinical_use: Literal[False]

class Protocol(ProtocolContent):
    status: Literal["validated"]
    clinical_use: Literal[True]

    def applicable(self, state: SessionState) -> bool:
        return (state.pending_subject is None and state.subject == ("self" if self.audience == "grand_public_auto_secours" else "other")
                and state.victim == self.victim_group and state.scenario == self.scenario
                and state.consciousness in self.entry_conditions.consciousness
                and state.breathing_normal in self.entry_conditions.breathing_normal)

    def step(self, step_id: str) -> Step:
        return next(s for s in self.steps if s.id == step_id)

class SignedProtocol(StrictModel):
    payload: Protocol
    key_id: str = Field(pattern=ID)
    signature: str = Field(min_length=1, max_length=128)

def canonical(payload: Protocol) -> bytes:
    return json.dumps(payload.model_dump(mode="json"), ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")

def digest(payload: Protocol) -> str:
    return hashlib.sha256(canonical(payload)).hexdigest()

def verify_file(path: Path, trusted_keys: Path) -> Protocol:
    if path.stat().st_size > 256_000:
        raise ValueError("Fiche trop volumineuse")
    envelope = SignedProtocol.model_validate_json(path.read_bytes())
    keys = json.loads(trusted_keys.read_text(encoding="utf-8"))
    key = keys[envelope.key_id]
    if key["reviewer"] != envelope.payload.reviewer:
        raise ValueError("Identité du validateur non autorisée")
    pub = Ed25519PublicKey.from_public_bytes(base64.b64decode(key["public_key"], validate=True))
    pub.verify(base64.b64decode(envelope.signature, validate=True), canonical(envelope.payload))
    return envelope.payload

def point_id(fiche_id: str, version: str) -> str:
    return str(uuid5(NAMESPACE_URL, f"medai:approved:{fiche_id}:{version}"))

def verify_sources(db, protocol: ProtocolContent) -> None:
    from app.services import qdrant_service as q
    refs = {str(r.chunk_id): r for step in protocol.steps for r in step.sources}
    # Si une référence apparaît plusieurs fois, chaque occurrence doit correspondre.
    hits = db.retrieve(q.KNOWLEDGE, list(refs), with_payload=True, with_vectors=False)
    by_id = {str(p.id): p.payload or {} for p in hits}
    for step in protocol.steps:
        for ref in step.sources:
            p = by_id.get(str(ref.chunk_id), {})
            if (p.get("status") != "unreviewed" or p.get("clinical_use") is not False
                    or p.get("source_sha256") != ref.source_sha256 or p.get("page") != ref.page):
                raise ValueError("Référence documentaire absente ou incohérente")

def exact_matches(db, scenario: Scenario, victim: Victim, audience="grand_public"):
    from app.services import qdrant_service as q
    if victim == "inconnu" or not db.collection_exists(q.PROTOCOLS):
        return []
    filters = q.models.Filter(must=[q.filter_keyword("scenario", scenario),
        q.filter_keyword("audience", audience), q.filter_keyword("victim_group", victim),
        q.filter_keyword("status", "validated"),
        q.models.FieldCondition(key="clinical_use", match=q.models.MatchValue(value=True))])
    hits, _ = db.scroll(q.PROTOCOLS, scroll_filter=filters, limit=2, with_payload=True, with_vectors=False)
    return hits

class Registry:
    def __init__(self, db, directory: Path, trusted_keys: Path):
        self.db, self.directory, self.trusted_keys = db, directory, trusted_keys

    def find(self, scenario: Scenario, victim: Victim, language: Language, subject="other") -> Protocol | None:
        if subject not in ("self","other"):
            return None
        audience = "grand_public_auto_secours" if subject == "self" else "grand_public"
        matches = exact_matches(self.db, scenario, victim, audience)
        if len(matches) != 1:
            return None
        hit = matches[0]
        p = hit.payload or {}
        fiche, version = p.get("fiche_id", ""), p.get("version", "")
        if not all(isinstance(x, str) and re.fullmatch(ID, x) for x in (fiche, version)):
            return None
        path = self.directory / f"{fiche}__{version}.json"
        try:
            protocol = verify_file(path, self.trusted_keys)
            if (protocol.fiche_id != fiche or protocol.version != version or str(hit.id) != point_id(fiche, version)
                or protocol.scenario != scenario or protocol.victim_group != victim or protocol.audience != audience
                or digest(protocol) != p.get("digest") or language not in protocol.steps[0].text):
                return None
            verify_sources(self.db, protocol)
            return protocol
        except Exception:
            return None

def check_publication(db, path: Path, directory: Path, trusted_keys: Path) -> Protocol:
    """Contrôle en lecture seule partagé par la prévalidation et la publication."""
    protocol = verify_file(path, trusted_keys)
    expected = directory / f"{protocol.fiche_id}__{protocol.version}.json"
    if path.resolve() != expected.resolve():
        raise ValueError("Placer la fiche signée sous son nom canonique dans approuvees/")
    verify_sources(db, protocol)
    pid = point_id(protocol.fiche_id, protocol.version)
    existing = exact_matches(db, protocol.scenario, protocol.victim_group, protocol.audience)
    if len(existing) > 1 or any(str(hit.id) != pid or (hit.payload or {}).get("digest") != digest(protocol) for hit in existing):
        raise ValueError("Une autre version active existe ; retrait supervisé nécessaire")
    return protocol


def publish(db, path: Path, directory: Path, trusted_keys: Path) -> str:
    """Publication explicite de métadonnées uniquement, jamais de texte ou vecteur simulé."""
    from app.services import qdrant_service as q
    protocol = check_publication(db, path, directory, trusted_keys)
    q.ensure_collection(db, q.PROTOCOLS)
    pid = point_id(protocol.fiche_id, protocol.version)
    db.upsert(q.PROTOCOLS, [q.models.PointStruct(id=pid, vector={}, payload={
        "fiche_id": protocol.fiche_id, "version": protocol.version, "scenario": protocol.scenario,
        "audience": protocol.audience, "victim_group": protocol.victim_group,
        "digest": digest(protocol), "status": "validated", "clinical_use": True})], wait=True)
    return pid
