"""On-device study assistant: search over your papers and notes, answered by a small local model.

- index: PDF text (pdftotext, per page), paper notes, highlights, explanations and the repo's
  Markdown docs are cut into short passages and stored in an SQLite FTS5 table.
- answer: the best few passages go to a small model run by llama.cpp's `llama-server`
  (started on demand, stopped after IDLE_STOP seconds idle), which must answer from them and
  cite them as [1], [2]... Nothing leaves the tablet.

Standard library only. Settings: PHD_MODEL (gguf path), PHD_LLM_PORT, PHD_LLM_THREADS.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sqlite3
import subprocess
import threading
import time
import urllib.request
from pathlib import Path

MODEL = Path(os.environ.get("PHD_MODEL", Path.home() / "models" / "Qwen3.5-0.8B-Q4_0.gguf")).expanduser()
PORT = int(os.environ.get("PHD_LLM_PORT", 8766))
THREADS = int(os.environ.get("PHD_LLM_THREADS", os.cpu_count() or 4))
IDLE_STOP = 15 * 60
# The laptop's model, reached through the laptop's SSH link (lumen_laptop.py link): its port on the
# laptop is forwarded to this port on the tablet's loopback, so nothing is opened to the network.
LAPTOP_PORT = int(os.environ.get("PHD_LAPTOP_LLM_PORT", 8790))
LAPTOP_MODEL_FILE = Path.home() / ".lumen" / "laptop-model"
CHUNK_WORDS, OVERLAP = 110, 20

SCHEMA = """
CREATE VIRTUAL TABLE IF NOT EXISTS chunks USING fts5(
    text, title UNINDEXED, doc UNINDEXED, page UNINDEXED, kind UNINDEXED, tokenize='porter unicode61');
CREATE TABLE IF NOT EXISTS indexed (doc TEXT PRIMARY KEY, mtime REAL NOT NULL, chunks INTEGER NOT NULL);
"""

STOP = set("""a an and are as at be by can do does for from how i in is it its of on or that the this to was
what when where which who why with you your about into than then there these those also between explain
describe tell me give please using use used vs versus""".split())

state = {"building": False, "built_at": None, "error": None, "proc": None, "last_used": 0.0, "lock": threading.Lock()}


# ------------------------------------------------------------------ indexing
def _chunks(text: str):
    words = text.split()
    step = CHUNK_WORDS - OVERLAP
    for i in range(0, max(1, len(words) - OVERLAP), step):
        piece = " ".join(words[i:i + CHUNK_WORDS])
        if len(piece) > 80:
            yield piece


def _pdf_pages(path: Path) -> list[str]:
    exe = shutil.which("pdftotext")
    if not exe:
        return []
    try:
        out = subprocess.run([exe, "-enc", "UTF-8", str(path), "-"], capture_output=True, timeout=120).stdout
    except Exception:  # noqa: BLE001
        return []
    text = out.decode("utf-8", "replace")
    text = re.sub(r"-\n(\w)", r"\1", text)          # join hyphenated line breaks
    return text.split("\f")


def connect_index(index_path: Path) -> sqlite3.Connection:
    """The search index lives in its own file, so the main database and its backups stay small."""
    con = sqlite3.connect(index_path, timeout=30, check_same_thread=False)
    con.executescript(SCHEMA)
    return con


def build_index(db_path: Path, index_path: Path, pdf_dir: Path, repo_root: Path, docs: list[str],
                titles: dict[str, str]) -> None:
    """(Re)index anything new or changed. Runs in a background thread with its own connections."""
    if state["building"]:
        return
    state["building"] = True
    state["error"] = None
    try:
        con = connect_index(index_path)
        con.execute("ATTACH DATABASE ? AS m", (str(db_path),))
        done = {r[0]: r[1] for r in con.execute("SELECT doc, mtime FROM indexed")}
        seen = set()
        # PDFs
        for pdf in sorted(pdf_dir.rglob("*.pdf")) if pdf_dir.is_dir() else []:
            rel = pdf.relative_to(pdf_dir).as_posix()
            seen.add(rel)
            mt = pdf.stat().st_mtime
            if done.get(rel) == mt:
                continue
            title = titles.get(rel) or re.sub(r"^(\d{4}|nd)_", "", pdf.stem).replace("_", " ")
            rows = [(c, title, rel, n, "pdf") for n, page in enumerate(_pdf_pages(pdf), 1) for c in _chunks(page)]
            with con:
                con.execute("DELETE FROM chunks WHERE doc=?", (rel,))
                con.executemany("INSERT INTO chunks(text, title, doc, page, kind) VALUES (?,?,?,?,?)", rows)
                con.execute("INSERT OR REPLACE INTO indexed VALUES (?,?,?)", (rel, mt, len(rows)))
        # Markdown docs from the repo
        for rel in docs:
            p = repo_root / rel
            if not p.is_file():
                continue
            key = "repo:" + rel
            seen.add(key)
            mt = p.stat().st_mtime
            if done.get(key) == mt:
                continue
            rows = [(c, rel, key, 0, "doc") for c in _chunks(p.read_text(encoding="utf-8", errors="replace"))]
            with con:
                con.execute("DELETE FROM chunks WHERE doc=?", (key,))
                con.executemany("INSERT INTO chunks(text, title, doc, page, kind) VALUES (?,?,?,?,?)", rows)
                con.execute("INSERT OR REPLACE INTO indexed VALUES (?,?,?)", (key, mt, len(rows)))
        # your own words: notes, highlights, explanations (always refreshed; they are small)
        with con:
            con.execute("DELETE FROM chunks WHERE kind='mine'")
            mine = []
            for title, notes in con.execute("SELECT title, notes FROM m.papers WHERE notes != ''"):
                mine += [(c, title, "note:" + title, 0, "mine") for c in _chunks(notes)]
            for doc, page, text, note, title in con.execute(
                    "SELECT a.doc, a.page, a.text, a.note, COALESCE(p.title, a.doc) FROM m.annotations a"
                    " LEFT JOIN m.papers p ON p.id=a.paper_id"):
                body = f"{text} {('Note: ' + note) if note else ''}".strip()
                if len(body) > 20:
                    mine.append((body, title, doc, page, "mine"))
            for topic, text in con.execute("SELECT topic, text FROM m.explanations"):
                mine += [(c, f"Your explanation: {topic}", "explain:" + topic, 0, "mine") for c in _chunks(text)]
            con.executemany("INSERT INTO chunks(text, title, doc, page, kind) VALUES (?,?,?,?,?)", mine)
        # forget deleted files
        with con:
            for d in set(done) - seen:
                con.execute("DELETE FROM chunks WHERE doc=?", (d,))
                con.execute("DELETE FROM indexed WHERE doc=?", (d,))
        con.close()
        state["built_at"] = time.time()
    except Exception as e:  # noqa: BLE001
        state["error"] = str(e)
    finally:
        state["building"] = False


def search(con: sqlite3.Connection, question: str, k: int = 4, doc: str | None = None) -> list[dict]:
    words = [w for w in re.findall(r"[A-Za-z][A-Za-z0-9\-]{1,}", question.lower()) if w not in STOP]
    if not words:
        return []
    words = list(dict.fromkeys(words))
    # passages with all the words (or the exact phrase) first, then any of them
    queries = ['"' + " ".join(words) + '"', " AND ".join(f'"{w}"' for w in words), " OR ".join(f'"{w}"' for w in words)]
    sql = "SELECT text, title, doc, page, kind, bm25(chunks, 10.0, 3.0) AS score FROM chunks WHERE chunks MATCH ?"
    rows, seen_rows = [], set()
    for q in queries if len(words) > 1 else queries[-1:]:
        args: list = [q]
        extra = ""
        if doc:
            extra = " AND doc=?"
            args.append(doc)
        try:
            for r in con.execute(sql + extra + " ORDER BY score LIMIT 40", args):
                if (r[2], r[0][:40]) not in seen_rows:
                    seen_rows.add((r[2], r[0][:40]))
                    rows.append(r)
        except sqlite3.OperationalError:
            pass
        if len(rows) >= 12:
            break
    phrase = " ".join(words)
    def rank(r):   # small re-rank: the whole phrase, definitions and your own notes first
        t = r[0].lower()
        bonus = (phrase in t) * 3 + bool(re.search(r"\b(is|are) (defined|called)|\bdefinition\b|\bwe (call|define)\b", t)) * 2
        bonus += (r[4] == "mine") * 2 + (r[4] == "doc")
        return r[5] - bonus
    rows.sort(key=rank)
    out, per_doc = [], {}
    for text, title, d, page, kind, score in rows:   # at most 2 passages from one document
        if per_doc.get(d, 0) >= 2:
            continue
        per_doc[d] = per_doc.get(d, 0) + 1
        out.append({"text": text, "title": title, "doc": d, "page": page, "kind": kind})
        if len(out) >= k:
            break
    return out


def status(con: sqlite3.Connection) -> dict:
    try:
        n = con.execute("SELECT count(*) FROM chunks").fetchone()[0]
        docs = con.execute("SELECT count(*) FROM indexed").fetchone()[0]
    except sqlite3.OperationalError:
        n = docs = 0
    return {"model": MODEL.name if MODEL.exists() else None, "llama": bool(shutil.which("llama-server")),
            "laptop": laptop(),
            "running": _healthy(), "passages": n, "documents": docs, "building": state["building"],
            "error": state["error"]}


# ------------------------------------------------------------------ the laptop's model
_lap = {"at": 0.0, "name": None}


def laptop() -> str | None:
    """Name of the laptop's model when the laptop is linked and its model answers, else None (cached 15 s)."""
    if time.time() - _lap["at"] < 15:
        return _lap["name"]
    name = None
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{LAPTOP_PORT}/v1/models", timeout=2) as r:
            ids = [m.get("id", "") for m in json.load(r).get("data", [])]
        chosen = LAPTOP_MODEL_FILE.read_text().strip() if LAPTOP_MODEL_FILE.exists() else ""
        name = chosen or (Path(ids[0]).name if ids else "laptop model")
        name = re.sub(r"(?i)(\.gguf|[-_.](q\d\w*|iq\d\w*|f16|bf16))+$", "", name).split("_", 1)[-1] if name.endswith(".gguf") else name
    except Exception:  # noqa: BLE001
        pass
    _lap.update(at=time.time(), name=name)
    return name


def via() -> dict:
    lap = laptop()
    return {"where": "laptop", "model": lap} if lap else {"where": "tablet", "model": MODEL.stem}


def sources_k(n: int) -> int:
    """More sources when the laptop's larger model and context are available."""
    return n * 2 if laptop() else n


# ------------------------------------------------------------------ the model
def _healthy() -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health", timeout=1) as r:
            return r.status == 200
    except Exception:  # noqa: BLE001
        return False


def ensure_model() -> None:
    with state["lock"]:
        state["last_used"] = time.time()
        if _healthy():
            return
        exe = shutil.which("llama-server")
        if not exe or not MODEL.exists():
            raise RuntimeError("The on-device model isn't installed (llama-server and the .gguf file).")
        state["proc"] = subprocess.Popen(
            [exe, "-m", str(MODEL), "-t", str(THREADS), "-tb", str(THREADS), "-c", "4096",
             "--host", "127.0.0.1", "--port", str(PORT)],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(90):
            if _healthy():
                return
            if state["proc"].poll() is not None:
                raise RuntimeError("The model failed to start (not enough free memory?)")
            time.sleep(1)
        raise RuntimeError("The model took too long to start")


def stop_model() -> None:
    p = state["proc"]
    if p and p.poll() is None:
        p.terminate()
        state["proc"] = None


def _idle_stopper() -> None:
    while True:
        time.sleep(60)
        p = state["proc"]
        if p and p.poll() is None and time.time() - state["last_used"] > IDLE_STOP:
            p.terminate()
            state["proc"] = None


threading.Thread(target=_idle_stopper, daemon=True).start()

SYSTEM = ("You are a careful study assistant for a PhD student in robotics and control. "
          "Answer using ONLY the numbered sources. Cite them like [1] or [2]. "
          "If the sources do not contain the answer, say so plainly in one sentence. Be concise and clear.")

PROMPTS = {
    "ask": "Sources:\n{ctx}\n\nQuestion: {q}\n\nAnswer in 2 to 5 sentences, citing sources like [1]. Start with the direct answer.",
    "explain": ("Passage from the paper \"{title}\" (page {page}):\n\"{sel}\"\n\nOther sources:\n{ctx}\n\n"
                "Explain this passage simply for a PhD student: what it says, the key terms, and why it matters. "
                "At most 6 sentences."),
    "cards": ("Passage from \"{title}\" (page {page}):\n\"{sel}\"\n\n"
              "Write 3 flashcards that test understanding of this passage. Use exactly this format:\n"
              "Q: question\nA: short answer\n\nQ: ...\nA: ..."),
    "summary": ("Sources from the paper \"{title}\":\n{ctx}\n\nSummarise the paper: the problem, the key idea, "
                "the main result, and one limitation. Use 4 short bullet points and cite sources."),
}


def build_messages(mode: str, question: str, sources: list[dict], sel: str = "", title: str = "", page: int = 0):
    ctx = "\n".join(f"[{i}] ({s['title']}{', p. ' + str(s['page']) if s['page'] else ''}) {s['text']}"
                    for i, s in enumerate(sources, 1)) or "(none)"
    user = PROMPTS.get(mode, PROMPTS["ask"]).format(ctx=ctx, q=question, sel=sel[:1500], title=title, page=page)
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]


def stream_answer(messages: list[dict], max_tokens: int = 320):
    """Yield text pieces as the model writes them: the laptop's model when linked, else the tablet's."""
    lap = laptop()
    if lap:
        wrote = False
        try:
            for piece in _stream(LAPTOP_PORT, messages, max_tokens * 2, lap):
                wrote = True
                yield piece
            return
        except Exception:  # noqa: BLE001  laptop went away: fall back to the tablet unless we already answered
            _lap["at"] = 0.0
            if wrote:
                raise RuntimeError("The laptop disconnected in the middle of the answer")
    ensure_model()
    yield from _stream(PORT, messages, max_tokens, None)


def _stream(port: int, messages: list[dict], max_tokens: int, model: str | None):
    body = {"messages": messages, "stream": True, "temperature": 0.2, "max_tokens": max_tokens,
            "chat_template_kwargs": {"enable_thinking": False}}
    if model:
        body["model"] = model
    req = urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        for line in r:
            line = line.strip()
            if not line.startswith(b"data:") or line.endswith(b"[DONE]"):
                continue
            try:
                delta = json.loads(line[5:])["choices"][0]["delta"].get("content")
            except (ValueError, KeyError, IndexError):
                continue
            if delta:
                state["last_used"] = time.time()
                yield delta
