"""Lumen Bridge, tablet side: files, books, text and links between the tablet and your laptop.

The laptop runs tracker/laptop/lumen_bridge.py. Its one SSH connection to the tablet (the key you
approved in System) carries three loopback-only ports:
  tablet 127.0.0.1:8791  -> the laptop's Bridge receiver (this module sends files and text there)
  tablet 127.0.0.1:8790  -> the laptop's AI model (assistant.py)
  laptop 127.0.0.1:18765 -> this Lumen (the laptop sends files and text to /api/transfer/*)
Nothing is opened to the network on either side.
"""
from __future__ import annotations

import json
import os
import threading
import time
import urllib.request
from pathlib import Path
from urllib.parse import quote

PORT = int(os.environ.get("PHD_BRIDGE_PORT", 8791))
_hello = {"at": 0.0, "info": None}
_lock = threading.Lock()
ARRIVALS: list[dict] = []          # what came from the laptop recently (newest first), for toasts and notices


def laptop() -> dict | None:
    """{"name": ..., "inbox": ...} when the laptop's Bridge is connected, else None (cached 10 s)."""
    if time.time() - _hello["at"] < 10:
        return _hello["info"]
    info = None
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/hello", timeout=2) as r:
            info = json.load(r)
    except Exception:  # noqa: BLE001
        pass
    _hello.update(at=time.time(), info=info)
    return info


def _need() -> dict:
    info = laptop()
    if not info:
        _hello["at"] = 0.0
        raise ValueError("Your laptop isn't connected. Open Lumen Bridge on the laptop.")
    return info


def send_file(path: Path) -> dict:
    """Stream a file to the laptop's Lumen inbox."""
    info = _need()
    size = path.stat().st_size
    with path.open("rb") as f:
        req = urllib.request.Request(f"http://127.0.0.1:{PORT}/file", data=f, method="POST",
                                     headers={"X-File-Name": quote(path.name), "Content-Length": str(size),
                                              "Content-Type": "application/octet-stream"})
        with urllib.request.urlopen(req, timeout=3600) as r:
            out = json.load(r)
    return {"sent": path.name, "mb": round(size / 1e6, 1), "to": info.get("name", "laptop"), **out}


def send_text(text: str) -> dict:
    info = _need()
    text = str(text).strip()[:20000]
    if not text:
        raise ValueError("nothing to send")
    req = urllib.request.Request(f"http://127.0.0.1:{PORT}/text", data=json.dumps({"text": text}).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=20) as r:
        r.read()
    return {"sent": True, "to": info.get("name", "laptop")}


def arrived(kind: str, name: str, where: str = "") -> None:
    with _lock:
        ARRIVALS.insert(0, {"id": int(time.time() * 1000), "kind": kind, "name": name[:200], "where": where,
                            "at": time.time()})
        del ARRIVALS[30:]


def recent(since_ms: int = 0) -> list[dict]:
    with _lock:
        return [a for a in ARRIVALS if a["id"] > since_ms]


def notices() -> list[dict]:
    """Android notifications for things that arrived in the last 30 minutes."""
    cut = time.time() - 1800
    return [{"id": f"bridge-{a['id']}", "title": "From your laptop",
             "text": (f"{a['name']} is in your Library" if a["where"] == "library" else a["name"]), "url": "/#system"}
            for a in recent() if a["at"] > cut]
