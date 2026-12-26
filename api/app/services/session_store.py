"""Redis : état temporaire, jeton opaque haché, CAS sur la révision."""
import hashlib
import secrets
import hmac
import json
from threading import Lock
from redis import Redis, WatchError
from app.schemas.agent import SessionState

class SessionMissing(Exception): pass
class RevisionConflict(Exception): pass

def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()

class RedisStore:
    def __init__(self, url: str, ttl: int = 1800):
        self.redis = Redis.from_url(url, decode_responses=True, socket_timeout=2)
        self.ttl = ttl

    def key(self, sid):
        return f"medai:session:{sid}"

    def create(self, state):
        token = secrets.token_urlsafe(32)
        value = json.dumps({"token_hash": hash_token(token), "state": state.model_dump(mode="json")})
        if not self.redis.set(self.key(state.id), value, ex=self.ttl, nx=True):
            raise RevisionConflict()
        return token

    def _read(self, raw, token):
        if not raw:
            raise SessionMissing()
        record = json.loads(raw)
        if not hmac.compare_digest(record["token_hash"], hash_token(token)):
            raise SessionMissing()
        return SessionState.model_validate(record["state"]), record

    def load(self, sid, token):
        return self._read(self.redis.get(self.key(sid)), token)[0]

    def save(self, state, token, expected):
        key = self.key(state.id)
        try:
            with self.redis.pipeline() as pipe:
                pipe.watch(key)
                old, record = self._read(pipe.get(key), token)
                if old.revision != expected:
                    raise RevisionConflict()
                record["state"] = state.model_dump(mode="json")
                pipe.multi()
                pipe.set(key, json.dumps(record), ex=self.ttl, xx=True)
                result = pipe.execute()
                if not result[0]:
                    raise SessionMissing()
        except WatchError as exc:
            raise RevisionConflict() from exc

    def delete(self, sid, token):
        key = self.key(sid)
        try:
            with self.redis.pipeline() as pipe:
                pipe.watch(key)
                self._read(pipe.get(key), token)
                pipe.multi()
                pipe.delete(key)
                pipe.execute()
        except WatchError as exc:
            raise RevisionConflict() from exc

class MemoryStore:
    """Uniquement pour les tests, jamais configuré par défaut."""
    def __init__(self):
        self.data, self.lock = {}, Lock()

    def create(self, state):
        token = secrets.token_urlsafe(32)
        with self.lock:
            self.data[state.id] = (hash_token(token), state.model_copy(deep=True))
        return token

    def load(self, sid, token):
        with self.lock:
            item = self.data.get(sid)
            if not item or not hmac.compare_digest(item[0], hash_token(token)):
                raise SessionMissing()
            return item[1].model_copy(deep=True)

    def save(self, state, token, expected):
        with self.lock:
            item = self.data.get(state.id)
            if not item or not hmac.compare_digest(item[0], hash_token(token)):
                raise SessionMissing()
            if item[1].revision != expected:
                raise RevisionConflict()
            self.data[state.id] = (item[0], state.model_copy(deep=True))

    def delete(self, sid, token):
        with self.lock:
            item = self.data.get(sid)
            if not item or not hmac.compare_digest(item[0], hash_token(token)):
                raise SessionMissing()
            del self.data[sid]
