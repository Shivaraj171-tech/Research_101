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
import hashlib
import json
import mimetypes
import os
import re
import shutil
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
from urllib.parse import parse_qs, quote, unquote, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
import assistant
import power
import research
import writing
import planner
import medicine
import calendar_view
import transfer
import storage
import laptopkeys
import bridge
import anki
import sketches
import auth
import alerts
import citations
import decks
import present
import voice
import ipaddress
import inbox
import learn  # noqa: E402  (tracker/learn.py)

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent
STATIC = HERE / "static"
DB_PATH = Path(os.environ.get("PHD_DB", HERE / "data" / "phd.sqlite3"))
INDEX_PATH = DB_PATH.with_name("search.sqlite3")   # assistant's passage index (rebuildable, not backed up)
LIBRARY_CSV = REPO_ROOT / "library" / "library.csv"
BACKUP_DIR = Path(os.environ.get("PHD_BACKUP_DIR", HERE / "backups"))
BACKUP_KEEP = int(os.environ.get("PHD_BACKUP_KEEP", 30))
GH_REPO = os.environ.get("PHD_REPO", "Shivaraj171-tech/Research_101")
TEXTBOOKS_CSV = REPO_ROOT / "library" / "textbooks.csv"
VOICE_DIR = DB_PATH.parent / "voice"
PDF_DIR = Path(os.environ.get("PHD_PDF_DIR", REPO_ROOT / "library" / "pdfs")).expanduser()
RUNNER = os.environ.get("PHD_RUNNER", "")
# --- security: only this device may use the platform (see README "Security")
ALLOWED_HOSTS = {"localhost", "127.0.0.1", "[::1]"} | {
    h.strip().lower() for h in os.environ.get("PHD_ALLOWED_HOSTS", "").split(",") if h.strip()}
# Laptop/PC over home Wi-Fi: off unless PHD_LAN=1 (then other devices must sign in; see auth.py)
LAN = os.environ.get("PHD_LAN") == "1"
PC_COPY = os.environ.get("PHD_PC_COPY", "")     # set by lumen_pc.py serve: the time of the copy
PUBLIC_PATHS = {"/login.html", "/login.js", "/style.css", "/icon.svg", "/manifest.webmanifest", "/api/login"}


def lan_ip() -> str:
    """This device's address on the local network (no packet is sent)."""
    import socket
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sk:
            sk.connect(("10.255.255.255", 1))
            return sk.getsockname()[0]
    except OSError:
        return ""


CSP = ("default-src 'self'; script-src 'self' 'wasm-unsafe-eval'; style-src 'self' 'unsafe-inline'; "
       "img-src 'self' data: blob:; font-src 'self' data:; worker-src 'self' blob:; connect-src 'self'; "
       "object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'")

# --- maintenance commands the System page may start (Termux scripts in $PREFIX/bin)
MAINT = {
    "update": ("phd-sync", "Get the latest platform from GitHub (and send yours)"),
    "backup": ("lumen-backup", "Back up your notes, highlights and PDFs now (also every Sunday)"),
    "upgrade": ("phd-upgrade", "Upgrade Termux and Debian packages"),
    "build-os": ("phd-os-build", "Rebuild the Lumen OS app on the tablet, then install it"),
}
MAINT_LOG = Path.home() / "phd-maint.log"
_maint = {"running": None, "started": None, "rc": None}

DEFAULT_DISCOVER = ("control barrier function, conformal prediction, robotic ultrasound, vascular access, "
                    "contact-rich manipulation, safe reinforcement learning, vision-language-action, "
                    "world model, active sensing, trauma ultrasound, FAST exam, hemorrhage detection, "
                    "ultrasound segmentation")
DOCS_DIR = REPO_ROOT / "docs"
# Repo folders the page may read files from (docs, explainer pages and their assets, sim plots).
REPO_FILES = ("docs", "explainers", "assets", "sim/results", "stage0", "library", "paper", "tracker/courses")
COURSES_DIR = HERE / "courses"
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

CREATE TABLE IF NOT EXISTS annotations (
    id INTEGER PRIMARY KEY,
    doc TEXT NOT NULL,                       -- PDF path relative to PHD_PDF_DIR
    paper_id INTEGER,
    page INTEGER NOT NULL,                   -- 1-based
    kind TEXT NOT NULL DEFAULT 'highlight',  -- highlight | note
    color TEXT NOT NULL DEFAULT 'yellow',
    text TEXT NOT NULL DEFAULT '',           -- the highlighted words
    note TEXT NOT NULL DEFAULT '',           -- your comment
    rects TEXT NOT NULL DEFAULT '[]',        -- JSON [[x,y,w,h], ...] as fractions of the page
    created TEXT NOT NULL,
    updated TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS annotations_doc ON annotations(doc, page);

CREATE TABLE IF NOT EXISTS reading_pos (
    doc TEXT PRIMARY KEY,
    paper_id INTEGER,
    page INTEGER NOT NULL,
    pages INTEGER NOT NULL DEFAULT 0,
    updated TEXT NOT NULL
);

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
    con.executescript(research.SCHEMA)
    con.executescript(writing.SCHEMA)
    con.executescript(planner.SCHEMA)
    writing.seed(con, REPO_ROOT)
    con.executescript(calendar_view.SCHEMA)
    con.executescript(sketches.SCHEMA)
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
    folder = folder.lower()          # pdfs_by_key keys are lower-case paths
    for cand in (f"{folder}/{year}_{key}", f"00-textbooks/{key}"):
        if cand in pdfs_by_key:
            return pdfs_by_key[cand]
    short = key[:40]  # files saved with a different length cap
    for k, v in pdfs_by_key.items():
        if k.startswith(f"{folder}/") and short and short in k:
            return v
    return None


def _git(*args: str) -> str:
    try:
        return subprocess.run(["git", "-C", str(REPO_ROOT), *args], capture_output=True, text=True,
                              timeout=10).stdout.strip()
    except Exception:  # noqa: BLE001
        return ""


def _tail(path: Path, n: int = 40) -> str:
    try:
        return "\n".join(path.read_text(encoding="utf-8", errors="replace").splitlines()[-n:])
    except OSError:
        return ""


def system_info() -> dict:
    gh = shutil.which("gh")
    signed_in = False
    if gh:
        try:
            signed_in = subprocess.run([gh, "auth", "status"], capture_output=True, timeout=15).returncode == 0
        except Exception:  # noqa: BLE001
            pass
    return {
        "commit": _git("log", "-1", "--format=%h %cd %s", "--date=format:%Y-%m-%d %H:%M"),
        "branch": _git("rev-parse", "--abbrev-ref", "HEAD"),
        "behind": _git("rev-list", "--count", "HEAD..@{upstream}") or "?",
        "github": signed_in,
        "host_only": os.environ.get("PHD_HOST", "0.0.0.0") in ("127.0.0.1", "localhost"),
        "tasks": {k: {"label": v[1], "available": bool(shutil.which(v[0]))} for k, v in MAINT.items()},
        "maint": dict(_maint),
        "maint_log": _tail(MAINT_LOG),
        "sync_log": _tail(Path.home() / "phd-sync.log", 12),
        "python": sys.version.split()[0],
    }


def start_maint(task: str) -> dict:
    if task not in MAINT:
        raise ValueError("unknown task")
    exe = shutil.which(MAINT[task][0])
    if not exe:
        raise ValueError(f"{MAINT[task][0]} is not installed on this device")
    if _maint["running"]:
        raise ValueError(f"{_maint['running']} is still running")
    _maint.update(running=task, started=now(), rc=None)

    def work():
        with MAINT_LOG.open("a", encoding="utf-8") as log:
            log.write(f"\n== {now()} {task}\n")
            log.flush()
            try:
                rc = subprocess.run([exe] + (["now"] if task == "update" else []), stdout=log,
                                    stderr=subprocess.STDOUT, timeout=3600).returncode
                if task == "update":  # phd-sync writes its own log; copy its last run here
                    run = _tail(Path.home() / "phd-sync.log", 60).split("\n== ")[-1]
                    log.write(run.split("\n", 1)[-1] + "\n")
            except Exception as e:  # noqa: BLE001
                log.write(f"failed: {e}\n")
                rc = -1
        _maint.update(running=None, rc=rc)

    threading.Thread(target=work, daemon=True).start()
    return {"started": task}


def paper_titles(con) -> dict:
    """PDF path -> paper title, for nicer source names in the assistant."""
    by_key = {p["path"][:-4].lower(): p["path"] for p in local_pdfs()}
    out = {}
    for folder, title, year in con.execute("SELECT folder, title, year FROM papers"):
        pdf = pdf_for(folder or "", title, year or "", by_key)
        if pdf:
            out[pdf] = title
    return out


def reindex(con) -> None:
    """Refresh the assistant's search index in the background."""
    with _db_lock:
        titles = paper_titles(con)
    docs = [d["path"] for d in doc_list()] + [
        p.relative_to(REPO_ROOT).as_posix() for p in sorted(COURSES_DIR.rglob("*.md"))]
    threading.Thread(target=assistant.build_index, args=(DB_PATH, INDEX_PATH, PDF_DIR, REPO_ROOT, docs, titles),
                     daemon=True).start()


def with_pdf(paper: dict | None) -> dict | None:
    """Add the local PDF path (if downloaded) to a papers row."""
    if paper:
        by_key = {p["path"][:-4].lower(): p["path"] for p in local_pdfs()}
        paper["pdf"] = pdf_for(paper.get("folder") or "", paper["title"], paper.get("year") or "", by_key)
    return paper


def textbooks() -> list[dict]:
    if not TEXTBOOKS_CSV.exists():
        return []
    with TEXTBOOKS_CSV.open(newline="", encoding="utf-8") as f:
        return [dict(r) for r in csv.DictReader(f)]


def courses(con) -> list[dict]:
    """Courses in tracker/courses/<slug>/course.json, with the lessons you've ticked off."""
    out = []
    for f in sorted(COURSES_DIR.glob("*/course.json")):
        try:
            c = json.loads(f.read_text(encoding="utf-8"))
        except ValueError:
            continue
        slug = f.parent.name
        row = con.execute("SELECT v FROM kv WHERE k=?", (f"course:{slug}",)).fetchone()
        done = set(json.loads(row["v"]) if row else [])
        lessons = [{**ls, "path": f"tracker/courses/{slug}/{ls['file']}", "done": ls["file"] in done}
                   for ls in c.get("lessons", [])]
        deck = f"Course: {c.get('title', slug)}"[:80]
        cards = con.execute("SELECT COUNT(*) FROM cards WHERE deck=?", (deck,)).fetchone()[0]
        out.append({"slug": slug, "title": c.get("title", slug), "subtitle": c.get("subtitle", ""),
                    "lessons": lessons, "quiz": c.get("quiz", []), "deck": deck, "cards": cards})
    return out


def course_cards(con, slug: str) -> int:
    """Turn a course's quiz into flashcards (once per question)."""
    c = next((x for x in courses(con) if x["slug"] == slug), None)
    if not c:
        raise ValueError("no such course")
    have = {r[0] for r in con.execute("SELECT front FROM cards WHERE deck=?", (c["deck"],))}
    n = 0
    for q in c["quiz"]:
        opts = q.get("options") or []
        ans = opts[q["answer"]] if opts and isinstance(q.get("answer"), int) and q["answer"] < len(opts) else ""
        back = "\n\n".join(x for x in (ans, q.get("explain", "")) if x)
        if q["q"] in have or not back:
            continue
        con.execute("INSERT INTO cards(deck, kind, front, back, created) VALUES (?,?,?,?,?)",
                    (c["deck"], "basic", q["q"], back, now()))
        n += 1
    con.commit()
    return n


def doc_list() -> list[dict]:
    out = []
    for p in sorted(DOCS_DIR.rglob("*.md")):
        first = next((ln.lstrip("# ").strip() for ln in p.read_text(encoding="utf-8").splitlines()
                      if ln.startswith("#")), p.stem)
        out.append({"path": p.relative_to(REPO_ROOT).as_posix(), "title": first})
    return out


def search_all(con, q: str) -> dict:
    """Instant search for the home screen: papers, highlights, cards, deadlines, log, explanations."""
    q = q.strip()
    if len(q) < 2:
        return {}
    like = f"%{q}%"
    one = lambda sql, n=6: [dict(r) for r in con.execute(sql + f" LIMIT {n}", (like,) * sql.count("?"))]  # noqa: E731
    by_key = {p["path"][:-4].lower(): p["path"] for p in local_pdfs()}
    papers = one("SELECT id, title, authors, year, folder, status FROM papers WHERE title LIKE ? OR authors LIKE ? OR notes LIKE ?", 8)
    for p in papers:
        p["pdf"] = pdf_for(p["folder"] or "", p["title"], p["year"] or "", by_key)
    return {
        "papers": papers,
        "highlights": one("SELECT a.id, a.doc, a.page, a.text, a.note, p.title FROM annotations a LEFT JOIN papers p"
                          " ON p.id=a.paper_id WHERE a.text LIKE ? OR a.note LIKE ?"),
        "cards": one("SELECT id, deck, front, back FROM cards WHERE front LIKE ? OR back LIKE ?"),
        "deadlines": one("SELECT id, title, due FROM deadlines WHERE done=0 AND (title LIKE ? OR note LIKE ?)"),
        "log": one("SELECT id, day, text FROM log WHERE text LIKE ? ORDER BY day DESC", 4),
        "explanations": one("SELECT id, topic, text FROM explanations WHERE topic LIKE ? OR text LIKE ?", 4),
        "docs": search_docs(q, 4)[:4],
        "notebook": one("SELECT id, day, project, text FROM notebook WHERE text LIKE ? OR project LIKE ? ORDER BY day DESC", 4),
        "meetings": one("SELECT id, day, who, notes FROM meetings WHERE notes LIKE ? OR agenda LIKE ? ORDER BY day DESC", 3),
    }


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

    def end_headers(self):
        # hardening headers on every response
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Security-Policy", CSP)
        super().end_headers()

    def host_ok(self) -> bool:
        """Reject requests addressed to another name (DNS rebinding) or from other devices."""
        host = (self.headers.get("Host") or "").lower()
        name = host.rsplit(":", 1)[0] if not host.endswith("]") else host
        if name in ALLOWED_HOSTS:
            return True
        if LAN:   # a literal private IP (not a DNS name, so no DNS rebinding)
            try:
                if ipaddress.ip_address(name.strip("[]")).is_private:
                    return True
            except ValueError:
                pass
        self.send_error(HTTPStatus.FORBIDDEN, "This platform only answers on this device")
        return False

    def local(self) -> bool:
        return ipaddress.ip_address(self.client_address[0].removeprefix("::ffff:")).is_loopback

    def auth_ok(self, path: str) -> bool:
        """The tablet itself is trusted; other devices need a signed-in session."""
        if self.local() or path in PUBLIC_PATHS:
            return True
        tok = None
        for part in (self.headers.get("Cookie") or "").split(";"):
            k, _, v = part.strip().partition("=")
            if k == "lumen_s":
                tok = v
        with _db_lock:
            if auth.valid(self.con, tok):
                return True
        if self.command == "GET" and not path.startswith("/api/"):
            self.send_response(HTTPStatus.FOUND)
            self.send_header("Location", "/login.html?next=" + quote(self.path, safe=""))
            self.send_header("Content-Length", "0")
            self.end_headers()
        else:
            self.send_json({"error": "sign in first"}, HTTPStatus.UNAUTHORIZED)
        return False

    def post_ok(self, ctype: str = "application/json") -> bool:
        """Block cross-site requests: same-origin Origin (if sent) and the expected body type."""
        origin = self.headers.get("Origin")
        if origin and origin != "null":
            o = urlparse(origin)
            if (o.hostname or "").lower() not in {h.strip("[]") for h in ALLOWED_HOSTS} | ALLOWED_HOSTS:
                self.send_json({"error": "cross-site request blocked"}, HTTPStatus.FORBIDDEN)
                return False
        if not (self.headers.get("Content-Type") or "").startswith(ctype):
            self.send_json({"error": f"expected {ctype}"}, HTTPStatus.UNSUPPORTED_MEDIA_TYPE)
            return False
        return True

    def read_json(self) -> dict:
        n = int(self.headers.get("Content-Length") or 0)
        if n > (20_000_000 if self.path.startswith("/api/sketches") else 1_000_000):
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
            ".mjs": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
            ".svg": "image/svg+xml", ".webmanifest": "application/manifest+json",
            ".png": "image/png", ".wasm": "application/wasm",
        }.get(path.suffix, "application/octet-stream")
        body = path.read_bytes()
        if PC_COPY and path.name == "index.html":      # running on the PC from the tablet copy: say so on every page
            body = body.replace(b"<body>", b'<body><div class="pc-copy-bar">PC copy of your tablet, from '
                                + PC_COPY.encode() + b'. Changes here stay on this PC.</div>', 1)
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "max-age=86400" if "/vendor/" in path.as_posix() else "no-cache")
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
        if not self.host_ok():
            return None
        u = urlparse(self.path)
        if not self.auth_ok(u.path):
            return None
        if u.path in ("/api/thesis/export", "/api/thesis/bib"):     # downloads
            fmt = parse_qs(u.query).get("fmt", ["md"])[0]
            with _db_lock:
                con = self.con
                name, ctype, body = ("refs.bib", "text/x-bibtex; charset=utf-8", writing.bibtex(con)) if u.path.endswith("bib") \
                    else writing.export(con, "tex" if fmt == "tex" else "md")
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Disposition", f'attachment; filename="{name}"')
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            return self.wfile.write(body)
        if u.path.startswith("/sd/"):                  # files on the SD card (Lumen folder)
            try:
                f = storage.file_path(unquote(u.path[4:]))
            except ValueError:
                return self.send_error(HTTPStatus.NOT_FOUND)
            return self.serve_file(f.parent, f.name)
        if u.path.startswith("/pdf/"):
            return self.serve_file(PDF_DIR, u.path[5:])
        if u.path.startswith("/repo/"):
            return self.serve_file(REPO_ROOT, u.path[6:], REPO_FILES)
        if u.path == "/wiki" or u.path.startswith("/wiki/"):   # offline medical library (kiwix-serve)
            code, ctype, body = medicine.proxy(self.path)
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "max-age=86400")
            self.end_headers()
            return self.wfile.write(body)
        if u.path == "/api/present":      # long-poll for the big-screen view (no database)
            v = int(parse_qs(u.query).get("v", ["0"])[0] or 0)
            return self.send_json(present.wait(v) | {"sharing": present.sharing()})
        if u.path == "/api/med/search":   # kiwix full-text search, outside the database lock
            mq = parse_qs(u.query).get("q", [""])[0]
            return self.send_json({"results": medicine.search(mq), "notice": medicine.NOTICE})
        if u.path.startswith("/sketch/"):   # /sketch/<id>.png
            return self.serve_file(DB_PATH.parent / "sketches", u.path[8:])
        if u.path.startswith("/anki/"):     # images from imported Anki decks
            return self.serve_file(DB_PATH.parent / "anki-media", u.path[6:])
        if u.path.startswith("/transfer/"):
            try:
                f = transfer.path_of(unquote(u.path[10:]))
            except ValueError:
                return self.send_error(HTTPStatus.NOT_FOUND)
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", mimetypes.guess_type(f.name)[0] or "application/octet-stream")
            self.send_header("Content-Disposition", f"attachment; filename*=UTF-8''{quote(f.name)}")
            self.send_header("Content-Length", str(f.stat().st_size))
            self.end_headers()
            with f.open("rb") as fh:
                while chunk := fh.read(1 << 20):
                    self.wfile.write(chunk)
            return None
        if u.path == "/api/calendar.ics":
            with _db_lock:
                body = calendar_view.ics(self.con).encode()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/calendar; charset=utf-8")
            self.send_header("Content-Disposition", 'attachment; filename="lumen.ics"')
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            return self.wfile.write(body)
        if u.path == "/api/med/status":
            return self.send_json(medicine.status())
        if not u.path.startswith("/api/"):
            return self.serve_static(u.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        if u.path == "/api/discover":  # network call: keep it outside the database lock
            try:
                return self.discover(q)
            except Exception as e:  # noqa: BLE001
                return self.send_json({"error": f"arXiv: {e}"}, HTTPStatus.BAD_GATEWAY)
        with _db_lock:
            try:
                self.route_get(u.path, q)
            except Exception as e:  # noqa: BLE001
                self.send_json({"error": str(e)}, HTTPStatus.INTERNAL_SERVER_ERROR)

    def do_POST(self):
        if not self.host_ok():
            return None
        u = urlparse(self.path)
        if not self.auth_ok(u.path):
            return None
        if not self.post_ok("application/pdf" if u.path == "/api/papers/pdf" else
                            "application/octet-stream" if u.path == "/api/transfer/upload" else
                            "audio/" if u.path == "/api/voice" else "application/json"):
            return None
        if u.path == "/api/login":
            try:
                with _db_lock:
                    tok = auth.login(self.con, str(self.read_json().get("password", "")))
            except ValueError as e:
                return self.send_json({"error": str(e)}, HTTPStatus.FORBIDDEN)
            body = b'{"ok": true}'
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "application/json")
            self.send_header("Set-Cookie", f"lumen_s={tok}; Path=/; Max-Age={auth.DAYS * 86400}; HttpOnly; SameSite=Lax")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            return self.wfile.write(body)
        if u.path in ("/api/auth/set", "/api/auth/logout-all"):
            if not self.local():
                return self.send_json({"error": "do this on the tablet itself"}, HTTPStatus.FORBIDDEN)
            try:
                with _db_lock:
                    if u.path == "/api/auth/set":
                        auth.set_password(self.con, str(self.read_json().get("password", "")))
                    else:
                        auth.logout_all(self.con)
            except ValueError as e:
                return self.send_json({"error": str(e)}, HTTPStatus.BAD_REQUEST)
            return self.send_json({"ok": True})
        if u.path == "/api/transfer/upload":   # streamed to disk, no DB lock
            try:
                name = unquote(self.headers.get("X-File-Name") or "file")
                got = transfer.receive(self.rfile, int(self.headers.get("Content-Length") or 0), name)
                if self.headers.get("X-Lumen-From") and self.local():     # sent by the laptop's Bridge
                    lib = got["name"].lower().endswith(".pdf") and self.headers.get("X-Lumen-Auto") == "1"
                    bridge.arrived("file", got["name"], "library" if lib else "transfer")
                    if lib:                                               # papers go straight into the Library
                        src = transfer.path_of(got["name"])
                        (PDF_DIR / "Inbox").mkdir(parents=True, exist_ok=True)
                        shutil.move(str(src), str(PDF_DIR / "Inbox" / src.name))
                        return self.import_pdf({"file": f"Inbox/{src.name}"})
                return self.send_json(got)
            except (ValueError, OSError) as e:
                return self.send_json({"error": str(e)}, HTTPStatus.BAD_REQUEST)
        if u.path in ("/api/bridge/send", "/api/bridge/text"):   # to the laptop; can take a while, no DB lock
            try:
                b = self.read_json()
                if u.path.endswith("text"):
                    return self.send_json(bridge.send_text(b.get("text", "")))
                if b.get("pdf"):
                    f = (PDF_DIR / str(b["pdf"]).replace("\\", "/")).resolve()
                    if PDF_DIR.resolve() not in f.parents or not f.is_file():
                        raise ValueError("no such PDF")
                else:
                    f = transfer.path_of(str(b.get("name", "")))
                return self.send_json(bridge.send_file(f))
            except (ValueError, OSError) as e:
                return self.send_json({"error": str(e)}, HTTPStatus.BAD_REQUEST)
        if u.path == "/api/transfer/tolibrary":
            try:
                src = transfer.path_of(self.read_json()["name"])
                if src.suffix.lower() != ".pdf":
                    raise ValueError("only PDFs can go into the library")
                (PDF_DIR / "Inbox").mkdir(parents=True, exist_ok=True)
                dest = PDF_DIR / "Inbox" / src.name
                shutil.move(str(src), str(dest))
                return self.import_pdf({"file": f"Inbox/{src.name}"})
            except (ValueError, KeyError, OSError) as e:
                return self.send_json({"error": str(e)}, HTTPStatus.BAD_REQUEST)
        if u.path == "/api/alerts/refresh":    # background job: Semantic Scholar over the internet
            alerts.start(connect)
            return self.send_json({"ok": True})
        if u.path == "/api/citemap/refresh":   # background job: OpenAlex over the internet
            citations.start(connect, bool(self.read_json().get("force")))
            return self.send_json({"ok": True})
        if u.path == "/api/present":
            return self.send_json({"v": present.update(self.read_json())})
        if u.path == "/api/present/share":
            if not self.local():
                return self.send_json({"error": "do this on the tablet itself"}, HTTPStatus.FORBIDDEN)
            try:
                return self.send_json(present.share(bool(self.read_json().get("on")), STATIC, {
                    "/repo/": REPO_ROOT, "/sketch/": DB_PATH.parent / "sketches", "/anki/": DB_PATH.parent / "anki-media"}))
            except (ValueError, OSError) as e:
                return self.send_json({"error": str(e)}, HTTPStatus.BAD_REQUEST)
        if u.path == "/api/ai/ask":   # streams the answer; the model is slow, so no DB lock while it writes
            try:
                return self.ai_ask(self.read_json())
            except (ValueError, KeyError) as e:
                return self.send_json({"error": str(e)}, HTTPStatus.BAD_REQUEST)
        if u.path == "/api/power/state":
            with _db_lock:
                power.report(self.con, self.read_json())
            return self.send_json({"ok": True})
        if u.path == "/api/power/rest":
            if not self.local():
                return self.send_json({"error": "only on the tablet"}, 403)
            return self.send_json(power.set_rest(bool(self.read_json().get("on")), assistant.stop_model))
        if u.path == "/api/power/settings":
            with _db_lock:
                return self.send_json(power.save_settings(self.con, self.read_json()))
        if u.path == "/api/papers/import":   # a PDF shared into Lumen (Android share sheet -> PDF_DIR/Inbox)
            try:
                return self.import_pdf(self.read_json())
            except (ValueError, KeyError, OSError) as e:
                return self.send_json({"error": str(e)}, HTTPStatus.BAD_REQUEST)
        if u.path == "/api/ai/reindex":
            reindex(self.con)
            return self.send_json({"started": True})
        if u.path == "/api/system/run":
            try:
                return self.send_json(start_maint(self.read_json()["task"]))
            except (ValueError, KeyError) as e:
                return self.send_json({"error": str(e)}, HTTPStatus.BAD_REQUEST)
        if u.path == "/api/run":
            try:
                b = self.read_json()
                return self.send_json({"id": run_script(self.con, b["script"], b.get("args", ""))})
            except (ValueError, KeyError) as e:
                return self.send_json({"error": str(e)}, HTTPStatus.BAD_REQUEST)
        if u.path == "/api/voice":  # raw audio upload; transcribed in the background on the tablet
            try:
                n = int(self.headers.get("Content-Length") or 0)
                if not 0 < n <= 300 * 1024 * 1024:
                    raise ValueError("Recording missing or over 300 MB")
                mid = parse_qs(u.query).get("meeting", [""])[0]
                job = voice.start(VOICE_DIR, self.rfile.read(n), int(mid) if mid.isdigit() else None,
                                  voice.model_summariser(assistant.stream_answer))
                return self.send_json(job)
            except ValueError as e:
                return self.send_json({"error": str(e)}, HTTPStatus.BAD_REQUEST)
        if u.path == "/api/papers/pdf":  # raw PDF upload for a paper without one
            try:
                return self.upload_pdf(int(parse_qs(u.query)["id"][0]))
            except (ValueError, KeyError) as e:
                return self.send_json({"error": str(e)}, HTTPStatus.BAD_REQUEST)
        if u.path == "/api/papers/add":  # network call: look up and download first
            try:
                return self.add_paper(self.read_json())
            except (ValueError, KeyError) as e:
                return self.send_json({"error": str(e)}, HTTPStatus.BAD_REQUEST)
            except Exception as e:  # noqa: BLE001
                return self.send_json({"error": str(e)}, HTTPStatus.BAD_GATEWAY)
        with _db_lock:
            try:
                self.route_post(u.path, self.read_json())
            except (ValueError, KeyError) as e:
                self.send_json({"error": str(e)}, HTTPStatus.BAD_REQUEST)
            except urllib.error.URLError as e:
                self.send_json({"error": f"GitHub: {e}"}, HTTPStatus.BAD_GATEWAY)
            except Exception as e:  # noqa: BLE001
                self.send_json({"error": str(e)}, HTTPStatus.INTERNAL_SERVER_ERROR)

    def discover(self, q):
        with _db_lock:
            saved = self.con.execute("SELECT v FROM kv WHERE k='discover_query'").fetchone()
            have = {r[0].lower() for r in self.con.execute("SELECT title FROM papers")}
        query = q.get("q") or (saved[0] if saved else DEFAULT_DISCOVER)
        hits = inbox.search_arxiv(query, min(int(q.get("n", 25)), 60))
        for h in hits:
            h["in_library"] = h["title"].lower() in have
        return self.send_json({"query": query, "papers": hits})

    def import_pdf(self, b):
        rel = str(b["file"]).replace("\\", "/")
        src = (PDF_DIR / rel).resolve()
        if not str(src).startswith(str((PDF_DIR / "Inbox").resolve())) or src.suffix.lower() != ".pdf" or not src.is_file():
            raise ValueError("Only PDFs shared into the Inbox folder can be imported")
        title, year = src.stem.replace("_", " ").strip(), ""
        if shutil.which("pdfinfo"):
            info = subprocess.run(["pdfinfo", str(src)], capture_output=True, timeout=20).stdout.decode("utf-8", "replace")
            m = re.search(r"^Title:\s*(.+)$", info, re.M)
            if m and len(m.group(1).strip()) > 8:
                title = m.group(1).strip()
            m = re.search(r"^CreationDate:.*?((?:19|20)\d\d)", info, re.M)
            year = m.group(1) if m else ""
        title = str(b.get("title") or title)[:300]
        dest = PDF_DIR / "Inbox" / f"{year or 'nd'}_{safe_name(title)}.pdf"
        if dest != src:
            src.replace(dest)
        with _db_lock:
            self.con.execute("INSERT OR IGNORE INTO papers(title, year, folder, status, updated) VALUES (?,?,?,?,?)",
                             (title, year, "Inbox", "to-read", now()))
            self.con.commit()
            pid = self.con.execute("SELECT id FROM papers WHERE title=?", (title,)).fetchone()[0]
        reindex(self.con)
        return self.send_json({"id": pid, "title": title, "pdf": dest.relative_to(PDF_DIR).as_posix()})

    def ai_ask(self, b):
        mode = b.get("mode", "ask")
        q = str(b.get("question", "")).strip()[:600]
        sel = str(b.get("selection", "")).strip()[:1500]
        doc, page, title = b.get("doc") or None, int(b.get("page") or 0), str(b.get("title", ""))[:200]
        web = mode == "web"          # outside the library: recent arXiv abstracts (needs internet)
        med = mode == "med"          # offline Wikipedia Medicine
        if web or med:
            mode = "ask"
        if mode not in assistant.PROMPTS or not (q or sel or mode == "summary"):
            raise ValueError("Ask a question or select some text")
        icon = assistant.connect_index(INDEX_PATH)
        if True:
            if mode == "summary":
                sources = assistant.search(icon, f"{title} abstract contribution propose result conclusion",
                                           k=assistant.sources_k(4), doc=doc) or assistant.search(icon, title, k=assistant.sources_k(4))
            elif mode == "cards":
                sources = []
            elif mode == "explain":
                sources = assistant.search(icon, sel, k=assistant.sources_k(2))
            elif med:
                try:
                    sources = medicine.sources(q)
                except Exception:  # noqa: BLE001
                    sources = []
            elif web:
                words = [w for w in re.findall(r"[A-Za-z][A-Za-z0-9\-]{2,}", q.lower()) if w not in assistant.STOP]
                try:
                    hits = inbox.ask_arxiv(list(dict.fromkeys(words))[:6], 5) if words else []
                except Exception:  # noqa: BLE001
                    hits = []
                sources = [{"text": h["abstract"][:900], "title": h["title"] + " (arXiv)", "doc": h.get("url", ""),
                            "page": 0, "kind": "arxiv"} for h in hits[:4]]
            else:
                sources = assistant.search(icon, q, k=assistant.sources_k(4), doc=doc)
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        out = lambda obj: (self.wfile.write((json.dumps(obj) + "\n").encode()), self.wfile.flush())  # noqa: E731
        out({"sources": [{k: s[k] for k in ("title", "doc", "page", "kind")} | {"text": s["text"][:300]}
                         for s in sources], "via": assistant.via()})
        if mode == "ask" and not sources:
            out({"t": "The offline medical library has nothing on that (or isn't downloaded yet)." if med else
                      "arXiv didn't return anything for that (or there's no internet)." if web else
                      "I couldn't find anything about that in your papers or notes."})
            return out({"done": True})
        try:
            msgs = assistant.build_messages(mode, q, sources, sel, title, page)
            for piece in assistant.stream_answer(msgs, {"summary": 360, "cards": 300, "explain": 260}.get(mode, 220)):
                out({"t": piece})
        except (BrokenPipeError, ConnectionResetError):
            return None
        except Exception as e:  # noqa: BLE001
            out({"error": str(e)})
        return out({"done": True})

    def upload_pdf(self, pid: int):
        n = int(self.headers.get("Content-Length") or 0)
        if not 0 < n <= 200 * 1024 * 1024:
            raise ValueError("PDF missing or over 200 MB")
        data = self.rfile.read(n)
        if not data.startswith(b"%PDF"):
            raise ValueError("That file is not a PDF")
        with _db_lock:
            row = self.con.execute("SELECT folder, title, year FROM papers WHERE id=?", (pid,)).fetchone()
        if not row:
            raise ValueError("No such paper")
        folder = re.sub(r"[^A-Za-z0-9_-]", "", row[0] or "") or "99-inbox"
        dest = PDF_DIR / folder / f"{row[2] or 'nd'}_{safe_name(row[1])}.pdf"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        reindex(self.con)
        return self.send_json({"pdf": dest.relative_to(PDF_DIR).as_posix()})

    def add_paper(self, b):
        meta = b.get("meta") or inbox.lookup(str(b.get("ref", "")))
        title = meta.get("title", "").strip()
        if not title:
            raise ValueError("No title found")
        folder = re.sub(r"[^A-Za-z0-9_-]", "", b.get("folder") or "") or "99-inbox"
        dest = PDF_DIR / folder / f"{meta.get('year') or 'nd'}_{safe_name(title)}.pdf"
        got_pdf = dest.exists()
        note = ""
        if not got_pdf and meta.get("pdf_url"):
            try:
                got_pdf = inbox.download_pdf(meta["pdf_url"], dest)
                if not got_pdf:
                    note = "The link didn't give a PDF (maybe behind a paywall)."
            except Exception as e:  # noqa: BLE001
                note = f"PDF download failed: {e}"
        with _db_lock:
            row = self.con.execute("SELECT id FROM papers WHERE lower(title)=lower(?)", (title,)).fetchone()
            if row:
                pid, existed = row[0], True
            else:
                existed = False
                pid = self.con.execute(
                    "INSERT INTO papers(folder, priority, title, authors, year, venue, url, identifier, tag, why,"
                    " status, notes, updated) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (folder, str(b.get("priority", "")), title, meta.get("authors", ""), meta.get("year", ""),
                     meta.get("venue", ""), meta.get("url", ""), meta.get("identifier", ""), "added",
                     str(b.get("why") or meta.get("abstract", "")[:400]), "to-read", "", now())).lastrowid
                self.con.commit()
        pdf = dest.relative_to(PDF_DIR).as_posix() if got_pdf else None
        if got_pdf:
            reindex(self.con)
        return self.send_json({"id": pid, "title": title, "existed": existed, "pdf": pdf, "note": note})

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
            per_day = {r[0]: r[1] for r in self.con.execute(
                "SELECT day, SUM(minutes) FROM log WHERE day>=? GROUP BY day",
                ((today - dt.timedelta(days=13)).isoformat(),))}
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
                "daily": [  # minutes logged per day, oldest first, for the Today chart
                    {"day": (today - dt.timedelta(days=i)).isoformat(),
                     "minutes": per_day.get((today - dt.timedelta(days=i)).isoformat(), 0)}
                    for i in range(13, -1, -1)],
                "learn": learn.stats(self.con),
                "continue": self.rows(
                    "SELECT r.doc, r.paper_id, r.page, r.pages, r.updated, p.title,"
                    " (SELECT count(*) FROM annotations a WHERE a.doc=r.doc) AS notes"
                    " FROM reading_pos r LEFT JOIN papers p ON p.id=r.paper_id"
                    " ORDER BY r.updated DESC LIMIT 3"),
                "annotations_total": self.con.execute("SELECT count(*) FROM annotations").fetchone()[0],
                "next_paper": with_pdf((self.rows(
                    "SELECT id, title, url, status, why, folder, year FROM papers WHERE status='reading'"
                    " ORDER BY updated DESC LIMIT 1") or self.rows(
                    "SELECT id, title, url, status, why, folder, year FROM papers WHERE status='to-read'"
                    " ORDER BY length(priority) DESC, folder, id LIMIT 1") or [None])[0]),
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
            return self.send_json({**search_all(self.con, q.get("q", "")), "docs": search_docs(q.get("q", ""))})   # everything, all doc hits
        if path == "/api/thesis":
            return self.send_json(writing.chapters(self.con))
        if path == "/api/thesis/chapter":
            return self.send_json({**writing.chapter(self.con, int(q["id"])), "takeaways": planner.takeaways(self.con, chapter_id=int(q["id"]))})
        if path == "/api/plan":
            return self.send_json(planner.plans(self.con))
        if path == "/api/plan/today":
            return self.send_json({"step": planner.today_step(self.con)})
        if path == "/api/meeting/summary":
            return self.send_json(planner.meeting_summary(self.con, q.get("since", "")))
        if path == "/api/takeaways":
            return self.send_json({"takeaways": planner.takeaways(self.con, paper_id=int(q["paper"]) if q.get("paper") else None)})
        if path == "/api/experiments":
            return self.send_json(writing.experiments(self.con))
        if path == "/api/claims":
            return self.send_json(writing.claims(self.con))
        if path == "/api/claims/suggest":
            titles = {r[1].lower(): r[0] for r in self.con.execute("SELECT id, title FROM papers")}
            icon = assistant.connect_index(INDEX_PATH)
            def hits(text):
                for h in assistant.search(icon, text, k=12):
                    pid = titles.get((h.get("title") or "").lower())
                    if pid:
                        yield {"paper_id": pid, "title": h["title"], "text": h["text"][:260], "page": h.get("page")}
            return self.send_json({"papers": writing.suggest(self.con, int(q["id"]), lambda x: list(hits(x)))})
        if path == "/api/papers/brief":
            keys = writing._cite_keys(self.con)
            return self.send_json({"papers": [{"id": r[0], "title": r[1], "authors": r[2], "year": r[3], "key": keys.get(r[0], "")}
                                              for r in self.con.execute("SELECT id, title, authors, year FROM papers ORDER BY title")]})
        if path == "/api/notebook":
            return self.send_json(research.notebook(self.con, q.get("q", "")))
        if path == "/api/meetings":
            return self.send_json({"meetings": research.meetings(self.con)})
        if path == "/api/week":
            return self.send_json(research.week(self.con, int(q.get("offset", 0) or 0)))
        if path == "/api/voice":
            return self.send_json(voice.get(VOICE_DIR, q.get("id", "")) if q.get("id") else voice.ready())
        if path == "/api/videos":
            return self.send_json(paper_videos(self.con))
        if path == "/api/alerts":
            return self.send_json(alerts.listing(self.con))
        if path == "/api/citemap":
            return self.send_json(citations.graph(self.con))
        if path == "/api/courses":
            return self.send_json({"courses": courses(self.con)})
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
        if path == "/api/annotations":
            if q.get("doc"):
                rows = self.rows("SELECT * FROM annotations WHERE doc=? ORDER BY page, id", (q["doc"],))
            else:  # everything, newest first, with the paper title
                rows = self.rows(
                    "SELECT a.*, p.title AS paper_title FROM annotations a LEFT JOIN papers p ON p.id=a.paper_id"
                    " ORDER BY a.updated DESC LIMIT ?", (min(int(q.get("limit", 300)), 2000),))
            for r in rows:
                r["rects"] = json.loads(r["rects"] or "[]")
            return self.send_json(rows)
        if path == "/api/readpos":
            if q.get("doc"):
                r = self.con.execute("SELECT * FROM reading_pos WHERE doc=?", (q["doc"],)).fetchone()
                return self.send_json(dict(r) if r else {})
            return self.send_json(self.rows("SELECT * FROM reading_pos ORDER BY updated DESC LIMIT 20"))
        if path == "/api/search":
            return self.send_json(search_all(self.con, q.get("q", "")))
        if path == "/api/power":
            return self.send_json(power.summary(self.con))
        if path == "/api/notify":
            n = power.notify_items(self.con, learn.stats(self.con)["due"])
            n["items"] += bridge.notices()
            if not n.get("quiet"):   # timed events: remind ~30 min ahead (the app polls every 30 min)
                t = dt.datetime.now()
                for x in calendar_view.today_items(self.con):
                    if x["start"] and not x["done"]:
                        h, m = map(int, x["start"].split(":"))
                        mins = (h * 60 + m) - (t.hour * 60 + t.minute)
                        if 0 <= mins <= 45:
                            n["items"].append({"id": f"ev-{x['id']}-{x['day']}", "title": f"{x['start']} {x['title']}",
                                               "text": x["note"][:120] or "Starting soon", "url": "/#calendar"})
            return self.send_json(n)
        if path == "/api/auth":
            return self.send_json({"lan": LAN, "password": auth.has_password(self.con), "signed_in": auth.sessions(self.con),
                                   "ip": lan_ip(), "port": int(os.environ.get("PHD_PORT", "8765")), "here": self.local()})
        if path == "/api/deck/paper":     # slides from a paper's own sentences (cached per PDF)
            rel = q.get("pdf", "")
            src = (PDF_DIR / rel).resolve()
            if not rel or PDF_DIR.resolve() not in src.parents or not src.is_file():
                return self.send_json({"error": "no such PDF"}, HTTPStatus.NOT_FOUND)
            cache = DB_PATH.parent / "decks" / (hashlib.sha1(rel.encode()).hexdigest()[:16] + ".json")
            if cache.exists() and cache.stat().st_mtime >= src.stat().st_mtime:
                return self.send_json(json.loads(cache.read_text(encoding="utf-8")))
            d = decks.paper_deck(assistant._pdf_pages(src), q.get("title", ""))
            if not d["slides"]:
                return self.send_json({"error": "couldn't read text from this PDF (is it a scan?)"}, HTTPStatus.UNPROCESSABLE_ENTITY)
            cache.parent.mkdir(exist_ok=True)
            cache.write_text(json.dumps(d), encoding="utf-8")
            return self.send_json(d)
        if path == "/api/sketches":
            if q.get("id"):
                return self.send_json(sketches.load(DB_PATH.parent / "sketches", int(q["id"])))
            return self.send_json({"sketches": sketches.listing(self.con)})
        if path == "/api/storage":
            return self.send_json(storage.status())
        if path == "/api/storage/sd":
            return self.send_json(storage.listing(q.get("path", "")))
        if path == "/api/laptops":
            return self.send_json(laptopkeys.listing() | {"ai": assistant.laptop()})
        if path == "/api/bridge":
            return self.send_json({"laptop": bridge.laptop(), "ai": assistant.laptop(),
                                   "arrivals": bridge.recent(int(q.get("since") or 0))})
        if path == "/api/transfer":
            return self.send_json({"files": transfer.files(), "clips": transfer.clips(self.con),
                                   "dir": str(transfer.DIR)})
        if path == "/api/calendar":
            return self.send_json({"items": calendar_view.items(self.con, q["start"], q["end"]),
                                   "kinds": calendar_view.KINDS})
        if path == "/api/ai/status":
            return self.send_json(assistant.status(assistant.connect_index(INDEX_PATH)))
        if path == "/api/system":
            return self.send_json(system_info())
        if path == "/api/bibtex":
            st = q.get("status")
            rows = self.rows("SELECT * FROM papers" + (" WHERE status=?" if st else "") + " ORDER BY year, title",
                             (st,) if st else ())
            body = inbox.bibtex(rows).encode()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Disposition", 'inline; filename="library.bib"')
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return None
        if path == "/api/export":
            out = {t: self.rows(f"SELECT * FROM {t}")
                   for t in ("log", "papers", "deadlines", "theorems", "cards", "reviews", "notebook", "meetings", "events",
                             "explanations", "runs", "annotations", "reading_pos")}
            out["exported"] = now()
            return self.send_json(out)
        self.send_json({"error": "not found"}, HTTPStatus.NOT_FOUND)

    def route_post(self, path, b):
        c = self.con
        if path == "/api/alerts/mark":
            if b.get("state") not in ("added", "dismissed"):
                raise ValueError("state must be added or dismissed")
            alerts.mark(c, str(b["id"]), b["state"])
            c.commit()
            return self.send_json({"ok": True})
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
        if path == "/api/annotations":
            color = str(b.get("color", "yellow"))[:20]
            if b.get("id"):
                c.execute("UPDATE annotations SET note=COALESCE(?, note), color=?, updated=? WHERE id=?",
                          (b.get("note"), color, now(), int(b["id"])))
                c.commit()
                return self.send_json({"id": int(b["id"])})
            doc = str(b["doc"])
            pid = b.get("paper_id")
            cur = c.execute(
                "INSERT INTO annotations(doc, paper_id, page, kind, color, text, note, rects, created, updated)"
                " VALUES (?,?,?,?,?,?,?,?,?,?)",
                (doc, int(pid) if pid else None, int(b["page"]), str(b.get("kind", "highlight")),
                 color, str(b.get("text", ""))[:5000], str(b.get("note", "")),
                 json.dumps(b.get("rects", [])), now(), now()))
            c.commit()
            return self.send_json({"id": cur.lastrowid})
        if path == "/api/discover/settings":
            c.execute("INSERT OR REPLACE INTO kv(k, v) VALUES ('discover_query', ?)", (str(b["query"])[:500],))
            c.commit()
            return self.send_json({"ok": True})
        if path == "/api/annotations/delete":
            c.execute("DELETE FROM annotations WHERE id=?", (int(b["id"]),))
            c.commit()
            return self.send_json({"ok": True})
        if path == "/api/readpos":
            pid = b.get("paper_id")
            c.execute("INSERT OR REPLACE INTO reading_pos(doc, paper_id, page, pages, updated) VALUES (?,?,?,?,?)",
                      (str(b["doc"]), int(pid) if pid else None, int(b["page"]), int(b.get("pages", 0)), now()))
            if pid:  # opening a paper marks it as being read
                c.execute("UPDATE papers SET status='reading', updated=? WHERE id=? AND status='to-read'",
                          (now(), int(pid)))
            c.commit()
            return self.send_json({"ok": True})
        if path == "/api/learn/review":
            return self.send_json(learn.review(c, int(b["id"]), int(b["grade"])))
        if path == "/api/notebook":
            research.save_entry(c, b)
            return self.send_json({"ok": True})
        if path == "/api/notebook/delete":
            c.execute("DELETE FROM notebook WHERE id=?", (int(b["id"]),))
            c.commit()
            return self.send_json({"ok": True})
        if path == "/api/meetings":
            return self.send_json({"id": research.save_meeting(c, b)})
        if path == "/api/meetings/delete":
            c.execute("DELETE FROM meetings WHERE id=?", (int(b["id"]),))
            c.commit()
            return self.send_json({"ok": True})
        if path == "/api/week/reflect":
            research.save_reflection(c, b)
            return self.send_json({"ok": True})
        if path == "/api/calendar":
            return self.send_json({"id": calendar_view.save(c, b)})
        if path == "/api/sketches":
            return self.send_json({"id": sketches.save(c, DB_PATH.parent / "sketches", b)})
        if path == "/api/sketches/delete":
            sketches.delete(c, DB_PATH.parent / "sketches", int(b["id"]))
            return self.send_json({"ok": True})
        if path == "/api/learn/anki":
            f = transfer.path_of(str(b.get("name", "")))
            if f.suffix.lower() not in (".apkg", ".colpkg"):
                raise ValueError("choose an Anki deck file (.apkg)")
            r = anki.import_apkg(c, f, DB_PATH.parent / "anki-media", b.get("deck") or None)
            f.unlink()
            return self.send_json(r)
        if path == "/api/storage/books":
            storage.move_books(bool(b.get("to_sd")))
            return self.send_json({"ok": True})
        if path == "/api/storage/mkdir":
            storage.mkdir(str(b.get("path", "")))
            return self.send_json({"ok": True})
        if path in ("/api/laptops/approve", "/api/laptops/reject", "/api/laptops/revoke"):
            if not self.local():                    # only someone holding the tablet can let a laptop in
                return self.send_json({"error": "Approve laptops on the tablet itself"}, HTTPStatus.FORBIDDEN)
            if path.endswith("approve"):
                return self.send_json({"ok": True, "label": laptopkeys.approve(str(b.get("name", "")))})
            if path.endswith("reject"):
                laptopkeys.reject(str(b.get("name", "")))
            else:
                laptopkeys.revoke(str(b.get("label", "")))
            return self.send_json({"ok": True})
        if path == "/api/plan/step":
            if b.get("delete"):
                planner.delete_step(c, int(b["id"]))
                return self.send_json({"ok": True})
            return self.send_json({"id": planner.save_step(c, b)})
        if path == "/api/takeaways":
            return self.send_json({"id": planner.save_takeaway(c, b, now())})
        if path == "/api/thesis/save":
            return self.send_json({"id": writing.save_chapter(c, b)})
        if path == "/api/thesis/move":
            writing.move_chapter(c, int(b["id"]), int(b.get("d", 0)))
            return self.send_json({"ok": True})
        if path == "/api/thesis/goal":
            writing.set_goal(c, int(b.get("goal", 300)))
            return self.send_json({"ok": True})
        if path == "/api/experiments/save":
            return self.send_json({"id": writing.save_experiment(c, b)})
        if path == "/api/experiments/run":
            writing.add_run(c, b)
            return self.send_json({"ok": True})
        if path == "/api/claims/save":
            return self.send_json({"id": writing.save_claim(c, b)})
        if path == "/api/claims/link":
            writing.link(c, b)
            return self.send_json({"ok": True})
        if path == "/api/writing/delete":
            writing.remove(c, str(b.get("kind")), int(b["id"]))
            return self.send_json({"ok": True})
        if path == "/api/transfer/text":
            ua = self.headers.get("User-Agent", "")
            frm = self.headers.get("X-Lumen-From") if self.local() else None
            transfer.add_clip(c, b.get("text", ""), "laptop" if frm else "tablet" if "PhDOS" in ua or "Android" in ua else "computer")
            if frm:
                bridge.arrived("text", str(b.get("text", ""))[:120])
            return self.send_json({"ok": True})
        if path == "/api/transfer/clipdel":
            transfer.del_clip(c, int(b.get("i", -1)))
            return self.send_json({"ok": True})
        if path == "/api/transfer/delete":
            transfer.path_of(str(b.get("name", ""))).unlink()
            return self.send_json({"ok": True})
        if path == "/api/calendar/delete":
            c.execute("DELETE FROM events WHERE id=?", (int(b["id"]),))
            c.commit()
            return self.send_json({"ok": True})
        if path == "/api/courses/done":
            slug, file = str(b.get("slug", "")), str(b.get("file", ""))
            row = c.execute("SELECT v FROM kv WHERE k=?", (f"course:{slug}",)).fetchone()
            done = set(json.loads(row["v"]) if row else [])
            (done.add if b.get("done") else done.discard)(file)
            c.execute("INSERT OR REPLACE INTO kv(k, v) VALUES (?,?)", (f"course:{slug}", json.dumps(sorted(done))))
            c.commit()
            return self.send_json({"ok": True})
        if path == "/api/courses/cards":
            return self.send_json({"added": course_cards(c, str(b.get("slug", "")))})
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


def paper_videos(con) -> dict:
    """Step-by-step paper videos (assets/papers/videos.json), linked to library papers and their flashcards."""
    f = REPO_ROOT / "assets" / "papers" / "videos.json"
    if not f.exists():
        return {"icons": {}, "videos": []}
    data = json.loads(f.read_text(encoding="utf-8"))
    ids = {}
    for r in con.execute("SELECT id, identifier, url FROM papers"):
        m = re.search(r"(\d{4}\.\d{4,5})", f"{r['identifier'] or ''} {r['url'] or ''}")
        if m:
            ids.setdefault(m.group(1), r["id"])
    for v in data["videos"]:
        v["paper_id"] = ids.get(v.get("arxiv"))
        v["cards"] = [{"front": c["front"], "back": c["back"], "kind": c["kind"], "options": json.loads(c["options"] or "[]"),
                       "answer": c["answer"]}
                      for c in con.execute("SELECT * FROM cards WHERE deck=? ORDER BY id LIMIT 3", (f"Paper: {v['slug']}",))]
    return data


def main():
    con = connect()
    init_db(con)
    Handler.con = con
    threading.Thread(target=backup_loop, args=(con,), daemon=True).start()
    reindex(con)
    pcon = connect()
    pcon.executescript(power.SCHEMA)
    threading.Thread(target=power.loop, args=(lambda: pcon, assistant.stop_model), daemon=True).start()
    alerts.weekly(connect)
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
