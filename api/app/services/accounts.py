"""Comptes et archives locales. Aucun dialogue invité ni instruction clinique archivée."""
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import secrets
from threading import Lock
from uuid import uuid4

from sqlalchemy import (Column, DateTime, ForeignKey, Integer, MetaData, String, Table,
                        Text, UniqueConstraint, delete, insert, select, update)
from sqlalchemy.exc import IntegrityError

from app.services.classifier import redact
from app.templates.messages import LABELS
from app.services.classifier import SCENARIOS

metadata = MetaData()
users = Table("medai_accounts", metadata,
              Column("id", String(36), primary_key=True),
              Column("email", String(254), unique=True, nullable=False),
              Column("password_hash", String(200), nullable=False))
tokens = Table("medai_account_tokens", metadata,
               Column("digest", String(64), primary_key=True),
               Column("owner_id", ForeignKey("medai_accounts.id", ondelete="CASCADE"), nullable=False, index=True),
               Column("expires_at", DateTime(timezone=True), nullable=False))
conversations = Table("medai_conversations", metadata,
                      Column("id", String(36), primary_key=True),
                      Column("owner_id", ForeignKey("medai_accounts.id", ondelete="CASCADE"), nullable=False, index=True),
                      Column("language", String(8), nullable=False),
                      Column("scenario", String(32)),
                      Column("created_at", DateTime(timezone=True), nullable=False),
                      Column("updated_at", DateTime(timezone=True), nullable=False))
messages = Table("medai_conversation_messages", metadata,
                 Column("conversation_id", ForeignKey("medai_conversations.id", ondelete="CASCADE"), primary_key=True),
                 Column("sequence", Integer, primary_key=True),
                 Column("role", String(12), nullable=False),
                 Column("content", Text, nullable=False))

# Uniquement les événements de téléchargement, jamais les PDF ni leur contenu.
report_downloads = Table("medai_report_downloads", metadata,
                         Column("id", String(36), primary_key=True),
                         Column("owner_id", ForeignKey("medai_accounts.id", ondelete="CASCADE"), nullable=False, index=True),
                         Column("filename", String(80), nullable=False),
                         Column("downloaded_at", DateTime(timezone=True), nullable=False),
                         UniqueConstraint("owner_id", "filename", name="uq_medai_report_download"))

AUTH_HOURS = 24
ARCHIVE_LIMIT = 200
# Les mots de passe sont hachés avec un sel propre à chaque compte, jamais stockés en clair.
def password_hash(password, salt=None):
    salt = salt or secrets.token_bytes(16)
    result = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**15, r=8, p=3, maxmem=64*1024*1024)
    return salt.hex() + ":" + result.hex()

def password_matches(password, stored):
    try:
        salt, _ = stored.split(":")
        return hmac.compare_digest(password_hash(password, bytes.fromhex(salt)), stored)
    except (ValueError, TypeError):
        return False

def token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()

def utcnow():
    return datetime.now(timezone.utc)

class DuplicateAccount(Exception): pass
class InvalidCredentials(Exception): pass

class AccountStore:
    def __init__(self, engine):
        self.engine = engine
        self._initialized = False
        self._lock = Lock()

    def ensure(self):
        if not self._initialized:
            with self._lock:
                if not self._initialized:
                    metadata.create_all(self.engine)
                    self._initialized = True

    def register(self, email, password):
        self.ensure()
        owner = {"id": str(uuid4()), "email": email}
        try:
            with self.engine.begin() as conn:
                conn.execute(insert(users).values(**owner, password_hash=password_hash(password)))
        except IntegrityError as exc:
            raise DuplicateAccount() from exc
        return owner

    def login(self, email, password):
        self.ensure()
        with self.engine.connect() as conn:
            row = conn.execute(select(users).where(users.c.email == email)).mappings().first()
        # Même travail scrypt pour un compte inexistant.
        stored = row["password_hash"] if row else "00"*16 + ":" + "00"*64
        if not password_matches(password, stored) or not row:
            raise InvalidCredentials()
        return {"id": row["id"], "email": row["email"]}

    def issue(self, owner):
        self.ensure()
        token = secrets.token_urlsafe(32)
        with self.engine.begin() as conn:
            conn.execute(delete(tokens).where(tokens.c.expires_at <= utcnow()))
            conn.execute(insert(tokens).values(digest=token_hash(token), owner_id=owner["id"],
                                                expires_at=utcnow()+timedelta(hours=AUTH_HOURS)))
        return token

    def identify(self, token):
        if not token or len(token) != 43:
            return None
        self.ensure()
        with self.engine.connect() as conn:
            row = conn.execute(select(users.c.id, users.c.email).join(tokens, users.c.id == tokens.c.owner_id)
                               .where(tokens.c.digest == token_hash(token), tokens.c.expires_at > utcnow())).mappings().first()
        return dict(row) if row else None

    def revoke(self, token):
        if token and len(token) == 43:
            self.ensure()
            with self.engine.begin() as conn:
                conn.execute(delete(tokens).where(tokens.c.digest == token_hash(token)))

    def archive_start(self, owner_id, state, view):
        self.ensure()
        now = utcnow()
        with self.engine.begin() as conn:
            conn.execute(insert(conversations).values(id=state.id, owner_id=owner_id, language=state.language,
                                                       created_at=now, updated_at=now))
            conn.execute(insert(messages).values(conversation_id=state.id, sequence=0, role="assistant",
                                                  content=view["message"]))

    def archive_turn(self, state, user_message, view, clinical=False):
        # Les consignes approuvées restent uniquement dans la session active.
        # L'archive ne peut donc jamais être relue comme un protocole d'urgence.
        if state.revision > ARCHIVE_LIMIT:
            return False
        self.ensure()
        placeholder = {"fr":"[Étape clinique non archivée]", "ar":"[خطوة طبية غير محفوظة]", "darija":"[مرحلة طبية ما تسجلاتش]"}[state.language]
        with self.engine.begin() as conn:
            # Le jeton du compte qui a ouvert la session doit rester valide.
            # Une déconnexion arrête l'archivage même si la session secours continue.
            if state.history_token_digest:
                active = conn.execute(select(tokens.c.digest).where(
                    tokens.c.digest == state.history_token_digest,
                    tokens.c.owner_id == state.history_owner,
                    tokens.c.expires_at > utcnow())).scalar_one_or_none()
                if not active:
                    return False
            changed = conn.execute(update(conversations).where(conversations.c.id == state.id,
                conversations.c.owner_id == state.history_owner).values(updated_at=utcnow(), scenario=state.scenario))
            if not changed.rowcount:
                return False  # Une archive supprimée ne doit pas réapparaître.
            base = 2 * state.revision - 1
            conn.execute(insert(messages), [
                {"conversation_id":state.id,"sequence":base,"role":"user","content":placeholder if clinical else redact(user_message)[:1000]},
                {"conversation_id":state.id,"sequence":base+1,"role":"assistant","content":placeholder if view.get("protocol") else redact(view["message"])},
            ])
        return True

    def list(self, owner):
        self.ensure()
        with self.engine.connect() as conn:
            rows = conn.execute(select(conversations).where(conversations.c.owner_id == owner)
                                .order_by(conversations.c.updated_at.desc()).limit(100)).mappings().all()
        return [self._summary(row) for row in rows]

    @staticmethod
    def _summary(row):
        scenario = row["scenario"]
        title = LABELS[row["language"]][SCENARIOS.index(scenario)] if scenario in SCENARIOS else {"fr":"Conversation MedAI","ar":"محادثة MedAI","darija":"محادثة MedAI"}[row["language"]]
        return {"id":row["id"], "title":title,"language":row["language"],
                "created_at":row["created_at"].isoformat(),"updated_at":row["updated_at"].isoformat()}

    def detail(self, owner, sid):
        self.ensure()
        with self.engine.connect() as conn:
            row = conn.execute(select(conversations).where(conversations.c.owner_id == owner,
                                                           conversations.c.id == sid)).mappings().first()
            if not row:
                return None
            turns = conn.execute(select(messages.c.role, messages.c.content, messages.c.sequence)
                                 .where(messages.c.conversation_id == sid).order_by(messages.c.sequence)).mappings().all()
        return {**self._summary(row), "messages":[dict(t) for t in turns]}

    def remove(self, owner, sid):
        self.ensure()
        with self.engine.begin() as conn:
            # Suppression explicite, y compris pour un moteur SQL de test sans cascades.
            owned = conn.execute(select(conversations.c.id).where(conversations.c.owner_id == owner,
                                                                 conversations.c.id == sid)).scalar_one_or_none()
            if not owned:
                return False
            conn.execute(delete(messages).where(messages.c.conversation_id == sid))
            conn.execute(delete(conversations).where(conversations.c.owner_id == owner, conversations.c.id == sid))
        return True

    @staticmethod
    def _report_summary(row):
        dt = row["downloaded_at"]
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return {"id":row["id"], "filename":row["filename"], "downloaded_at":dt.astimezone(timezone.utc).isoformat()}

    def record_report_download(self, owner, filename):
        self.ensure()
        # Le nom est validé par l'API. Un nouvel identifiant de PDF correspond à
        # un téléchargement distinct ; le même nom est idempotent (retry).
        new = {"id":str(uuid4()), "owner_id":owner, "filename":filename, "downloaded_at":utcnow()}
        try:
            with self.engine.begin() as conn:
                conn.execute(insert(report_downloads).values(**new))
        except IntegrityError:
            with self.engine.connect() as conn:
                row = conn.execute(select(report_downloads).where(
                    report_downloads.c.owner_id == owner,
                    report_downloads.c.filename == filename)).mappings().first()
            if row is None:
                raise
            return self._report_summary(row)
        return self._report_summary(new)

    def list_report_downloads(self, owner, limit, offset):
        self.ensure()
        with self.engine.connect() as conn:
            rows = conn.execute(select(report_downloads).where(report_downloads.c.owner_id == owner)
                                .order_by(report_downloads.c.downloaded_at.desc(), report_downloads.c.id.desc())
                                .offset(offset).limit(limit+1)).mappings().all()
        return {"items":[self._report_summary(row) for row in rows[:limit]], "has_more":len(rows)>limit}

    def remove_report_download(self, owner, id):
        self.ensure()
        with self.engine.begin() as conn:
            result = conn.execute(delete(report_downloads).where(report_downloads.c.owner_id == owner,
                                                                report_downloads.c.id == id))
        return bool(result.rowcount)
