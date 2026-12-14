"""Offline medical reference: Kiwix ZIM files (e.g. Wikipedia Medicine) served by kiwix-serve.

kiwix-serve runs on 127.0.0.1:8767 under /wiki and is started on first use. The platform proxies
/wiki/... so articles open in Lumen (same origin, works without internet).
Educational use only: never for patient care.
"""
from __future__ import annotations

import html
import json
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
_served: list[Path] = []


def zims() -> list[Path]:
    """Books on the tablet and on the SD card (Lumen/Lumen-medicine), one file per book."""
    import storage
    seen, out = set(), []
    for d in (MED_DIR, storage.sd_dir("Lumen-medicine") if storage.sd_root() else None):
        for f in sorted(d.glob("*.zim")) if d and d.is_dir() else []:
            if f.name not in seen:
                seen.add(f.name)
                out.append(f)
    return sorted(out, key=lambda f: f.name)


def _up() -> bool:
    try:
        with socket.create_connection(("127.0.0.1", PORT), timeout=0.5):
            return True
    except OSError:
        return False


def ensure() -> bool:
    """Start kiwix-serve if needed. False when there is nothing to serve."""
    global _proc, _served
    with _lock:
        files = zims()
        if _up() and files == _served:
            return True
        if _up():           # a library was added or removed: restart the reader with the new set
            if _proc:
                _proc.terminate()
                _proc.wait(5)
            else:
                subprocess.run(["pkill", "-f", f"kiwix-serve .*--port={PORT}"], check=False)
            for _ in range(20):
                if not _up():
                    break
                time.sleep(0.25)
        exe = shutil.which("kiwix-serve")
        if not files or not exe:
            return False
        _proc = subprocess.Popen([exe, "--address=127.0.0.1", f"--port={PORT}", f"--urlRootLocation={ROOT}",
                                  "--blockexternal", "--nodatealiases", "--threads=2", *map(str, files)],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        _served = files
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


LABELS = {"wikipedia_en_medicine": "Wikipedia Medicine", "libretexts.org_en_med": "LibreTexts Medicine",
          "libretexts.org_en_math": "LibreTexts Math", "libretexts.org_en_eng": "LibreTexts Engineering",
          "robotics.stackexchange.com": "Robotics Q&A", "dsp.stackexchange.com": "Signal Processing Q&A"}


def label(book: str) -> str:
    return next((v for k, v in LABELS.items() if book.startswith(k)), book.replace("_", " "))


def status() -> dict:
    files = zims()
    part = sorted(MED_DIR.glob("*.part")) if MED_DIR.is_dir() else []
    return {"ready": bool(files) and bool(shutil.which("kiwix-serve")),
            "files": [{"name": f.stem, "label": label(f.stem), "gb": round(f.stat().st_size / 1e9, 2)} for f in files],
            "downloading": [{"name": p.name, "gb": round(p.stat().st_size / 1e9, 2)} for p in part],
            "notice": NOTICE}


def search(q: str, n: int = 8) -> list[dict]:
    """Full-text search; returns [{title, url, snippet}] with url under /wiki."""
    q = q.strip()
    if not q or not ensure():
        return []
    out = []
    qs = urllib.parse.urlencode({"pattern": q, "format": "xml", "pageLength": n * 3})   # all installed ZIMs
    code, _, body = _get(f"{ROOT}/search?{qs}")
    if code == 200:
        for item in re.findall(r"<item>(.*?)</item>", body.decode("utf-8", "replace"), re.S):
            t = re.search(r"<title>(.*?)</title>", item, re.S)
            ln = re.search(r"<link>(.*?)</link>", item, re.S)
            d = re.search(r"<description>(.*?)</description>", item, re.S)
            if t and ln:
                link = html.unescape(ln.group(1).strip())
                if not link.startswith(ROOT):
                    link = ROOT + link if link.startswith("/") else f"{ROOT}/{link}"
                book = link.split("/")[3] if link.count("/") > 3 else ""
                title = html.unescape(t.group(1).strip())
                if "/questions/tagged/" in link or "questions/tagged" in title or re.match(r"(Highest Voted|Newest|Active|Unanswered) '", title):
                    continue                                       # Q&A tag listing pages, not answers
                out.append({"title": title, "url": link, "book": label(book),
                            "snippet": _clean(html.unescape(d.group(1))) if d else ""})
    return out[:n]


def _clean(s: str) -> str:
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def article_text(url: str, limit: int = 6000) -> str:
    """Plain paragraphs of one article (for the assistant)."""
    if not url.startswith(ROOT + "/"):
        return ""
    m = re.match(r"(.*/content/[^/]+)/index/page_(\d+)$", url)
    if m:   # LibreTexts books are a small web app: each page's text sits in content/page_content_<id>.json
        code, _, raw = _get(f"{m.group(1)}/content/page_content_{m.group(2)}.json")
        try:
            body = json.loads(raw)["htmlBody"].encode()
        except (ValueError, KeyError, TypeError):
            return ""
        ctype = "text/html" if code == 200 else ""
    else:
        code, ctype, body = _get(url)
    if code != 200 or "html" not in ctype:
        return ""
    page = re.sub(r"(?is)<(script|style|table|figure|sup)[^>]*>.*?</\1>", " ", body.decode("utf-8", "replace"))
    paras = [_clean(p) for p in re.findall(r"(?is)<p[^>]*>(.*?)</p>", page)]
    return "\n".join(p for p in paras if len(p) > 60)[:limit]


def sources(question: str, k: int = 4) -> list[dict]:
    """Best-matching paragraphs from the top articles, shaped like assistant search results."""
    stop = {"what", "which", "when", "where", "why", "how", "does", "did", "the", "and", "for", "are", "was",
            "with", "that", "this", "from", "into", "about", "matter", "matters", "explain", "tell", "between",
            "difference", "mean", "means", "use", "used", "can", "you", "its", "their", "there", "is", "in", "of"}
    words = [w for w in dict.fromkeys(re.findall(r"[a-z][a-z\-]{2,}", question.lower())) if w not in stop]
    hits = []
    for n in range(min(len(words), 4), 0, -1):      # all key words first, then fewer
        hits = search(" ".join(words[:n]), 10)
        if hits:
            break
    by_book: dict[str, list] = {}
    for h in hits:                                   # take the best article from each library in turn
        by_book.setdefault(h["book"], []).append(h)
    hits = [h for grp in zip(*[g + [None] * 3 for g in by_book.values()]) for h in grp if h][:3]
    out = []
    for hit in hits:
        paras = article_text(hit["url"]).split("\n")
        scored = sorted(paras, key=lambda p: -sum(w in p.lower() for w in words))
        for p in ([paras[0]] if paras else []) + scored[:2]:
            if p and all(p != s["text"] for s in out):
                out.append({"text": p[:900], "title": f"{hit['title']} ({hit['book']})", "doc": hit["url"],
                            "page": 0, "kind": "medicine"})
    return out[:k]
