"""Sign-in for other devices (laptop/PC over home Wi-Fi). The tablet itself never needs it.

The password is set on the tablet (System page) and stored only as a salted PBKDF2 hash. A signed-in
browser gets a random session token (cookie, 30 days); only its SHA-256 is stored.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import threading
import time

KEY, SESS = "auth:password", "auth:sessions"
DAYS = 30
_fails: list[float] = []
_lock = threading.Lock()


def _kv(con, k):
    r = con.execute("SELECT v FROM kv WHERE k=?", (k,)).fetchone()
    return json.loads(r["v"]) if r else None


def _put(con, k, v):
    con.execute("INSERT OR REPLACE INTO kv(k, v) VALUES (?,?)", (k, json.dumps(v)))
    con.commit()


def has_password(con) -> bool:
    return bool(_kv(con, KEY))


def set_password(con, pw: str) -> None:
    if len(pw) < 8:
        raise ValueError("use at least 8 characters")
    salt = secrets.token_hex(16)
    h = hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), 200_000).hex()
    _put(con, KEY, {"salt": salt, "hash": h})
    _put(con, SESS, {})          # a new password signs every device out


def login(con, pw: str) -> str:
    with _lock:                  # slow down guessing: at most 5 wrong tries a minute
        now = time.time()
        _fails[:] = [t for t in _fails if now - t < 60]
        if len(_fails) >= 5:
            raise ValueError("too many attempts, wait a minute")
    rec = _kv(con, KEY)
    if not rec:
        raise ValueError("no password set yet: set one on the tablet (System page)")
    h = hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(rec["salt"]), 200_000).hex()
    if not hmac.compare_digest(h, rec["hash"]):
        with _lock:
            _fails.append(time.time())
        raise ValueError("wrong password")
    tok = secrets.token_urlsafe(32)
    s = {k: v for k, v in (_kv(con, SESS) or {}).items() if v > time.time()}
    s[hashlib.sha256(tok.encode()).hexdigest()] = time.time() + DAYS * 86400
    _put(con, SESS, s)
    return tok


def valid(con, tok: str | None) -> bool:
    if not tok:
        return False
    exp = (_kv(con, SESS) or {}).get(hashlib.sha256(tok.encode()).hexdigest())
    return bool(exp and exp > time.time())


def logout_all(con) -> None:
    _put(con, SESS, {})


def sessions(con) -> int:
    return sum(1 for v in (_kv(con, SESS) or {}).values() if v > time.time())
