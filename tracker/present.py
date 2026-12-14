"""Presenting slides on a bigger screen.

The tablet posts the current slide (and pen / pointer ink) to /api/present; a big-screen page (present.html) follows it.
That page runs either
  - on a TV or projector the tablet casts to (the Lumen app shows it there as a second display), or
  - in a laptop or PC browser on the same Wi-Fi, through a small *separate* read-only server that exists only while
    you share: it listens on SHARE_PORT, serves only the presenter page, its styles, the current slide's state and
    images, and needs a 6-digit code. It stops when you stop sharing or after 3 hours.
"""
from __future__ import annotations

import json
import mimetypes
import secrets
import socket
import threading
import time
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

SHARE_PORT = 8790
MAX_SHARE_S = 3 * 3600
_cond = threading.Condition()
_state: dict = {"v": 0, "slide": None}
_share: dict = {"srv": None, "code": "", "until": 0.0}
IMG = {".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp"}


def update(body: dict) -> int:
    keep = ("title", "h", "html", "cover", "i", "n", "ink", "laser", "black")
    with _cond:
        _state["v"] += 1
        _state["slide"] = {k: body.get(k) for k in keep} | {"at": time.time()}
        _cond.notify_all()
        return _state["v"]


def wait(v: int, timeout: float = 20) -> dict:
    """Long-poll: return as soon as the state is newer than v (or after timeout)."""
    with _cond:
        _cond.wait_for(lambda: _state["v"] > v, timeout=timeout)
        return {"v": _state["v"], "slide": _state["slide"]}


def lan_ip() -> str:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sk:
            sk.connect(("10.255.255.255", 1))
            return sk.getsockname()[0]
    except OSError:
        return ""


def share(on: bool, static: Path, image_roots: dict[str, Path]) -> dict:
    """Start or stop the read-only share server. Returns {url, code} when on."""
    ip = lan_ip()
    if on and _share.get("srv") and time.time() < _share["until"] and ip:
        return {"url": f"http://{ip}:{SHARE_PORT}/?c={_share['code']}", "code": _share["code"]}   # already sharing
    stop()
    if not on:
        return {"ok": True}
    if not ip:
        raise ValueError("The tablet isn't on a Wi-Fi network")
    code = f"{secrets.randbelow(10**6):06d}"

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def send(self, code_, body: bytes, ctype: str):
            self.send_response(code_)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if time.time() > _share["until"]:
                return self.send(HTTPStatus.GONE, b"Sharing has ended.", "text/plain")
            u = urlparse(self.path)
            q = {k: v[0] for k, v in parse_qs(u.query).items()}
            cookie = self.headers.get("Cookie") or ""
            authed = q.get("c") == code or f"lumen_p={code}" in cookie
            if u.path in ("/style.css", "/present.js", "/icon.svg"):
                f = static / u.path.lstrip("/")
                return self.send(200, f.read_bytes(), mimetypes.guess_type(f.name)[0] or "text/plain")
            if not authed:
                return self.send(HTTPStatus.FORBIDDEN, b"Open the link shown on the tablet (it includes the code).", "text/plain")
            if u.path in ("/", "/present.html"):
                body = (static / "present.html").read_bytes()
                self.send_response(200)
                self.send_header("Set-Cookie", f"lumen_p={code}; Path=/; HttpOnly; SameSite=Strict")
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                return self.wfile.write(body)
            if u.path == "/api/present":
                return self.send(200, json.dumps(wait(int(q.get("v", 0)))).encode(), "application/json")
            for prefix, root in image_roots.items():     # pictures used on slides, nothing else
                if u.path.startswith(prefix):
                    f = (root / unquote(u.path[len(prefix):])).resolve()
                    if f.suffix.lower() in IMG and root.resolve() in f.parents and f.is_file():
                        return self.send(200, f.read_bytes(), mimetypes.guess_type(f.name)[0] or "image/png")
            return self.send(HTTPStatus.NOT_FOUND, b"Not shared.", "text/plain")

    srv = ThreadingHTTPServer(("0.0.0.0", SHARE_PORT), H)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    _share.update(srv=srv, code=code, until=time.time() + MAX_SHARE_S)
    threading.Timer(MAX_SHARE_S + 5, lambda: _share.get("srv") is srv and stop()).start()
    return {"url": f"http://{ip}:{SHARE_PORT}/?c={code}", "code": code}


def stop() -> None:
    srv = _share.get("srv")
    _share.update(srv=None, code="", until=0.0)
    if srv:
        srv.shutdown()          # serve_forever runs in its own thread, so this returns promptly
        srv.server_close()


def sharing() -> bool:
    return bool(_share["srv"]) and time.time() < _share["until"]
