"""Maths practice: a few worked problems a day from courses/maths-practice.json.

Leitner boxes: a problem you get right comes back after 1, 3, 7, 14, then 30 days; a miss comes back tomorrow.
Typed answers are checked against the problem's numbers (2% tolerance). "Add to flashcards" puts it in
the deck "Maths practice", where FSRS takes over.
"""
from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path

import learn

SCHEMA = """
CREATE TABLE IF NOT EXISTS maths_state (
    id TEXT PRIMARY KEY, box INTEGER NOT NULL DEFAULT 0, due TEXT NOT NULL,
    tries INTEGER NOT NULL DEFAULT 0, right INTEGER NOT NULL DEFAULT 0, last TEXT
);
"""
GAPS = [1, 3, 7, 14, 30]
PER_DAY = 3
_data: dict | None = None


def data(repo_tracker: Path) -> dict:
    global _data
    if _data is None:
        _data = json.loads((repo_tracker / "courses" / "maths-practice.json").read_text(encoding="utf-8"))
    return _data


def _today() -> str:
    return dt.date.today().isoformat()


def today(con, root: Path, topic: str = "") -> dict:
    d = data(root)
    st = {r["id"]: dict(r) for r in con.execute("SELECT * FROM maths_state")}
    probs = [p for p in d["problems"] if not topic or p["topic"] == topic]
    done_today = [p["id"] for p in probs if (st.get(p["id"]) or {}).get("last") == _today()]
    due = [p for p in probs if p["id"] in st and st[p["id"]]["due"] <= _today() and p["id"] not in done_today]
    new = sorted((p for p in probs if p["id"] not in st), key=lambda p: (p["level"], list(d["topics"]).index(p["topic"])))
    # spread new problems across topics: one per topic in turn
    seen, spread = set(), []
    for p in new:
        if p["topic"] not in seen:
            seen.add(p["topic"])
            spread.append(p)
    spread += [p for p in new if p not in spread]
    want = max(0, PER_DAY - len(done_today)) if not topic else 8
    pick = (due + spread)[:want]
    total = len(d["problems"])
    learnt = sum(1 for s in st.values() if s["box"] >= 2)
    return {"problems": [_public(p, st.get(p["id"])) for p in pick], "done_today": len(done_today), "per_day": PER_DAY,
            "topics": d["topics"], "note": d.get("note", ""), "learnt": learnt, "total": total,
            "by_topic": {k: sum(1 for p in d["problems"] if p["topic"] == k) for k in d["topics"]}}


def _public(p: dict, s: dict | None) -> dict:
    return {k: p[k] for k in ("id", "topic", "level", "q", "hint", "steps", "answer")} | {"box": (s or {}).get("box", 0), "seen": bool(s)}


def _nums(text: str) -> list[float]:
    t = text.replace("−", "-").replace(",", "")
    out = []
    for m in re.finditer(r"(-?\d+(?:\.\d+)?(?:e-?\d+)?)\s*(%|ms\b)?", t):
        v, unit = float(m.group(1)), m.group(2)
        out.append(v / 100 if unit == "%" else v / 1000 if unit == "ms" else v)
    return out


def check(root: Path, pid: str, typed: str) -> bool | None:
    p = next(x for x in data(root)["problems"] if x["id"] == pid)
    want = p.get("check") or []
    got = _nums(typed)
    if not want or not got:
        return None
    close = lambda a, b: abs(a - b) <= max(0.02 * abs(b), 0.005)   # noqa: E731
    return all(any(close(g, w) for g in got) for w in want)


def grade(con, pid: str, right: bool) -> dict:
    s = con.execute("SELECT * FROM maths_state WHERE id=?", (pid,)).fetchone()
    box = (s["box"] + 1 if s else 1) if right else 0
    gap = GAPS[min(box, len(GAPS) - 1)] if right else 1
    due = (dt.date.today() + dt.timedelta(days=gap)).isoformat()
    con.execute("""INSERT INTO maths_state(id, box, due, tries, right, last) VALUES (?,?,?,?,?,?)
                   ON CONFLICT(id) DO UPDATE SET box=excluded.box, due=excluded.due, tries=tries+1,
                   right=right+excluded.right, last=excluded.last""", (pid, box, due, 1, int(right), _today()))
    con.commit()
    return {"due": due, "days": gap}


def to_card(con, root: Path, pid: str) -> bool:
    p = next(x for x in data(root)["problems"] if x["id"] == pid)
    back = f"{p['answer']}\n\n" + "\n".join(f"{i}. {s}" for i, s in enumerate(p["steps"], 1))
    n = learn._insert(con, f"maths:{pid}", "Maths practice", "basic", p["q"], back)
    con.commit()
    return bool(n)
