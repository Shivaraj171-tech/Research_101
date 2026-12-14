"""Citation map of the library, from OpenAlex (free, no account; needs internet to refresh).

refresh() matches each library paper to an OpenAlex work by title, stores what it cites and how often it is cited.
graph() returns the links between your own papers, and the works your papers cite most that you don't have yet.
"""
from __future__ import annotations

import datetime as dt
import difflib
import json
import re
import threading
import time
import urllib.parse
import urllib.request

API = "https://api.openalex.org"
UA = "Lumen-study-tablet/1.0 (personal research library)"
SCHEMA = """
CREATE TABLE IF NOT EXISTS citemap (
    paper_id INTEGER PRIMARY KEY,
    oa_id TEXT,                     -- e.g. W2741809807; '' when no match
    oa_title TEXT,
    cited_by INTEGER NOT NULL DEFAULT 0,
    refs TEXT NOT NULL DEFAULT '[]',
    updated TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS oa_works (
    oa_id TEXT PRIMARY KEY, title TEXT, year INTEGER, cited_by INTEGER, doi TEXT, authors TEXT, updated TEXT
);
"""
state = {"running": False, "done": 0, "total": 0, "error": "", "finished": ""}


def _get(path: str, params: dict) -> dict:
    url = f"{API}{path}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except Exception:  # noqa: BLE001
            if attempt == 2:
                raise
            time.sleep(2 * (attempt + 1))
    return {}


def _norm(t: str) -> str:
    return re.sub(r"[^a-z0-9 ]", "", (t or "").lower())


def _short(w: str) -> str:
    return (w or "").rsplit("/", 1)[-1]


def match(title: str) -> dict | None:
    q = re.sub(r"[^\w\s-]", " ", title)[:200]
    res = _get("/works", {"search": q, "per-page": 5,
                          "select": "id,display_name,cited_by_count,referenced_works,publication_year"}).get("results", [])
    best, score = None, 0.0
    for w in res:
        s = difflib.SequenceMatcher(None, _norm(title), _norm(w.get("display_name"))).ratio()
        s += 0.02 * bool(w.get("referenced_works"))          # prefer the version that lists its references
        if s > score:
            best, score = w, s
    return best if score >= 0.85 else None


def refresh(connect, force: bool = False) -> None:
    """Background job: (re)match papers not checked in the last 30 days."""
    if state["running"]:
        return
    state.update(running=True, done=0, error="")
    con = connect()
    try:
        con.executescript(SCHEMA)
        cutoff = (dt.date.today() - dt.timedelta(days=30)).isoformat()
        rows = con.execute("SELECT p.id, p.title FROM papers p LEFT JOIN citemap c ON c.paper_id=p.id"
                           " WHERE c.paper_id IS NULL OR c.updated < ? OR ?", (cutoff, int(force))).fetchall()
        state["total"] = len(rows)
        for pid, title in rows:
            try:
                w = match(title or "")
            except Exception as e:  # noqa: BLE001
                state["error"] = f"OpenAlex unreachable ({e.__class__.__name__}); is the tablet online?"
                break
            con.execute("INSERT OR REPLACE INTO citemap(paper_id, oa_id, oa_title, cited_by, refs, updated) VALUES (?,?,?,?,?,?)",
                        (pid, _short(w["id"]) if w else "", w.get("display_name") if w else "",
                         w.get("cited_by_count", 0) if w else 0,
                         json.dumps([_short(r) for r in (w.get("referenced_works") or [])]) if w else "[]",
                         dt.date.today().isoformat()))
            con.commit()
            state["done"] += 1
            time.sleep(0.15)                                  # be gentle with the free API
        _fetch_missing(con)
    finally:
        state.update(running=False, finished=dt.datetime.now().isoformat(timespec="minutes"))
        con.close()


def _missing_counts(con) -> list[tuple[str, int]]:
    mine = {r[0] for r in con.execute("SELECT oa_id FROM citemap WHERE oa_id != ''")}
    counts: dict[str, int] = {}
    for (refs,) in con.execute("SELECT refs FROM citemap"):
        for r in json.loads(refs):
            if r not in mine:
                counts[r] = counts.get(r, 0) + 1
    return sorted(((k, v) for k, v in counts.items() if v >= 2), key=lambda kv: -kv[1])[:40]


def _fetch_missing(con) -> None:
    ids = [k for k, _ in _missing_counts(con)
           if not con.execute("SELECT 1 FROM oa_works WHERE oa_id=?", (k,)).fetchone()]
    for i in range(0, len(ids), 40):
        chunk = ids[i:i + 40]
        res = _get("/works", {"filter": "openalex_id:" + "|".join(chunk), "per-page": 50,
                              "select": "id,display_name,publication_year,cited_by_count,doi,authorships"}).get("results", [])
        for w in res:
            au = ", ".join(a["author"]["display_name"] for a in (w.get("authorships") or [])[:3])
            con.execute("INSERT OR REPLACE INTO oa_works VALUES (?,?,?,?,?,?,?)",
                        (_short(w["id"]), w.get("display_name"), w.get("publication_year"), w.get("cited_by_count"),
                         w.get("doi") or "", au, dt.date.today().isoformat()))
        con.commit()


def graph(con) -> dict:
    con.executescript(SCHEMA)
    rows = con.execute("SELECT p.id, p.title, p.folder, p.year, p.status, c.oa_id, c.cited_by, c.refs FROM papers p"
                       " JOIN citemap c ON c.paper_id=p.id WHERE c.oa_id != ''").fetchall()
    by_oa = {r["oa_id"]: r["id"] for r in rows}
    nodes = [{"id": r["id"], "title": r["title"], "folder": r["folder"], "year": r["year"], "status": r["status"],
              "cited_by": r["cited_by"]} for r in rows]
    links = [{"source": r["id"], "target": by_oa[x]} for r in rows for x in json.loads(r["refs"]) if x in by_oa]
    deg: dict[int, int] = {}
    for ln in links:
        deg[ln["target"]] = deg.get(ln["target"], 0) + 1
    for n in nodes:
        n["in_library_cites"] = deg.get(n["id"], 0)
    missing = []
    for oa, k in _missing_counts(con):
        w = con.execute("SELECT * FROM oa_works WHERE oa_id=?", (oa,)).fetchone()
        if w:
            missing.append({"oa_id": oa, "cited_by_yours": k, "title": w["title"], "year": w["year"],
                            "cited_by": w["cited_by"], "doi": w["doi"], "authors": w["authors"]})
    unmatched = con.execute("SELECT COUNT(*) FROM citemap WHERE oa_id=''").fetchone()[0]
    return {"nodes": nodes, "links": links, "missing": missing[:25], "unmatched": unmatched, "state": state}


def start(connect, force=False):
    threading.Thread(target=refresh, args=(connect, force), daemon=True).start()
