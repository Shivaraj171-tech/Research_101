"""Lab notebook, supervisor meetings and the weekly review (stdlib + SQLite only)."""
from __future__ import annotations

import datetime as dt
import json

SCHEMA = """
CREATE TABLE IF NOT EXISTS notebook (
    id INTEGER PRIMARY KEY,
    day TEXT NOT NULL,                 -- YYYY-MM-DD
    project TEXT NOT NULL DEFAULT '',  -- e.g. stage0, CBF sim, ultrasound phantom
    kind TEXT NOT NULL DEFAULT 'note', -- note | experiment | result | idea | problem
    text TEXT NOT NULL,
    run_id INTEGER,                    -- optional link to a run on the Research page
    created TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS notebook_day ON notebook(day);
CREATE TABLE IF NOT EXISTS meetings (
    id INTEGER PRIMARY KEY,
    day TEXT NOT NULL,
    who TEXT NOT NULL DEFAULT 'Supervisor',
    agenda TEXT NOT NULL DEFAULT '',
    notes TEXT NOT NULL DEFAULT '',
    actions TEXT NOT NULL DEFAULT '[]', -- JSON [{"text":..., "done":bool, "due": "YYYY-MM-DD"|""}]
    created TEXT NOT NULL
);
"""
KINDS = ("note", "experiment", "result", "idea", "problem")


def _now() -> str:
    return dt.datetime.now().isoformat(timespec="seconds")


def notebook(con, q: str = "", limit: int = 200) -> dict:
    sql, args = "SELECT * FROM notebook", []
    if q:
        sql += " WHERE text LIKE ? OR project LIKE ?"
        args = [f"%{q}%"] * 2
    rows = [dict(r) for r in con.execute(sql + " ORDER BY day DESC, id DESC LIMIT ?", (*args, limit))]
    projects = [r[0] for r in con.execute(
        "SELECT project FROM notebook WHERE project<>'' GROUP BY project ORDER BY MAX(day) DESC LIMIT 20")]
    return {"entries": rows, "projects": projects, "kinds": KINDS}


def save_entry(con, b: dict) -> None:
    text = str(b.get("text", "")).strip()
    if not text:
        raise ValueError("write something first")
    kind = b.get("kind") if b.get("kind") in KINDS else "note"
    day = str(b.get("day") or dt.date.today().isoformat())[:10]
    project = str(b.get("project", "")).strip()[:60]
    if b.get("id"):
        con.execute("UPDATE notebook SET day=?, project=?, kind=?, text=? WHERE id=?",
                    (day, project, kind, text, int(b["id"])))
    else:
        con.execute("INSERT INTO notebook(day, project, kind, text, run_id, created) VALUES (?,?,?,?,?,?)",
                    (day, project, kind, text, b.get("run_id"), _now()))
    con.commit()


def meetings(con) -> list[dict]:
    out = []
    for r in con.execute("SELECT * FROM meetings ORDER BY day DESC, id DESC LIMIT 60"):
        m = dict(r)
        m["actions"] = json.loads(m["actions"] or "[]")
        out.append(m)
    return out


def save_meeting(con, b: dict) -> int:
    acts = [{"text": str(a.get("text", "")).strip(), "done": bool(a.get("done")), "due": str(a.get("due") or "")[:10]}
            for a in b.get("actions", []) if str(a.get("text", "")).strip()]
    vals = (str(b.get("day") or dt.date.today().isoformat())[:10], str(b.get("who") or "Supervisor").strip()[:60],
            str(b.get("agenda", "")), str(b.get("notes", "")), json.dumps(acts))
    if b.get("id"):
        con.execute("UPDATE meetings SET day=?, who=?, agenda=?, notes=?, actions=? WHERE id=?", (*vals, int(b["id"])))
        mid = int(b["id"])
    else:
        mid = con.execute("INSERT INTO meetings(day, who, agenda, notes, actions, created) VALUES (?,?,?,?,?,?)",
                          (*vals, _now())).lastrowid
    # actions with a due date also become deadlines, so they show on Today and in notifications
    for a in acts:
        if a["due"] and not a["done"]:
            title = f"{a['text']} (from meeting {vals[0]})"[:200]
            if not con.execute("SELECT 1 FROM deadlines WHERE title=?", (title,)).fetchone():
                con.execute("INSERT INTO deadlines(title, due, note, done) VALUES (?,?,?,0)",
                            (title, a["due"], f"Action from your meeting with {vals[1]}"))
    con.commit()
    return mid


def week(con, offset: int = 0) -> dict:
    """What happened in one week (Monday to Sunday); offset -1 = last week."""
    today = dt.date.today()
    start = today - dt.timedelta(days=today.weekday()) + dt.timedelta(weeks=offset)
    end = start + dt.timedelta(days=6)
    s, e = start.isoformat(), end.isoformat()
    one = lambda sql, *a: con.execute(sql, a).fetchone()[0] or 0  # noqa: E731
    tags = {r[0] or "other": r[1] for r in con.execute(
        "SELECT tag, SUM(minutes) FROM log WHERE day BETWEEN ? AND ? GROUP BY tag ORDER BY 2 DESC", (s, e))}
    prev = dict(con.execute("SELECT 'm', SUM(minutes) FROM log WHERE day BETWEEN ? AND ?",
                            ((start - dt.timedelta(days=7)).isoformat(), (start - dt.timedelta(days=1)).isoformat())
                            ).fetchall()).get("m") or 0
    key = f"review:{start.isocalendar()[0]}-W{start.isocalendar()[1]:02d}"
    row = con.execute("SELECT v FROM kv WHERE k=?", (key,)).fetchone()
    return {
        "key": key, "start": s, "end": e,
        "minutes": sum(tags.values()), "prev_minutes": prev, "by_tag": tags,
        "days_logged": one("SELECT COUNT(DISTINCT day) FROM log WHERE day BETWEEN ? AND ?", s, e),
        "papers_opened": [dict(r) for r in con.execute(
            "SELECT r.doc, r.page, r.pages, p.title FROM reading_pos r LEFT JOIN papers p ON p.id=r.paper_id "
            "WHERE substr(r.updated,1,10) BETWEEN ? AND ? ORDER BY r.updated DESC LIMIT 12", (s, e))],
        "highlights": one("SELECT COUNT(*) FROM annotations WHERE substr(created,1,10) BETWEEN ? AND ?", s, e),
        "cards_reviewed": one("SELECT COUNT(*) FROM reviews WHERE day BETWEEN ? AND ?", s, e),
        "notebook": one("SELECT COUNT(*) FROM notebook WHERE day BETWEEN ? AND ?", s, e),
        "meetings": one("SELECT COUNT(*) FROM meetings WHERE day BETWEEN ? AND ?", s, e),
        "log": [dict(r) for r in con.execute(
            "SELECT day, minutes, tag, text FROM log WHERE day BETWEEN ? AND ? ORDER BY day", (s, e))],
        "upcoming": [dict(r) for r in con.execute(
            "SELECT title, due FROM deadlines WHERE done=0 AND due BETWEEN ? AND ? ORDER BY due",
            (today.isoformat(), (today + dt.timedelta(days=21)).isoformat()))],
        "open_actions": [a | {"meeting": m["day"]} for m in meetings(con)[:6] for a in m["actions"]
                     if not a["done"] and not a["due"]],  # dated ones are already deadlines
        "reflection": json.loads(row["v"]) if row else {"well": "", "stuck": "", "next": ""},
        "trend": trend(con, start),
    }


def trend(con, start: dt.date, weeks: int = 8) -> list[dict]:
    """The last 8 weeks up to this one: study hours, cards reviewed, words written, experiment runs."""
    out = []
    has = lambda tbl: con.execute("SELECT 1 FROM sqlite_master WHERE name=?", (tbl,)).fetchone()  # noqa: E731
    for i in range(weeks - 1, -1, -1):
        s = start - dt.timedelta(weeks=i)
        e = s + dt.timedelta(days=6)
        a = (s.isoformat(), e.isoformat())
        one = lambda sql: con.execute(sql, a).fetchone()[0] or 0  # noqa: E731
        out.append({"week": a[0],
                    "hours": round(one("SELECT SUM(minutes) FROM log WHERE day BETWEEN ? AND ?") / 60, 1),
                    "cards": one("SELECT COUNT(*) FROM reviews WHERE day BETWEEN ? AND ?"),
                    "words": one("SELECT SUM(words) FROM writing_days WHERE day BETWEEN ? AND ?") if has("writing_days") else 0,
                    "runs": one("SELECT COUNT(*) FROM exp_runs WHERE day BETWEEN ? AND ?") if has("exp_runs") else 0})
    return out


def save_reflection(con, b: dict) -> None:
    key = str(b.get("key", ""))
    if not key.startswith("review:"):
        raise ValueError("bad week")
    val = {k: str(b.get(k, ""))[:4000] for k in ("well", "stuck", "next")}
    con.execute("INSERT OR REPLACE INTO kv(k, v) VALUES (?,?)", (key, json.dumps(val)))
    con.commit()
