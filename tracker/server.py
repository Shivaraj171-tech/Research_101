#!/usr/bin/env python3
"""PhD tracker: one-page web app served from a spare phone (or any computer).

Standard library only, so it runs on Termux with nothing but `pkg install python`.

    python tracker/server.py                 # serves on 0.0.0.0:8765
    PHD_PORT=9000 python tracker/server.py   # another port

Environment variables (all optional):
    PHD_PORT       port to listen on (default 8765)
    PHD_HOST       address to bind (default 0.0.0.0)
    PHD_DB         SQLite file (default tracker/data/phd.sqlite3, git-ignored)
    PHD_REPO       GitHub repo for milestones/issues (default Shivaraj171-tech/Research_101)
    GITHUB_TOKEN   token that can read issues of PHD_REPO (needed for a private repo)
    PHD_BACKUP_DIR folder for daily database backups (default tracker/backups)
    PHD_BACKUP_KEEP number of daily backups to keep (default 30)
    PHD_PDF_DIR    folder of downloaded PDFs, one subfolder per library folder
                   (default library/pdfs; the Termux script uses ~/storage/shared/PhD-papers)
    PHD_RUNNER     how to run stage0/ and sim/ scripts, with {repo} and {script} placeholders
                   (default: this Python). On Termux, numpy/scipy live in Debian, so the start
                   script sets: proot-distro login debian --bind {repo}:{repo} -- sh -c 'cd {repo} && python3 {script}'
"""

from __future__ import annotations

import csv
import datetime as dt
import json
import mimetypes
import os
import re
import shlex
import sqlite3
import subprocess
import sys
import threading
import urllib.error
import urllib.request
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
import learn  # noqa: E402  (tracker/learn.py)

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent
STATIC = HERE / "static"
DB_PATH = Path(os.environ.get("PHD_DB", HERE / "data" / "phd.sqlite3"))
LIBRARY_CSV = REPO_ROOT / "library" / "library.csv"
BACKUP_DIR = Path(os.environ.get("PHD_BACKUP_DIR", HERE / "backups"))
BACKUP_KEEP = int(os.environ.get("PHD_BACKUP_KEEP", 30))
GH_REPO = os.environ.get("PHD_REPO", "Shivaraj171-tech/Research_101")
TEXTBOOKS_CSV = REPO_ROOT / "library" / "textbooks.csv"
PDF_DIR = Path(os.environ.get("PHD_PDF_DIR", REPO_ROOT / "library" / "pdfs")).expanduser()
RUNNER = os.environ.get("PHD_RUNNER", "")
DOCS_DIR = REPO_ROOT / "docs"
# Repo folders the page may read files from (docs, explainer pages and their assets, sim plots).
REPO_FILES = ("docs", "explainers", "assets", "sim/results", "stage0", "library", "paper")
RUN_DIRS = ("stage0", "sim")

SCHEMA = """
CREATE TABLE IF NOT EXISTS log (
    id INTEGER PRIMARY KEY,
    day TEXT NOT NULL,            -- YYYY-MM-DD
    minutes INTEGER NOT NULL DEFAULT 0,
    tag TEXT NOT NULL DEFAULT '',
    text TEXT NOT NULL,
    created TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS log_day ON log(day);

CREATE TABLE IF NOT EXISTS papers (
    id INTEGER PRIMARY KEY,
    folder TEXT, priority TEXT, title TEXT UNIQUE, authors TEXT, year TEXT,
    venue TEXT, url TEXT, identifier TEXT, tag TEXT, why TEXT,
    status TEXT NOT NULL DEFAULT 'to-read',   -- to-read | reading | done
    notes TEXT NOT NULL DEFAULT '',
    updated TEXT
);

CREATE TABLE IF NOT EXISTS deadlines (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    due TEXT NOT NULL,            -- YYYY-MM-DD
    note TEXT NOT NULL DEFAULT '',
    done INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS theorems (
    id INTEGER PRIMARY KEY,
    name TEXT UNIQUE NOT NULL,
    status TEXT NOT NULL DEFAULT 'open',      -- open | sketch | checked | proved
    note TEXT NOT NULL DEFAULT '',
    updated TEXT
);

CREATE TABLE IF NOT EXISTS kv (k TEXT PRIMARY KEY, v TEXT NOT NULL);

CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY,
    script TEXT NOT NULL,
    args TEXT NOT NULL DEFAULT '',
    started TEXT NOT NULL,
    finished TEXT,
    rc INTEGER,
    output TEXT NOT NULL DEFAULT ''
);
"""

# Seed values. Dates come from docs/07-venues-and-roadmap.md (checked 29 Nov 2026);
# re-check them on the venue sites before relying on them.
SEED_DEADLINES = [
    ("IPCAI 2027 long abstract", "2027-01-15", "docs/07: verify on the IPCAI site"),
    ("IROS / CASE 2027 submission", "2027-03-01", "docs/07: only if results are ready"),
    ("RSS 2027 final paper", "2027-04-16", "sonata-groot camera-ready; apply docs/14 fixes"),
]
SEED_THEOREMS = [
    ("Prop 2", "open", "Revised after speckle simulation (sim/prop2_*)."),
    ("Thm 3", "open", "SPRT compression trade-off (sim/thm3_sprt.py)."),
    ("Thm 4", "open", "Shield; claim 3 recovery constant still open (issue #5)."),
]

_db_lock = threading.Lock()


def now() -> str:
    return dt.datetime.now().isoformat(timespec="seconds")


def connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB_PATH, check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA foreign_keys=ON")
    return con


def init_db(con: sqlite3.Connection) -> None:
    con.executescript(SCHEMA)
    if con.execute("SELECT COUNT(*) FROM deadlines").fetchone()[0] == 0:
        con.executemany("INSERT INTO deadlines(title, due, note) VALUES (?,?,?)", SEED_DEADLINES)
    for name, status, note in SEED_THEOREMS:
        con.execute(
            "INSERT OR IGNORE INTO theorems(name, status, note, updated) VALUES (?,?,?,?)",
            (name, status, note, now()),
        )
    cols = {r[1] for r in con.execute("PRAGMA table_info(theorems)")}
    if "body" not in cols:  # v2: a page per theorem (statement, proof notes, open steps)
        con.execute("ALTER TABLE theorems ADD COLUMN body TEXT NOT NULL DEFAULT ''")
    import_library(con)
    con.commit()
    learn.init(con, REPO_ROOT)


def import_library(con: sqlite3.Connection) -> int:
    """Add any paper in library/library.csv that is not in the database yet.

    Existing rows keep their status and notes; catalogue fields are refreshed.
    """
    if not LIBRARY_CSV.exists():
        return 0
    added = 0
    with LIBRARY_CSV.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            title = (r.get("title") or "").strip()
            if not title:
                continue
            vals = (
                r.get("folder", ""), r.get("priority", ""), r.get("authors", ""),
                r.get("year", ""), r.get("venue", ""), r.get("url", ""),
                r.get("identifier", ""), r.get("tag", ""), r.get("why_it_matters", ""),
            )
            cur = con.execute(
                "UPDATE papers SET folder=?, priority=?, authors=?, year=?, venue=?, url=?,"
                " identifier=?, tag=?, why=? WHERE title=?",
                (*vals, title),
            )
            if cur.rowcount == 0:
                con.execute(
                    "INSERT INTO papers(folder, priority, authors, year, venue, url, identifier,"
                    " tag, why, title) VALUES (?,?,?,?,?,?,?,?,?,?)",
                    (*vals, title),
                )
                added += 1
    return added


# ---------------------------------------------------------------- backups

def backup_once(con: sqlite3.Connection) -> Path:
    """Write today's consistent copy of the database (SQLite online backup API)."""
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    dest = BACKUP_DIR / f"phd-{dt.date.today().isoformat()}.sqlite3"
    with _db_lock:
        out = sqlite3.connect(dest)
        con.backup(out)
        out.close()
    old = sorted(BACKUP_DIR.glob("phd-*.sqlite3"))[:-BACKUP_KEEP]
    for f in old:
        f.unlink()
    return dest


def backup_loop(con: sqlite3.Connection) -> None:
    while True:
        try:
            print(f"backup written: {backup_once(con)}", flush=True)
        except Exception as e:  # noqa: BLE001
            print(f"backup failed: {e}", flush=True)
        threading.Event().wait(6 * 3600)  # every 6 h; one file per day, overwritten


# ---------------------------------------------------------------- GitHub sync

def github_get(path: str):
    req = urllib.request.Request(
        f"https://api.github.com/repos/{GH_REPO}/{path}",
        headers={"Accept": "application/vnd.github+json", "User-Agent": "phd-tracker"},
    )
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.load(resp)


def sync_github(con: sqlite3.Connection) -> dict:
    """Fetch milestones and issues; cache them so the dashboard works offline."""
    milestones = github_get("milestones?state=all&per_page=100")
    issues = []
    page = 1
    while True:
        batch = github_get(f"issues?state=all&per_page=100&page={page}")
        issues += [i for i in batch if "pull_request" not in i]
        if len(batch) < 100:
            break
        page += 1
    data = {
        "synced": now(),
        "milestones": [
            {"number": m["number"], "title": m["title"], "due": m.get("due_on"),
             "open": m["open_issues"], "closed": m["closed_issues"], "url": m["html_url"]}
            for m in sorted(milestones, key=lambda m: m["number"])
        ],
        "issues": [
            {"number": i["number"], "title": i["title"], "state": i["state"], "url": i["html_url"],
             "milestone": (i.get("milestone") or {}).get("number")}
            for i in sorted(issues, key=lambda i: i["number"])
        ],
    }
    con.execute("INSERT OR REPLACE INTO kv(k, v) VALUES ('github', ?)", (json.dumps(data),))
    con.commit()
    return data


# ---------------------------------------------------------------- library

def safe_name(text: str, limit: int = 80) -> str:
    """Same file naming as papers/download_papers.py."""
    return re.sub(r"[^A-Za-z0-9]+", "_", text).strip("_")[:limit] or "paper"


def local_pdfs() -> list[dict]:
    if not PDF_DIR.is_dir():
        return []
    return [{"path": p.relative_to(PDF_DIR).as_posix(), "folder": p.parent.name,
             "name": p.stem, "mb": round(p.stat().st_size / 1e6, 1)}
            for p in sorted(PDF_DIR.rglob("*.pdf"))]


def pdf_for(folder: str, title: str, year: str, pdfs_by_key: dict) -> str | None:
    key = safe_name(title).lower()
    for cand in (f"{folder}/{year}_{key}", f"00-textbooks/{key}"):
        if cand in pdfs_by_key:
            return pdfs_by_key[cand]
    short = key[:40]  # files saved with a different length cap
    for k, v in pdfs_by_key.items():
        if k.startswith(f"{folder}/") and short and short in k:
            return v
    return None


def textbooks() -> list[dict]:
    if not TEXTBOOKS_CSV.exists():
        return []
    with TEXTBOOKS_CSV.open(newline="", encoding="utf-8") as f:
        return [dict(r) for r in csv.DictReader(f)]


def doc_list() -> list[dict]:
    out = []
    for p in sorted(DOCS_DIR.rglob("*.md")):
        first = next((ln.lstrip("# ").strip() for ln in p.read_text(encoding="utf-8").splitlines()
                      if ln.startswith("#")), p.stem)
        out.append({"path": p.relative_to(REPO_ROOT).as_posix(), "title": first})
    return out


def search_docs(q: str, limit: int = 40) -> list[dict]:
    """Case-insensitive search through docs/*.md, at most one hit per section."""
    q = q.lower().strip()
    if len(q) < 2:
        return []
    hits = []
    for p in sorted(DOCS_DIR.rglob("*.md")):
        section, done = "", False
        for ln in p.read_text(encoding="utf-8").splitlines():
            if ln.startswith("#"):
                section, done = ln.lstrip("# ").strip(), False
            elif not done and q in ln.lower():
                i = ln.lower().index(q)
                hits.append({"path": p.relative_to(REPO_ROOT).as_posix(), "section": section,
                             "snippet": ln[max(0, i - 80): i + 120].strip()})
                done = True
                if len(hits) >= limit:
                    return hits
    return hits


def scripts() -> list[dict]:
    out = []
    for d in RUN_DIRS:
        for p in sorted((REPO_ROOT / d).glob("*.py")):
            if p.name in ("common.py", "__init__.py"):
                continue
            doc = ""
            for ln in p.read_text(encoding="utf-8").splitlines()[:15]:
                s = ln.strip().strip('"').strip("'").strip()
                if s and not s.startswith(("#!", "import", "from", "#")):
                    doc = s
                    break
            out.append({"script": f"{d}/{p.name}", "doc": doc[:160]})
    return out


def run_script(con: sqlite3.Connection, script: str, args: str) -> int:
    allowed = {s["script"] for s in scripts()}
    if script not in allowed:
        raise ValueError("unknown script")
    argv = shlex.split(args or "")
    target = " ".join(shlex.quote(a) for a in [script, *argv])
    if RUNNER:
        cmd = shlex.split(RUNNER.replace("{repo}", str(REPO_ROOT)).replace("{script}", target))
    else:
        cmd = [sys.executable, script, *argv]
    with _db_lock:
        cur = con.execute("INSERT INTO runs(script, args, started) VALUES (?,?,?)",
                          (script, args or "", now()))
        con.commit()
    run_id = cur.lastrowid

    def work():
        try:
            p = subprocess.run(cmd, cwd=REPO_ROOT, capture_output=True, text=True, timeout=1800,
                               env={**os.environ, "MPLBACKEND": "Agg"})
            out, rc = (p.stdout + ("\n" + p.stderr if p.stderr else "")), p.returncode
        except subprocess.TimeoutExpired:
            out, rc = "stopped after 30 minutes", -1
        except Exception as e:  # noqa: BLE001
            out, rc = f"could not start: {e}", -1
        with _db_lock:
            con.execute("UPDATE runs SET finished=?, rc=?, output=? WHERE id=?",
                        (now(), rc, out[-200_000:], run_id))
            con.commit()

    threading.Thread(target=work, daemon=True).start()
    return run_id


def result_images() -> list[str]:
    out = []
    for d in ("sim/results", "stage0/results"):
        base = REPO_ROOT / d
        if base.is_dir():
            out += [p.relative_to(REPO_ROOT).as_posix() for p in sorted(base.glob("*.png"))]
    return out


# ---------------------------------------------------------------- HTTP

class Handler(BaseHTTPRequestHandler):
    server_version = "PhDTracker/2"
    con: sqlite3.Connection  # set in main()

    # --- helpers
    def log_message(self, fmt, *args):  # quieter console
        pass

    def send_json(self, obj, status=HTTPStatus.OK):
        body = json.dumps(obj).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def read_json(self) -> dict:
        n = int(self.headers.get("Content-Length") or 0)
        if n > 1_000_000:
            raise ValueError("body too large")
        return json.loads(self.rfile.read(n) or b"{}")

    def rows(self, sql, args=()):
        return [dict(r) for r in self.con.execute(sql, args).fetchall()]

    # --- static files
    def serve_static(self, rel: str):
        if rel in ("", "/"):
            rel = "index.html"
        path = (STATIC / rel.lstrip("/")).resolve()
        if STATIC not in path.parents or not path.is_file():
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        ctype = {
            ".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
            ".css": "text/css; charset=utf-8", ".svg": "image/svg+xml",
            ".webmanifest": "application/manifest+json", ".png": "image/png",
        }.get(path.suffix, "application/octet-stream")
        body = path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def serve_file(self, base: Path, rel: str, allowed=None):
        rel = unquote(rel).lstrip("/")
        if allowed and not any(rel == a or rel.startswith(a + "/") for a in allowed):
            return self.send_error(HTTPStatus.NOT_FOUND)
        path = (base / rel).resolve()
        if base.resolve() not in path.parents or not path.is_file():
            return self.send_error(HTTPStatus.NOT_FOUND)
        ctype = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        if path.suffix == ".md":
            ctype = "text/plain"
        if ctype.startswith("text/") or ctype.endswith(("javascript", "json")):
            ctype += "; charset=utf-8"
        size = path.stat().st_size
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(size))
        self.send_header("Cache-Control", "max-age=3600")
        self.end_headers()
        with path.open("rb") as f:
            while chunk := f.read(1 << 16):
                self.wfile.write(chunk)

    # --- routing
    def do_GET(self):
        u = urlparse(self.path)
        if u.path.startswith("/pdf/"):
            return self.serve_file(PDF_DIR, u.path[5:])
        if u.path.startswith("/repo/"):
            return self.serve_file(REPO_ROOT, u.path[6:], REPO_FILES)
        if not u.path.startswith("/api/"):
            return self.serve_static(u.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        with _db_lock:
            try:
                self.route_get(u.path, q)
            except Exception as e:  # noqa: BLE001
                self.send_json({"error": str(e)}, HTTPStatus.INTERNAL_SERVER_ERROR)

    def do_POST(self):
        u = urlparse(self.path)
        if u.path == "/api/run":
            try:
                b = self.read_json()
                return self.send_json({"id": run_script(self.con, b["script"], b.get("args", ""))})
            except (ValueError, KeyError) as e:
                return self.send_json({"error": str(e)}, HTTPStatus.BAD_REQUEST)
        with _db_lock:
            try:
                self.route_post(u.path, self.read_json())
            except (ValueError, KeyError) as e:
                self.send_json({"error": str(e)}, HTTPStatus.BAD_REQUEST)
            except urllib.error.URLError as e:
                self.send_json({"error": f"GitHub: {e}"}, HTTPStatus.BAD_GATEWAY)
            except Exception as e:  # noqa: BLE001
                self.send_json({"error": str(e)}, HTTPStatus.INTERNAL_SERVER_ERROR)

    def route_get(self, path, q):
        if path == "/api/dashboard":
            gh = self.con.execute("SELECT v FROM kv WHERE k='github'").fetchone()
            today = dt.date.today()
            week_ago = (today - dt.timedelta(days=6)).isoformat()
            streak, d = 0, today
            days = {r[0] for r in self.con.execute("SELECT DISTINCT day FROM log")}
            if today.isoformat() not in days:
                d = today - dt.timedelta(days=1)
            while d.isoformat() in days:
                streak += 1
                d -= dt.timedelta(days=1)
            reading = {r["status"]: r["n"] for r in self.rows(
                "SELECT status, COUNT(*) n FROM papers GROUP BY status")}
            return self.send_json({
                "today": today.isoformat(),
                "github": json.loads(gh[0]) if gh else None,
                "deadlines": self.rows("SELECT * FROM deadlines ORDER BY done, due"),
                "theorems": self.rows("SELECT * FROM theorems ORDER BY id"),
                "reading": reading,
                "week_minutes": self.con.execute(
                    "SELECT COALESCE(SUM(minutes),0) FROM log WHERE day>=?", (week_ago,)
                ).fetchone()[0],
                "streak": streak,
                "learn": learn.stats(self.con),
                "next_paper": (self.rows(
                    "SELECT id, title, url, status, why FROM papers WHERE status='reading'"
                    " ORDER BY updated DESC LIMIT 1") or self.rows(
                    "SELECT id, title, url, status, why FROM papers WHERE status='to-read'"
                    " ORDER BY length(priority) DESC, folder, id LIMIT 1") or [None])[0],
            })
        if path == "/api/log":
            limit = min(int(q.get("limit", 200)), 2000)
            return self.send_json(self.rows(
                "SELECT * FROM log ORDER BY day DESC, id DESC LIMIT ?", (limit,)))
        if path == "/api/papers":
            return self.send_json(self.rows(
                "SELECT * FROM papers ORDER BY folder, priority DESC, title"))
        if path == "/api/library":
            pdfs = local_pdfs()
            by_key = {p["path"][:-4].lower(): p["path"] for p in pdfs}
            papers = self.rows("SELECT * FROM papers ORDER BY folder, priority DESC, title")
            for p in papers:
                p["pdf"] = pdf_for(p["folder"] or "", p["title"], p["year"] or "", by_key)
            books = textbooks()
            for b in books:
                b["pdf"] = pdf_for("00-textbooks", b["title"], "", by_key)
            linked = {p["pdf"] for p in papers + books if p["pdf"]}
            return self.send_json({
                "papers": papers, "textbooks": books, "docs": doc_list(),
                "other_pdfs": [p for p in pdfs if p["path"] not in linked],
                "pdf_dir": str(PDF_DIR), "pdf_count": len(pdfs),
                "explainers": (REPO_ROOT / "explainers" / "index.html").exists(),
            })
        if path == "/api/search":
            return self.send_json({"docs": search_docs(q.get("q", ""))})
        if path == "/api/learn/stats":
            return self.send_json(learn.stats(self.con))
        if path == "/api/learn/queue":
            return self.send_json(learn.queue(self.con, q.get("deck") or None))
        if path == "/api/learn/quiz":
            return self.send_json(learn.quiz(self.con, min(int(q.get("n", 10)), 50), q.get("deck") or None))
        if path == "/api/learn/decks":
            return self.send_json(learn.decks(self.con))
        if path == "/api/learn/gaps":
            return self.send_json(learn.gaps(self.con))
        if path == "/api/learn/explanations":
            return self.send_json(self.rows(
                "SELECT * FROM explanations ORDER BY created DESC LIMIT 200"))
        if path == "/api/learn/cards":
            rows = self.rows("SELECT * FROM cards WHERE deck=? ORDER BY id", (q.get("deck", ""),))
            for r in rows:
                r["options"] = json.loads(r["options"] or "[]")
            return self.send_json(rows)
        if path == "/api/research":
            return self.send_json({
                "theorems": self.rows("SELECT * FROM theorems ORDER BY id"),
                "scripts": scripts(),
                "runs": self.rows("SELECT id, script, args, started, finished, rc,"
                                  " substr(output, -4000) AS tail FROM runs ORDER BY id DESC LIMIT 30"),
                "images": result_images(),
                "runner": RUNNER or sys.executable,
            })
        if path == "/api/run":
            r = self.con.execute("SELECT * FROM runs WHERE id=?", (int(q["id"]),)).fetchone()
            return self.send_json(dict(r) if r else {})
        if path == "/api/export":
            out = {t: self.rows(f"SELECT * FROM {t}")
                   for t in ("log", "papers", "deadlines", "theorems", "cards", "reviews",
                             "explanations", "runs")}
            out["exported"] = now()
            return self.send_json(out)
        self.send_json({"error": "not found"}, HTTPStatus.NOT_FOUND)

    def route_post(self, path, b):
        c = self.con
        if path == "/api/log":
            text = str(b["text"]).strip()
            if not text:
                raise ValueError("text is empty")
            day = b.get("day") or dt.date.today().isoformat()
            dt.date.fromisoformat(day)
            cur = c.execute(
                "INSERT INTO log(day, minutes, tag, text, created) VALUES (?,?,?,?,?)",
                (day, max(0, int(b.get("minutes") or 0)), str(b.get("tag", ""))[:40], text, now()))
            c.commit()
            return self.send_json({"id": cur.lastrowid})
        if path == "/api/log/delete":
            c.execute("DELETE FROM log WHERE id=?", (int(b["id"]),))
            c.commit()
            return self.send_json({"ok": True})
        if path == "/api/papers/update":
            status = b.get("status")
            if status not in (None, "to-read", "reading", "done"):
                raise ValueError("bad status")
            c.execute(
                "UPDATE papers SET status=COALESCE(?, status), notes=COALESCE(?, notes), updated=?"
                " WHERE id=?",
                (status, b.get("notes"), now(), int(b["id"])))
            c.commit()
            return self.send_json({"ok": True})
        if path == "/api/papers/reimport":
            added = import_library(c)
            c.commit()
            return self.send_json({"added": added})
        if path == "/api/deadlines":
            dt.date.fromisoformat(b["due"])
            if b.get("id"):
                c.execute("UPDATE deadlines SET title=?, due=?, note=?, done=? WHERE id=?",
                          (b["title"], b["due"], b.get("note", ""), int(bool(b.get("done"))),
                           int(b["id"])))
            else:
                c.execute("INSERT INTO deadlines(title, due, note) VALUES (?,?,?)",
                          (b["title"], b["due"], b.get("note", "")))
            c.commit()
            return self.send_json({"ok": True})
        if path == "/api/deadlines/delete":
            c.execute("DELETE FROM deadlines WHERE id=?", (int(b["id"]),))
            c.commit()
            return self.send_json({"ok": True})
        if path == "/api/theorems":
            if b.get("status") not in ("open", "sketch", "checked", "proved"):
                raise ValueError("bad status")
            c.execute("UPDATE theorems SET status=?, note=?, body=COALESCE(?, body), updated=?"
                      " WHERE id=?",
                      (b["status"], b.get("note", ""), b.get("body"), now(), int(b["id"])))
            c.commit()
            return self.send_json({"ok": True})
        if path == "/api/theorems/add":
            name = str(b["name"]).strip()
            if not name:
                raise ValueError("name is empty")
            c.execute("INSERT OR IGNORE INTO theorems(name, status, note, updated) VALUES (?,?,?,?)",
                      (name, "open", "", now()))
            c.commit()
            return self.send_json({"ok": True})
        if path == "/api/learn/review":
            return self.send_json(learn.review(c, int(b["id"]), int(b["grade"])))
        if path == "/api/learn/card":
            front, back = str(b.get("front", "")).strip(), str(b.get("back", "")).strip()
            deck = str(b.get("deck") or "My cards").strip()[:80]
            if not front:
                raise ValueError("front is empty")
            if b.get("id"):
                c.execute("UPDATE cards SET deck=?, front=?, back=? WHERE id=?",
                          (deck, front, back, int(b["id"])))
            else:
                c.execute("INSERT INTO cards(deck, kind, front, back, created) VALUES (?,?,?,?,?)",
                          (deck, "basic", front, back, now()))
            c.commit()
            return self.send_json({"ok": True})
        if path == "/api/learn/suspend":
            c.execute("UPDATE cards SET suspended=? WHERE id=?",
                      (int(bool(b.get("suspended", True))), int(b["id"])))
            c.commit()
            return self.send_json({"ok": True})
        if path == "/api/learn/explain":
            text = str(b.get("text", "")).strip()
            if not text:
                raise ValueError("text is empty")
            if b.get("rating") not in ("", None, "got-it", "partly", "missed"):
                raise ValueError("bad rating")
            pid = b.get("paper_id")
            cur = c.execute(
                "INSERT INTO explanations(topic, paper_id, text, rating, created) VALUES (?,?,?,?,?)",
                (str(b.get("topic", ""))[:300], int(pid) if pid else None, text,
                 b.get("rating") or "", now()))
            c.commit()
            return self.send_json({"id": cur.lastrowid})
        if path == "/api/learn/explain/rate":
            c.execute("UPDATE explanations SET rating=? WHERE id=?", (b["rating"], int(b["id"])))
            c.commit()
            return self.send_json({"ok": True})
        if path == "/api/learn/settings":
            n = max(0, min(100, int(b["new_per_day"])))
            c.execute("INSERT OR REPLACE INTO kv(k, v) VALUES ('new_per_day', ?)", (str(n),))
            c.commit()
            return self.send_json({"ok": True})
        if path == "/api/learn/reseed":
            return self.send_json({"added": learn.seed(c, REPO_ROOT)})
        if path == "/api/github/sync":
            return self.send_json(sync_github(c))
        self.send_json({"error": "not found"}, HTTPStatus.NOT_FOUND)


def main():
    con = connect()
    init_db(con)
    Handler.con = con
    threading.Thread(target=backup_loop, args=(con,), daemon=True).start()
    host = os.environ.get("PHD_HOST", "0.0.0.0")
    port = int(os.environ.get("PHD_PORT", 8765))
    srv = ThreadingHTTPServer((host, port), Handler)
    print(f"PhD tracker on http://{host}:{port}  (db: {DB_PATH})", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
