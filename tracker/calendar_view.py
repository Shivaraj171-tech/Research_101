"""Lumen calendar: your own events plus everything the platform already knows about, on one timeline.

Sources: events (yours), deadlines, supervisor meetings and their dated actions, study log / focus
sessions, flashcards coming due, and the Sunday weekly review. Export as .ics for other calendars.
"""
from __future__ import annotations

import datetime as dt
import json

SCHEMA = """
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    day TEXT NOT NULL,                  -- YYYY-MM-DD (start)
    start TEXT NOT NULL DEFAULT '',     -- HH:MM, '' = all day
    end TEXT NOT NULL DEFAULT '',       -- HH:MM
    kind TEXT NOT NULL DEFAULT 'event', -- event | class | lab | conference | personal | plan
    note TEXT NOT NULL DEFAULT '',
    repeat TEXT NOT NULL DEFAULT '',    -- '' | weekly | daily
    until TEXT NOT NULL DEFAULT '',     -- last day for repeats
    done INTEGER NOT NULL DEFAULT 0,
    created TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS events_day ON events(day);
"""
KINDS = ("event", "class", "lab", "conference", "personal", "plan")


def _d(s: str) -> dt.date:
    return dt.date.fromisoformat(s[:10])


def items(con, start: str, end: str) -> list[dict]:
    """Everything between start and end (inclusive), as calendar items."""
    s, e = _d(start), _d(end)
    S, E = s.isoformat(), e.isoformat()
    out: list[dict] = []
    for r in con.execute("SELECT * FROM events WHERE day<=? AND (day>=? OR repeat<>'')", (E, S)):
        r = dict(r)
        first, last = _d(r["day"]), min(e, _d(r["until"]) if r["until"] else e)
        step = {"weekly": 7, "daily": 1}.get(r["repeat"])
        days = [first] if not step else [first + dt.timedelta(days=i * step)
                                         for i in range(0, ((last - first).days // step) + 1)]
        for d in days:
            if s <= d <= e:
                out.append({"src": "event", "id": r["id"], "day": d.isoformat(), "start": r["start"], "end": r["end"],
                            "title": r["title"], "kind": r["kind"], "note": r["note"], "repeat": r["repeat"],
                            "done": bool(r["done"])})
    for r in con.execute("SELECT id, title, due, note, done FROM deadlines WHERE due BETWEEN ? AND ?", (S, E)):
        out.append({"src": "deadline", "id": r["id"], "day": r["due"], "start": "", "end": "", "title": r["title"],
                    "kind": "deadline", "note": r["note"], "done": bool(r["done"])})
    for r in con.execute("SELECT id, day, who, agenda, actions FROM meetings WHERE day BETWEEN ? AND ?", (S, E)):
        out.append({"src": "meeting", "id": r["id"], "day": r["day"], "start": "", "end": "",
                    "title": f"Meeting: {r['who']}", "kind": "meeting", "note": r["agenda"][:300], "done": False})
    for r in con.execute("SELECT day, SUM(minutes) m, COUNT(*) n FROM log WHERE day BETWEEN ? AND ? GROUP BY day", (S, E)):
        if r["m"]:
            out.append({"src": "log", "id": 0, "day": r["day"], "start": "", "end": "", "kind": "studied",
                        "title": f"Studied {r['m'] / 60:.1f} h", "note": f"{r['n']} log entries", "done": True})
    today = dt.date.today()
    for r in con.execute("SELECT due, COUNT(*) n FROM cards WHERE suspended=0 AND due BETWEEN ? AND ? GROUP BY due",
                         (max(S, today.isoformat()), E)):
        out.append({"src": "cards", "id": 0, "day": r["due"], "start": "", "end": "", "kind": "cards",
                    "title": f"{r['n']} cards due", "note": "", "done": False})
    d = s + dt.timedelta(days=(6 - s.weekday()) % 7)
    while d <= e:
        if d >= today:
            out.append({"src": "review", "id": 0, "day": d.isoformat(), "start": "", "end": "", "kind": "review",
                        "title": "Weekly review", "note": "Research → Weekly review", "done": False})
        d += dt.timedelta(days=7)
    try:                                    # deadline-plan steps, on the Monday of the week they belong to
        import planner
        for pl in planner.plans(con)["plans"]:
            for st in pl["steps"]:
                if st["done"] or not st.get("week"):
                    continue
                day = max(_d(st["week"]), today)
                if s <= day <= e:
                    out.append({"src": "step", "id": st["id"], "day": day.isoformat(), "start": "", "end": "", "kind": "plan",
                                "title": f"{pl['title'].split(' ')[0]}: {st['title']} ({st['hours']:g} h)", "note": pl["title"], "done": False})
    except Exception:                       # the calendar must still load if the plan can't be built
        pass
    order = {"deadline": 0, "meeting": 1}
    out.sort(key=lambda x: (x["day"], x["start"] or "~", order.get(x["kind"], 5)))
    return out


def save(con, b: dict) -> int:
    title = str(b.get("title", "")).strip()[:200]
    if not title:
        raise ValueError("give the event a title")
    day = str(b.get("day") or dt.date.today().isoformat())[:10]
    _d(day)
    tm = lambda v: str(v or "")[:5] if len(str(v or "")) >= 4 else ""  # noqa: E731
    vals = (title, day, tm(b.get("start")), tm(b.get("end")),
            b.get("kind") if b.get("kind") in KINDS else "event", str(b.get("note", ""))[:2000],
            b.get("repeat") if b.get("repeat") in ("weekly", "daily") else "", str(b.get("until") or "")[:10],
            1 if b.get("done") else 0)
    if b.get("id"):
        con.execute("UPDATE events SET title=?, day=?, start=?, end=?, kind=?, note=?, repeat=?, until=?, done=? "
                    "WHERE id=?", (*vals, int(b["id"])))
        eid = int(b["id"])
    else:
        eid = con.execute("INSERT INTO events(title, day, start, end, kind, note, repeat, until, done, created) "
                          "VALUES (?,?,?,?,?,?,?,?,?,?)", (*vals, dt.datetime.now().isoformat(timespec="seconds"))).lastrowid
    con.commit()
    return eid


def today_items(con) -> list[dict]:
    t = dt.date.today().isoformat()
    return [x for x in items(con, t, t) if x["src"] in ("event", "deadline", "meeting")]


def ics(con, days_back: int = 30, days_ahead: int = 365) -> str:
    """Your events, deadlines and meetings as an iCalendar file."""
    t = dt.date.today()
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Lumen OS//Calendar//EN", "X-WR-CALNAME:Lumen"]
    stamp = dt.datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    esc = lambda s: str(s).replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")  # noqa: E731
    for x in items(con, (t - dt.timedelta(days=days_back)).isoformat(), (t + dt.timedelta(days=days_ahead)).isoformat()):
        if x["src"] not in ("event", "deadline", "meeting"):
            continue
        d = x["day"].replace("-", "")
        lines += ["BEGIN:VEVENT", f"UID:lumen-{x['src']}-{x['id']}-{d}@lumen", f"DTSTAMP:{stamp}"]
        if x["start"]:
            lines.append(f"DTSTART:{d}T{x['start'].replace(':', '')}00")
            lines.append(f"DTEND:{d}T{(x['end'] or x['start']).replace(':', '')}00")
        else:
            nxt = (_d(x["day"]) + dt.timedelta(days=1)).isoformat().replace("-", "")
            lines += [f"DTSTART;VALUE=DATE:{d}", f"DTEND;VALUE=DATE:{nxt}"]
        lines += [f"SUMMARY:{esc(x['title'])}", f"DESCRIPTION:{esc(x['note'])}", f"CATEGORIES:{x['kind']}", "END:VEVENT"]
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"


def dump(x) -> str:
    return json.dumps(x)
