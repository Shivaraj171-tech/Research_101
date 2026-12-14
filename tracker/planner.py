"""Deadline plans, the supervisor-meeting summary and paper takeaways (stdlib + SQLite only).

- Each deadline gets steps with hours. The steps are spread over the weeks left before it (finishing 3 days early),
  so every week has a target and Today's plan can name this week's step.
- The meeting summary collects what happened since the last meeting into Markdown.
- A takeaway is 3 lines in your own words about a finished paper, linked to a thesis chapter and claims.
"""
from __future__ import annotations

import datetime as dt
import json

SCHEMA = """
CREATE TABLE IF NOT EXISTS deadline_steps (
    id INTEGER PRIMARY KEY, deadline_id INTEGER NOT NULL, ord INTEGER NOT NULL DEFAULT 0,
    title TEXT NOT NULL, hours REAL NOT NULL DEFAULT 4, done INTEGER NOT NULL DEFAULT 0, done_day TEXT
);
CREATE TABLE IF NOT EXISTS takeaways (
    id INTEGER PRIMARY KEY, paper_id INTEGER NOT NULL, text TEXT NOT NULL, chapter_id INTEGER,
    created TEXT NOT NULL
);
"""
BUFFER_DAYS = 3

TEMPLATES = {
    "abstract": [("Pick the one result to lead with", 2), ("Make the key figure", 6), ("Write a first draft", 6),
                 ("Get supervisor feedback", 2), ("Revise and tighten to the word limit", 4), ("Final read and submit", 1)],
    "paper": [("Outline: claim, method, evidence", 4), ("Finish the experiments it needs", 30), ("Make the figures", 10),
              ("Draft method and results", 16), ("Draft intro, related work, conclusion", 12),
              ("Supervisor review", 4), ("Revise", 10), ("Format, references, submit", 3)],
    "other": [("Break it into steps", 1), ("Do the main work", 8), ("Check and hand in", 2)],
}


def _today() -> dt.date:
    return dt.date.today()


def _template(title: str) -> list:
    t = title.lower()
    if "abstract" in t:
        return TEMPLATES["abstract"]
    if any(w in t for w in ("paper", "submission", "conference", "journal", "iros", "icra", "rss", "case", "miccai")):
        return TEMPLATES["paper"]
    return TEMPLATES["other"]


def ensure_steps(con) -> None:
    """Deadlines without steps get a starting template (edit freely afterwards)."""
    for d in con.execute("SELECT id, title FROM deadlines WHERE done=0 AND id NOT IN (SELECT deadline_id FROM deadline_steps)").fetchall():
        for i, (t, h) in enumerate(_template(d["title"])):
            con.execute("INSERT INTO deadline_steps(deadline_id, ord, title, hours) VALUES (?,?,?,?)", (d["id"], i, t, h))
    con.commit()


def _week_start(d: dt.date) -> dt.date:
    return d - dt.timedelta(days=d.weekday())


def plans(con) -> dict:
    ensure_steps(con)
    today = _today()
    out = []
    for d in con.execute("SELECT * FROM deadlines WHERE done=0 ORDER BY due").fetchall():
        due = dt.date.fromisoformat(d["due"])
        steps = [dict(s) for s in con.execute("SELECT * FROM deadline_steps WHERE deadline_id=? ORDER BY ord, id", (d["id"],))]
        left = [s for s in steps if not s["done"]]
        finish = max(today, due - dt.timedelta(days=BUFFER_DAYS))
        weeks = []
        w = _week_start(today)
        while w <= finish:
            weeks.append(w)
            w += dt.timedelta(days=7)
        # spread the remaining hours evenly over the weeks, keeping step order
        total_left = sum(s["hours"] for s in left)
        per_week = total_left / max(1, len(weeks))
        acc = 0.0
        for s in left:
            idx = min(len(weeks) - 1, int(acc / per_week)) if per_week else 0
            s["week"] = weeks[idx].isoformat() if weeks else today.isoformat()
            acc += s["hours"]
        for s in steps:
            s.setdefault("week", None)
        done_h = sum(s["hours"] for s in steps if s["done"])
        total = sum(s["hours"] for s in steps) or 1
        this_week = [s for s in left if s["week"] == _week_start(today).isoformat()]
        days_left = (due - today).days
        out.append({"id": d["id"], "title": d["title"], "due": d["due"], "days_left": days_left, "finish_by": finish.isoformat(),
                    "steps": steps, "hours_left": round(total_left, 1), "hours_per_week": round(per_week, 1),
                    "pct": round(100 * done_h / total), "this_week": this_week,
                    "tight": per_week > 25})
    return {"plans": out, "today": today.isoformat(), "week": _week_start(today).isoformat()}


def today_step(con) -> dict | None:
    """The first open step of the nearest deadline that has work this week."""
    for p in plans(con)["plans"]:
        if p["this_week"]:
            s = p["this_week"][0]
            return {"deadline": p["title"], "deadline_id": p["id"], "step": s["title"], "step_id": s["id"],
                    "days_left": p["days_left"], "minutes": max(30, min(90, round(p["hours_per_week"] * 60 / 5 / 15) * 15))}
    return None


def save_step(con, b: dict) -> int:
    if b.get("id"):
        sid = int(b["id"])
        if "done" in b:
            con.execute("UPDATE deadline_steps SET done=?, done_day=? WHERE id=?",
                        (int(bool(b["done"])), _today().isoformat() if b["done"] else None, sid))
        if "title" in b:
            con.execute("UPDATE deadline_steps SET title=? WHERE id=?", (str(b["title"]).strip()[:200] or "Step", sid))
        if "hours" in b:
            con.execute("UPDATE deadline_steps SET hours=? WHERE id=?", (max(0.5, min(200.0, float(b["hours"]))), sid))
    else:
        did = int(b["deadline_id"])
        n = con.execute("SELECT COALESCE(MAX(ord), -1) + 1 FROM deadline_steps WHERE deadline_id=?", (did,)).fetchone()[0]
        sid = con.execute("INSERT INTO deadline_steps(deadline_id, ord, title, hours) VALUES (?,?,?,?)",
                          (did, n, str(b.get("title", "New step")).strip()[:200] or "New step",
                           max(0.5, min(200.0, float(b.get("hours") or 4))))).lastrowid
    con.commit()
    return sid


def delete_step(con, sid: int) -> None:
    con.execute("DELETE FROM deadline_steps WHERE id=?", (sid,))
    con.commit()


# ------------------------------------------------------------------ meeting summary
def meeting_summary(con, since: str = "") -> dict:
    today = _today()
    if not since:
        r = con.execute("SELECT day FROM meetings WHERE day < ? ORDER BY day DESC LIMIT 1", (today.isoformat(),)).fetchone()
        since = r[0] if r else (today - dt.timedelta(days=7)).isoformat()
    s, e = since, today.isoformat()
    rows = lambda sql, *a: [dict(x) for x in con.execute(sql, a)]  # noqa: E731
    one = lambda sql, *a: con.execute(sql, a).fetchone()[0] or 0   # noqa: E731
    has = lambda t: con.execute("SELECT 1 FROM sqlite_master WHERE name=?", (t,)).fetchone()  # noqa: E731
    minutes = one("SELECT SUM(minutes) FROM log WHERE day > ? AND day <= ?", s, e)
    read = rows("""SELECT DISTINCT p.title, p.year, p.status FROM reading_pos r JOIN papers p ON p.id=r.paper_id
                   WHERE substr(r.updated,1,10) > ? ORDER BY r.updated DESC LIMIT 10""", s)
    finished = rows("SELECT title, year FROM papers WHERE status='done' AND substr(updated,1,10) > ? ORDER BY updated DESC", s)
    takes = rows("""SELECT t.text, p.title FROM takeaways t JOIN papers p ON p.id=t.paper_id
                    WHERE substr(t.created,1,10) > ? ORDER BY t.id""", s) if has("takeaways") else []
    words = one("SELECT SUM(words) FROM writing_days WHERE day > ? AND day <= ?", s, e) if has("writing_days") else 0
    chapters = rows("SELECT title, status FROM chapters WHERE substr(updated,1,10) > ? AND status != 'outline' ORDER BY ord", s) if has("chapters") else []
    runs = rows("""SELECT x.code, x.title, r.day, r.note, r.outcome FROM exp_runs r JOIN experiments x ON x.id=r.exp_id
                   WHERE r.day > ? ORDER BY r.day""", s) if has("exp_runs") else []
    stuck = rows("SELECT day, text FROM notebook WHERE kind='problem' AND day > ? ORDER BY day", s)
    results = rows("SELECT day, text FROM notebook WHERE kind='result' AND day > ? ORDER BY day", s)
    last = con.execute("SELECT * FROM meetings WHERE day <= ? ORDER BY day DESC, id DESC LIMIT 1", (s,)).fetchone()
    acts = json.loads(last["actions"] or "[]") if last else []
    refl = con.execute("SELECT v FROM kv WHERE k LIKE 'review:%' ORDER BY k DESC LIMIT 1").fetchone()
    refl = json.loads(refl[0]) if refl else {}
    pl = plans(con)["plans"][:3]

    def first_line(t: str, n: int = 160) -> str:
        t = " ".join(str(t).split())
        return t if len(t) <= n else t[: n - 1] + "…"

    md = [f"# Progress since {s}", "", f"{minutes / 60:.1f} h logged · {len(read)} papers opened · {words} thesis words · {len(runs)} experiment runs", ""]
    if last and acts:
        md += ["## Actions from the last meeting", *[f"- [{'x' if a.get('done') else ' '}] {a['text']}" for a in acts], ""]
    if finished or takes or read:
        md += ["## Reading"]
        md += [f"- Finished: {p['title']} ({p['year'] or ''})" for p in finished]
        md += [f"- Takeaway, {t['title']}: {first_line(t['text'], 220)}" for t in takes]
        md += [f"- Reading: {p['title']}" for p in read if p["status"] != "done"][:5]
        md.append("")
    if words or chapters:
        md += ["## Writing", f"- {words} words written"] + [f"- {c['title']} ({c['status']})" for c in chapters] + [""]
    if runs or results:
        md += ["## Experiments"] + [f"- {r['code']} {r['title']}, {r['day']}: {first_line(r['note'])}{' (' + r['outcome'] + ')' if r['outcome'] else ''}" for r in runs]
        md += [f"- Result, {r['day']}: {first_line(r['text'])}" for r in results] + [""]
    if pl:
        md += ["## Deadlines"] + [f"- {p['title']}: {p['days_left']} days left, {p['pct']}% of steps done, {p['hours_left']} h to go"
                                  + (" (tight)" if p["tight"] else "") for p in pl] + [""]
    if stuck or refl.get("stuck"):
        md += ["## Where I'm stuck / questions"] + [f"- {first_line(x['text'])}" for x in stuck]
        if refl.get("stuck"):
            md.append(f"- {first_line(refl['stuck'], 300)}")
        md.append("")
    if refl.get("next"):
        md += ["## Plan for next", f"- {first_line(refl['next'], 300)}", ""]
    return {"since": s, "markdown": "\n".join(md).strip() + "\n"}


# ------------------------------------------------------------------ takeaways
def save_takeaway(con, b: dict, now: str) -> int:
    text = str(b.get("text", "")).strip()
    if not text:
        raise ValueError("Write a line or two first")
    pid = int(b["paper_id"])
    ch = int(b["chapter_id"]) if b.get("chapter_id") else None
    tid = con.execute("INSERT INTO takeaways(paper_id, text, chapter_id, created) VALUES (?,?,?,?)",
                      (pid, text[:2000], ch, now)).lastrowid
    for cl in b.get("claims", []):
        con.execute("""INSERT INTO claim_links(claim_id, paper_id, stance, note) VALUES (?,?,?,?)
                       ON CONFLICT(claim_id, paper_id) DO UPDATE SET stance=excluded.stance, note=excluded.note""",
                    (int(cl["id"]), pid, cl.get("stance") if cl.get("stance") in ("supports", "challenges", "related") else "supports",
                     text[:500]))
    con.commit()
    return tid


def takeaways(con, chapter_id: int | None = None, paper_id: int | None = None) -> list[dict]:
    sql = "SELECT t.*, p.title, p.authors, p.year FROM takeaways t JOIN papers p ON p.id=t.paper_id"
    if chapter_id:
        return [dict(r) for r in con.execute(sql + " WHERE t.chapter_id=? ORDER BY t.id DESC", (chapter_id,))]
    if paper_id:
        return [dict(r) for r in con.execute(sql + " WHERE t.paper_id=? ORDER BY t.id DESC", (paper_id,))]
    return [dict(r) for r in con.execute(sql + " ORDER BY t.id DESC LIMIT 50")]
