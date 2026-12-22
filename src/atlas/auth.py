"""Accounts, password hashing and server-side sessions.

The server, not the browser, decides who a caller is. A user signs in with a username and password; the server
checks a salted scrypt hash, starts a session and remembers the account's groups. The browser only holds an opaque
random session id in an HttpOnly cookie, so it cannot claim a group. A session ends after idle_minutes without use,
after max_session_minutes in total, or when the user signs out. Repeated wrong passwords lock the account briefly.

Accounts live in a JSON file (data/users.json by default, which git ignores):
    {"dana": {"hash": "scrypt$16384$8$1$<salt>$<hash>", "role": "executive", "groups": ["public", "strategy", "executive"]}}
Create and change accounts with scripts/manage_users.py; passwords are typed at a prompt and never stored in clear.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import threading
import time
from dataclasses import dataclass
from pathlib import Path

SCRYPT_N, SCRYPT_R, SCRYPT_P = 2 ** 14, 8, 1
MIN_PASSWORD_CHARS = 8


def hash_password(password: str, salt: bytes | None = None) -> str:
    salt = salt or os.urandom(16)
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=SCRYPT_N, r=SCRYPT_R, p=SCRYPT_P, dklen=32)
    return "scrypt$%d$%d$%d$%s$%s" % (SCRYPT_N, SCRYPT_R, SCRYPT_P, base64.b64encode(salt).decode(),
                                       base64.b64encode(digest).decode())


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, n, r, p, salt_b64, hash_b64 = stored.split("$")
        if scheme != "scrypt":
            return False
        salt, want = base64.b64decode(salt_b64), base64.b64decode(hash_b64)
        got = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=int(n), r=int(r), p=int(p), dklen=len(want))
    except Exception:  # noqa: BLE001 - a malformed record never authenticates
        return False
    return hmac.compare_digest(got, want)


_DUMMY_HASH = hash_password("not-a-real-password")


@dataclass
class User:
    name: str
    role: str
    groups: list[str]
    password_hash: str


class UserStore:
    def __init__(self, path: str | Path):
        self.path = Path(path)

    def load(self) -> dict[str, User]:
        if not self.path.exists():
            return {}
        raw = json.loads(self.path.read_text(encoding="utf-8"))
        users = {}
        for name, rec in raw.items():
            if not (isinstance(rec, dict) and isinstance(rec.get("hash"), str)
                    and isinstance(rec.get("groups"), list) and all(isinstance(g, str) for g in rec["groups"])):
                raise ValueError(f"bad record for user {name!r} in {self.path}")
            users[name.lower()] = User(name.lower(), str(rec.get("role", "")), list(rec["groups"]), rec["hash"])
        return users

    def save(self, users: dict[str, User]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        data = {u.name: {"hash": u.password_hash, "role": u.role, "groups": u.groups} for u in users.values()}
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=1), encoding="utf-8")
        try:
            os.chmod(tmp, 0o600)
        except OSError:
            pass
        tmp.replace(self.path)


@dataclass
class Session:
    user: str
    role: str
    groups: list[str]
    created: float
    last_seen: float


class SessionManager:
    def __init__(self, idle_seconds: float, max_seconds: float, clock=time.monotonic):
        self.idle, self.max, self.clock = idle_seconds, max_seconds, clock
        self.sessions: dict[str, Session] = {}
        self.lock = threading.Lock()

    def create(self, user: User) -> str:
        token = secrets.token_urlsafe(32)
        now = self.clock()
        with self.lock:
            self._sweep(now)
            self.sessions[token] = Session(user.name, user.role, list(user.groups), now, now)
        return token

    def get(self, token: str | None) -> Session | None:
        """The live session for this token (and counts as activity), or None if missing, idle or too old."""
        if not token:
            return None
        now = self.clock()
        with self.lock:
            s = self.sessions.get(token)
            if s is None:
                return None
            if now - s.last_seen > self.idle or now - s.created > self.max:
                del self.sessions[token]
                return None
            s.last_seen = now
            return s

    def destroy(self, token: str | None) -> None:
        with self.lock:
            self.sessions.pop(token or "", None)

    def destroy_user(self, name: str) -> None:
        with self.lock:
            for t in [t for t, s in self.sessions.items() if s.user == name]:
                del self.sessions[t]

    def _sweep(self, now: float) -> None:
        for t in [t for t, s in self.sessions.items() if now - s.last_seen > self.idle or now - s.created > self.max]:
            del self.sessions[t]


class LoginGuard:
    """Locks an account for lockout_seconds after max_failures wrong passwords in a row."""

    def __init__(self, max_failures: int, lockout_seconds: float, clock=time.monotonic):
        self.max_failures, self.lockout, self.clock = max_failures, lockout_seconds, clock
        self.failures: dict[str, int] = {}
        self.locked_until: dict[str, float] = {}
        self.lock = threading.Lock()

    def locked(self, name: str) -> bool:
        with self.lock:
            until = self.locked_until.get(name)
            if until is None:
                return False
            if self.clock() >= until:
                self.locked_until.pop(name, None)
                self.failures.pop(name, None)
                return False
            return True

    def failed(self, name: str) -> None:
        with self.lock:
            self.failures[name] = self.failures.get(name, 0) + 1
            if self.failures[name] >= self.max_failures:
                self.locked_until[name] = self.clock() + self.lockout

    def succeeded(self, name: str) -> None:
        with self.lock:
            self.failures.pop(name, None)
            self.locked_until.pop(name, None)


def check_login(users: dict[str, User], guard: LoginGuard, username: str, password: str) -> User | None:
    """The user if the credentials are right. An unknown user, a wrong password and a locked account are
    indistinguishable to the caller, and an unknown user costs the same hashing time as a known one."""
    name = (username or "").strip().lower()
    user = users.get(name)
    if guard.locked(name):
        verify_password(password or "", _DUMMY_HASH)
        return None
    ok = verify_password(password or "", user.password_hash if user else _DUMMY_HASH)
    if user and ok:
        guard.succeeded(name)
        return user
    guard.failed(name)
    return None
