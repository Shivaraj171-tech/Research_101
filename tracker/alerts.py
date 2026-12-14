"""Weekly new-paper alerts from the Semantic Scholar recommendations API (free, no account).

For each topic folder, the papers already in it are the "positive" examples; Semantic Scholar suggests
recent papers like them. Anything already in the library, or dismissed before, is left out.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import threading
import time
import urllib.error
import urllib.request

API = "https://api.semanticscholar.org/recommendations/v1/papers"
FIELDS = "title,year,authors,externalIds,url,venue,publicationDate,abstract"
SCHEMA = """
CREATE TABLE IF NOT EXISTS alerts (
    s2_id TEXT PRIMARY KEY,
    folder TEXT, title TEXT, authors TEXT, year INTEGER, venue TEXT, ref TEXT, url TEXT, abstract TEXT,
    found TEXT NOT NULL,
    state TEXT NOT NULL DEFAULT 'new'      -- new | added | dismissed
);
CREATE TABLE IF NOT EXISTS kv (k TEXT PRIMARY KEY, v TEXT);
"""
state = {"running": False, "error": "", "last": ""}


def _norm(t: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (t or "").lower())


def _ref(ids: dict) -> str:
    if ids.get("ArXiv"):
        return f"arXiv:{ids['ArXiv']}"
    if ids.get("DOI"):
        return ids["DOI"]
    return ""


def _recommend(positive: list[str], limit: int = 12) -> list[dict]:
    req = urllib.request.Request(f"{API}?fields={FIELDS}&limit={limit}",
                                 data=json.dumps({"positivePaperIds": positive, "negativePaperIds": []}).encode(),
                                 headers={"Content-Type": "application/json", "User-Agent": "Lumen-study-tablet/1.0"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.load(r).get("recommendedPapers", [])
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < 3:      # shared free pool: wait and retry
                time.sleep(5 * (attempt + 1))
                continue
            raise
    return []


def _pid(identifier: str) -> str:
    i = (identifier or "").strip()
    if i.lower().startswith("arxiv:"):
        return "arXiv:" + i.split(":", 1)[1]
    if i.startswith("10."):
        return "DOI:" + i
    return ""


def run(connect) -> None:
    if state["running"]:
        return
    state.update(running=True, error="")
    con = connect()
    try:
        con.executescript(SCHEMA)
        have = {_norm(t) for (t,) in con.execute("SELECT title FROM papers")}
        seen = {s for (s,) in con.execute("SELECT s2_id FROM alerts")}
        folders = [f for (f,) in con.execute("SELECT DISTINCT folder FROM papers WHERE folder GLOB '[0-9]*'")]
        cutoff = dt.date.today().year - 1
        for f in folders:
            ids = [_pid(i) for (i,) in con.execute(
                "SELECT identifier FROM papers WHERE folder=? ORDER BY CASE status WHEN 'done' THEN 0 WHEN 'reading' THEN 1 ELSE 2 END, year DESC", (f,))]
            ids = [i for i in ids if i][:15]
            if not ids:
                continue
            try:
                recs = _recommend(ids)
            except Exception as e:  # noqa: BLE001
                state["error"] = f"Semantic Scholar unreachable ({e.__class__.__name__}); is the tablet online?"
                break
            for p in recs:
                if p["paperId"] in seen or _norm(p.get("title")) in have or (p.get("year") or 0) < cutoff:
                    continue
                seen.add(p["paperId"])
                au = ", ".join(a["name"] for a in (p.get("authors") or [])[:3]) + (" et al." if len(p.get("authors") or []) > 3 else "")
                con.execute("INSERT OR IGNORE INTO alerts(s2_id, folder, title, authors, year, venue, ref, url, abstract, found)"
                            " VALUES (?,?,?,?,?,?,?,?,?,?)",
                            (p["paperId"], f, p.get("title"), au, p.get("year"), p.get("venue") or "",
                             _ref(p.get("externalIds") or {}), p.get("url"), (p.get("abstract") or "")[:1200],
                             dt.date.today().isoformat()))
            con.commit()
            time.sleep(1.5)
        if not state["error"]:
            con.execute("INSERT OR REPLACE INTO kv VALUES ('alerts_last', ?)", (dt.date.today().isoformat(),))
            con.commit()
    finally:
        state.update(running=False, last=dt.datetime.now().isoformat(timespec="minutes"))
        con.close()


def listing(con, limit: int = 30) -> dict:
    con.executescript(SCHEMA)
    rows = con.execute("SELECT * FROM alerts WHERE state='new' ORDER BY found DESC, year DESC").fetchall()
    by: dict[str, list] = {}
    for r in rows:
        by.setdefault(r["folder"], []).append(r)
    mixed = []
    while any(by.values()) and len(mixed) < limit:         # one from each topic in turn
        for f in sorted(by):
            if by[f] and len(mixed) < limit:
                mixed.append(by[f].pop(0))
    rows = mixed
    last = con.execute("SELECT v FROM kv WHERE k='alerts_last'").fetchone()
    return {"papers": [dict(r) for r in rows], "last": last[0] if last else "", "state": state}


def mark(con, s2_id: str, new_state: str) -> None:
    con.execute("UPDATE alerts SET state=? WHERE s2_id=?", (new_state, s2_id))


def weekly(connect) -> None:
    """Daemon: every few hours, run if the last successful run is a week old."""
    def loop():
        time.sleep(120)
        while True:
            try:
                con = connect()
                con.executescript(SCHEMA)
                last = con.execute("SELECT v FROM kv WHERE k='alerts_last'").fetchone()
                con.close()
                if not last or dt.date.fromisoformat(last[0]) <= dt.date.today() - dt.timedelta(days=7):
                    run(connect)
            except Exception:  # noqa: BLE001
                pass
            time.sleep(6 * 3600)
    threading.Thread(target=loop, daemon=True).start()


def start(connect):
    threading.Thread(target=run, args=(connect,), daemon=True).start()
