"""Offline medical reference: Kiwix ZIM files (e.g. Wikipedia Medicine) served by kiwix-serve.

kiwix-serve runs on 127.0.0.1:8767 under /wiki and is started on first use. The platform proxies
/wiki/... so articles open in Lumen (same origin, works without internet).
Educational use only: never for patient care.
"""
from __future__ import annotations

import html
import os
import re
import shutil
import socket
import subprocess
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path

PORT = 8767
ROOT = "/wiki"
MED_DIR = Path(os.environ.get("PHD_MED_DIR", str(Path.home() / "storage" / "shared" / "Lumen-medicine")))
NOTICE = "Educational reference, not for patient care."
_lock = threading.Lock()
_proc: subprocess.Popen | None = None
_books: list[str] = []


def zims() -> list[Path]:
    return sorted(MED_DIR.glob("*.zim")) if MED_DIR.is_dir() else []


def _up() -> bool:
    try:
        with socket.create_connection(("127.0.0.1", PORT), timeout=0.5):
            return True
    except OSError:
        return False


def ensure() -> bool:
    """Start kiwix-serve if needed. False when there is nothing to serve."""
    global _proc
    with _lock:
        if _up():
            return True
        files = zims()
        exe = shutil.which("kiwix-serve")
        if not files or not exe:
            return False
        _books.clear()
        _proc = subprocess.Popen([exe, "--address=127.0.0.1", f"--port={PORT}", f"--urlRootLocation={ROOT}",
                                  "--blockexternal", "--nodatealiases", "--threads=2", *map(str, files)],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(60):
            if _up():
                return True
            time.sleep(0.25)
        return False


def _get(path: str, timeout: float = 15) -> tuple[int, str, bytes]:
    req = urllib.request.Request(f"http://127.0.0.1:{PORT}{path}")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.headers.get("Content-Type", "application/octet-stream"), r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Content-Type", "text/plain"), e.read()


def proxy(path_qs: str) -> tuple[int, str, bytes]:
    """Fetch /wiki/... from kiwix-serve."""
    if not ensure():
        return 404, "text/plain; charset=utf-8", b"No offline medical library yet."
    return _get(path_qs)


def books() -> list[str]:
    if not _books and ensure():
        _, _, body = _get(f"{ROOT}/catalog/v2/entries?count=50")
        _books.extend(re.findall(r"<name>([^<]+)</name>", body.decode("utf-8", "replace")))
    return _books


def status() -> dict:
    files = zims()
    part = sorted(MED_DIR.glob("*.part")) if MED_DIR.is_dir() else []
    return {"ready": bool(files) and bool(shutil.which("kiwix-serve")),
            "files": [{"name": f.stem, "gb": round(f.stat().st_size / 1e9, 2)} for f in files],
            "downloading": [{"name": p.name, "gb": round(p.stat().st_size / 1e9, 2)} for p in part],
            "notice": NOTICE}


def search(q: str, n: int = 8) -> list[dict]:
    """Full-text search; returns [{title, url, snippet}] with url under /wiki."""
    q = q.strip()
    if not q or not ensure():
        return []
    out = []
    for book in books() or [""]:
        qs = urllib.parse.urlencode({"pattern": q, "format": "xml", "pageLength": n,
                                     **({"books.name": book} if book else {})})
        code, _, body = _get(f"{ROOT}/search?{qs}")
        if code != 200:
            continue
        for item in re.findall(r"<item>(.*?)</item>", body.decode("utf-8", "replace"), re.S):
            t = re.search(r"<title>(.*?)</title>", item, re.S)
            ln = re.search(r"<link>(.*?)</link>", item, re.S)
            d = re.search(r"<description>(.*?)</description>", item, re.S)
            if t and ln:
                link = html.unescape(ln.group(1).strip())
                if not link.startswith(ROOT):
                    link = ROOT + link if link.startswith("/") else f"{ROOT}/{link}"
                out.append({"title": html.unescape(t.group(1).strip()), "url": link,
                            "snippet": _clean(html.unescape(d.group(1))) if d else ""})
    return out[:n]


def _clean(s: str) -> str:
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def article_text(url: str, limit: int = 6000) -> str:
    """Plain paragraphs of one article (for the assistant)."""
    if not url.startswith(ROOT + "/"):
        return ""
    code, ctype, body = _get(url)
    if code != 200 or "html" not in ctype:
        return ""
    page = re.sub(r"(?is)<(script|style|table|figure|sup)[^>]*>.*?</\1>", " ", body.decode("utf-8", "replace"))
    paras = [_clean(p) for p in re.findall(r"(?is)<p[^>]*>(.*?)</p>", page)]
    return "\n".join(p for p in paras if len(p) > 60)[:limit]


def sources(question: str, k: int = 4) -> list[dict]:
    """Best-matching paragraphs from the top articles, shaped like assistant search results."""
    words = {w for w in re.findall(r"[a-z][a-z\-]{2,}", question.lower())}
    out = []
    for hit in search(question, 3):
        paras = article_text(hit["url"]).split("\n")
        scored = sorted(paras, key=lambda p: -sum(w in p.lower() for w in words))
        for p in ([paras[0]] if paras else []) + scored[:2]:
            if p and all(p != s["text"] for s in out):
                out.append({"text": p[:900], "title": hit["title"] + " (Wikipedia Medicine)", "doc": hit["url"],
                            "page": 0, "kind": "medicine"})
    return out[:k]
