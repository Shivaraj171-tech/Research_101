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
"""

from __future__ import annotations

import csv
import datetime as dt
import json
import os
import sqlite3
import threading
import urllib.error
import urllib.request
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent
STATIC = HERE / "static"
DB_PATH = Path(os.environ.get("PHD_DB", HERE / "data" / "phd.sqlite3"))
LIBRARY_CSV = REPO_ROOT / "library" / "library.csv"
BACKUP_DIR = Path(os.environ.get("PHD_BACKUP_DIR", HERE / "backups"))
BACKUP_KEEP = int(os.environ.get("PHD_BACKUP_KEEP", 30))
GH_REPO = os.environ.get("PHD_REPO", "Shivaraj171-tech/Research_101")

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
    import_library(con)
    con.commit()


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


# ---------------------------------------------------------------- HTTP

class Handler(BaseHTTPRequestHandler):
    server_version = "PhDTracker/1"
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

    # --- routing
    def do_GET(self):
        u = urlparse(self.path)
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
            })
        if path == "/api/log":
            limit = min(int(q.get("limit", 200)), 2000)
            return self.send_json(self.rows(
                "SELECT * FROM log ORDER BY day DESC, id DESC LIMIT ?", (limit,)))
        if path == "/api/papers":
            return self.send_json(self.rows(
                "SELECT * FROM papers ORDER BY folder, priority DESC, title"))
        if path == "/api/export":
            out = {t: self.rows(f"SELECT * FROM {t}")
                   for t in ("log", "papers", "deadlines", "theorems")}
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
            c.execute("UPDATE theorems SET status=?, note=?, updated=? WHERE id=?",
                      (b["status"], b.get("note", ""), now(), int(b["id"])))
            c.commit()
            return self.send_json({"ok": True})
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
