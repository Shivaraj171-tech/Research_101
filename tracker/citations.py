"""Citation map of the library, from Semantic Scholar (free, no account; needs internet to refresh).

OpenAlex was tried first, but its free allowance (about 100 title searches a day) is too small for a whole
library. Semantic Scholar's batch endpoint looks up 100 papers, with their reference lists, in one request.

refresh() matches each library paper, stores what it cites and how often it is cited.
graph() returns the links between your own papers, and the works your papers cite most that you don't have yet.
"""
from __future__ import annotations

import datetime as dt
import json
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.semanticscholar.org/graph/v1"
UA = "Lumen-study-tablet/1.0 (personal research library)"
SCHEMA = """
CREATE TABLE IF NOT EXISTS s2map (
    paper_id INTEGER PRIMARY KEY,
    s2_id TEXT,                     -- Semantic Scholar paperId; '' when no match
    cited_by INTEGER NOT NULL DEFAULT 0,
    refs TEXT NOT NULL DEFAULT '[]',
    updated TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS s2_works (
    s2_id TEXT PRIMARY KEY, title TEXT, year INTEGER, cited_by INTEGER, ref TEXT, authors TEXT, updated TEXT
);
"""
state = {"running": False, "done": 0, "total": 0, "error": "", "finished": ""}


def _call(path: str, params: dict, body=None):
    url = f"{API}{path}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"User-Agent": UA, "Content-Type": "application/json"})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if e.code == 429 and attempt < 4:          # shared free pool: wait and retry
                time.sleep(4 * (attempt + 1))
                continue
            raise
        except urllib.error.URLError:
            if attempt == 4:
                raise
            time.sleep(3)
    return None


def _pid(identifier: str) -> str:
    i = (identifier or "").strip()
    if i.lower().startswith("arxiv:"):
        return "arXiv:" + i.split(":", 1)[1]
    if i.startswith("10."):
        return "DOI:" + i
    return ""


def _ref(ids: dict) -> str:
    return f"arXiv:{ids['ArXiv']}" if ids.get("ArXiv") else ids.get("DOI") or ""


def refresh(connect, force: bool = False) -> None:
    """Background job: (re)match papers not checked in the last 30 days."""
    if state["running"]:
        return
    state.update(running=True, done=0, error="")
    con = connect()
    try:
        con.executescript(SCHEMA)
        cutoff = (dt.date.today() - dt.timedelta(days=30)).isoformat()
        rows = con.execute("SELECT p.id, p.title, p.identifier FROM papers p LEFT JOIN s2map c ON c.paper_id=p.id"
                           " WHERE c.paper_id IS NULL OR c.updated < ? OR ?", (cutoff, int(force))).fetchall()
        state["total"] = len(rows)
        today = dt.date.today().isoformat()

        def store(pid, p):
            con.execute("INSERT OR REPLACE INTO s2map VALUES (?,?,?,?,?)",
                        (pid, p["paperId"] if p else "", (p or {}).get("citationCount") or 0,
                         json.dumps([r["paperId"] for r in (p or {}).get("references") or [] if r.get("paperId")]), today))
            state["done"] += 1

        try:
            by_id = [(r[0], _pid(r[2])) for r in rows if _pid(r[2])]
            for i in range(0, len(by_id), 100):
                chunk = by_id[i:i + 100]
                res = _call("/paper/batch", {"fields": "citationCount,references.paperId"}, {"ids": [x[1] for x in chunk]}) or []
                for (pid, _), p in zip(chunk, res):
                    store(pid, p)
                con.commit()
            for pid, title, ident in rows:
                if _pid(ident):
                    continue
                try:                       # one title at a time; a busy API skips it until the next refresh
                    m = _call("/paper/search/match", {"query": (title or "")[:300], "fields": "title"})
                    p = None
                    if m and m.get("data") and m["data"][0].get("matchScore", 0) > 40:
                        p = _call(f"/paper/{m['data'][0]['paperId']}", {"fields": "citationCount,references.paperId"})
                except urllib.error.HTTPError:
                    time.sleep(10)
                    continue
                store(pid, p)
                con.commit()
                time.sleep(3)
            _fetch_missing(con)
        except Exception as e:  # noqa: BLE001
            state["error"] = f"Semantic Scholar unreachable ({e.__class__.__name__}); is the tablet online?"
    finally:
        state.update(running=False, finished=dt.datetime.now().isoformat(timespec="minutes"))
        con.close()


def _missing_counts(con) -> list[tuple[str, int]]:
    mine = {r[0] for r in con.execute("SELECT s2_id FROM s2map WHERE s2_id != ''")}
    counts: dict[str, int] = {}
    for (refs,) in con.execute("SELECT refs FROM s2map"):
        for r in json.loads(refs):
            if r not in mine:
                counts[r] = counts.get(r, 0) + 1
    return sorted(((k, v) for k, v in counts.items() if v >= 2), key=lambda kv: -kv[1])[:60]


def _fetch_missing(con) -> None:
    ids = [k for k, _ in _missing_counts(con)
           if not con.execute("SELECT 1 FROM s2_works WHERE s2_id=?", (k,)).fetchone()]
    if not ids:
        return
    res = _call("/paper/batch", {"fields": "title,year,citationCount,externalIds,authors"}, {"ids": ids}) or []
    for k, w in zip(ids, res):
        if not w:
            continue
        au = ", ".join(a["name"] for a in (w.get("authors") or [])[:3])
        con.execute("INSERT OR REPLACE INTO s2_works VALUES (?,?,?,?,?,?,?)",
                    (k, w.get("title"), w.get("year"), w.get("citationCount"), _ref(w.get("externalIds") or {}),
                     au, dt.date.today().isoformat()))
    con.commit()


def graph(con) -> dict:
    con.executescript(SCHEMA)
    rows = con.execute("SELECT p.id, p.title, p.folder, p.year, p.status, c.s2_id, c.cited_by, c.refs FROM papers p"
                       " JOIN s2map c ON c.paper_id=p.id WHERE c.s2_id != ''").fetchall()
    by_s2 = {r["s2_id"]: r["id"] for r in rows}
    nodes = [{"id": r["id"], "title": r["title"], "folder": r["folder"], "year": r["year"], "status": r["status"],
              "cited_by": r["cited_by"]} for r in rows]
    links = [{"source": r["id"], "target": by_s2[x]} for r in rows for x in json.loads(r["refs"])
             if x in by_s2 and by_s2[x] != r["id"]]
    deg: dict[int, int] = {}
    for ln in links:
        deg[ln["target"]] = deg.get(ln["target"], 0) + 1
    for n in nodes:
        n["in_library_cites"] = deg.get(n["id"], 0)
    have = {(t or "").lower() for (t,) in con.execute("SELECT title FROM papers")}
    missing = []
    for k, cnt in _missing_counts(con):
        w = con.execute("SELECT * FROM s2_works WHERE s2_id=?", (k,)).fetchone()
        if w and (w["title"] or "").lower() not in have:
            missing.append({"id": k, "cited_by_yours": cnt, "title": w["title"], "year": w["year"],
                            "cited_by": w["cited_by"], "ref": w["ref"], "authors": w["authors"]})
    unmatched = con.execute("SELECT COUNT(*) FROM s2map WHERE s2_id=''").fetchone()[0]
    return {"nodes": nodes, "links": links, "missing": missing[:25], "unmatched": unmatched, "state": state}


def start(connect, force=False):
    threading.Thread(target=refresh, args=(connect, force), daemon=True).start()
