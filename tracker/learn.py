"""Learning features for the PhD tracker: flashcards with spaced repetition,
quizzes, self-explanations and a "gaps" report.

Standard library only. Cards are seeded from material already in the repo:

* scripts/paper_quiz.py  QUIZ      -> multiple-choice cards, one deck per paper
* scripts/paper_quiz.py  GLOSSARY  -> term/definition cards ("Glossary")
* library/library.csv    why_it_matters -> "why does this paper matter?" cards,
                                      one deck per library folder

Seeding is idempotent: every seeded card has a unique `source`, so re-running
adds new material and never duplicates or resets your review history.
"""

from __future__ import annotations

import csv
import datetime as dt
import json
import math
import runpy
import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS cards (
    id INTEGER PRIMARY KEY,
    deck TEXT NOT NULL,
    kind TEXT NOT NULL DEFAULT 'basic',     -- basic | mcq
    front TEXT NOT NULL,
    back TEXT NOT NULL DEFAULT '',
    options TEXT NOT NULL DEFAULT '[]',     -- JSON list (mcq)
    answer INTEGER NOT NULL DEFAULT -1,     -- index into options (mcq)
    source TEXT UNIQUE,                     -- seed key; NULL for cards you write
    ease REAL NOT NULL DEFAULT 2.5,
    interval INTEGER NOT NULL DEFAULT 0,    -- days
    reps INTEGER NOT NULL DEFAULT 0,
    lapses INTEGER NOT NULL DEFAULT 0,
    due TEXT,                               -- YYYY-MM-DD; NULL = new, never shown
    suspended INTEGER NOT NULL DEFAULT 0,
    created TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS cards_due ON cards(due);

CREATE TABLE IF NOT EXISTS reviews (
    id INTEGER PRIMARY KEY,
    card_id INTEGER NOT NULL REFERENCES cards(id) ON DELETE CASCADE,
    day TEXT NOT NULL,
    grade INTEGER NOT NULL,                 -- 0 again, 1 hard, 2 good, 3 easy
    at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS reviews_card ON reviews(card_id);

CREATE TABLE IF NOT EXISTS explanations (
    id INTEGER PRIMARY KEY,
    topic TEXT NOT NULL,                    -- paper title or concept
    paper_id INTEGER,
    text TEXT NOT NULL,
    rating TEXT NOT NULL DEFAULT '',        -- got-it | partly | missed
    created TEXT NOT NULL
);
"""

GRADES = {0: "again", 1: "hard", 2: "good", 3: "easy"}


def today() -> dt.date:
    return dt.date.today()


def now() -> str:
    return dt.datetime.now().isoformat(timespec="seconds")


def init(con: sqlite3.Connection, repo_root: Path) -> int:
    con.executescript(SCHEMA)
    cols = {r[1] for r in con.execute("PRAGMA table_info(cards)")}
    for col, typ in (("stability", "REAL"), ("difficulty", "REAL"), ("last_review", "TEXT")):
        if col not in cols:   # FSRS memory state (added 2026-12-14); NULL until the card's next review
            con.execute(f"ALTER TABLE cards ADD COLUMN {col} {typ}")
    return seed(con, repo_root)


def _insert(con, source, deck, kind, front, back="", options=None, answer=-1) -> int:
    cur = con.execute(
        "INSERT OR IGNORE INTO cards(source, deck, kind, front, back, options, answer, created)"
        " VALUES (?,?,?,?,?,?,?,?)",
        (source, deck, kind, front, back, json.dumps(options or []), answer, now()),
    )
    return cur.rowcount


def seed(con: sqlite3.Connection, repo_root: Path) -> int:
    added = 0
    quiz_file = repo_root / "scripts" / "paper_quiz.py"
    if quiz_file.exists():
        data = runpy.run_path(str(quiz_file))  # plain data module: QUIZ, GLOSSARY
        for paper, qs in data.get("QUIZ", {}).items():
            for i, (q, opts, ans, why) in enumerate(qs):
                added += _insert(con, f"quiz:{paper}:{i}", f"Paper: {paper}", "mcq", q, why, opts, ans)
        for term, meaning in data.get("GLOSSARY", {}).items():
            added += _insert(con, f"gloss:{term}", "Glossary", "basic",
                             f"What is {term}?", meaning)
    lib = repo_root / "library" / "library.csv"
    if lib.exists():
        with lib.open(newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                title, why = (r.get("title") or "").strip(), (r.get("why_it_matters") or "").strip()
                if not title or not why:
                    continue
                deck = (r.get("folder") or "library").split("-", 1)[-1].replace("-", " ").capitalize()
                who = (r.get("authors") or "").split(",")[0].strip()
                label = f"{title} ({who + ', ' if who else ''}{r.get('year', '')})"
                added += _insert(con, f"why:{title}", deck, "basic",
                                 f"Why does this paper matter for your thesis?\n\n{label}", why)
    con.commit()
    return added


# ------------------------------------------------------------------ scheduling

# FSRS-6 (Free Spaced Repetition Scheduler, open-spaced-repetition.github.io), default parameters, whole days.
# It models each card's memory with stability S (days until recall drops to 90%) and difficulty D (1-10),
# and schedules the next review for when recall is predicted to fall to RETENTION.
W = [0.212, 1.2931, 2.3065, 8.2956, 6.4133, 0.8334, 3.0194, 0.001, 1.8722, 0.1666, 0.796, 1.4835,
     0.0614, 0.2629, 1.6483, 0.6014, 1.8729, 0.5425, 0.0912, 0.0658, 0.1542]
RETENTION = 0.9
MAX_IVL = 3650


def _decay():
    return -W[20]


def _factor():
    return 0.9 ** (1 / _decay()) - 1


def recall(elapsed: float, s: float) -> float:
    return (1 + _factor() * elapsed / s) ** _decay()


def _clamp_d(d):
    return min(10.0, max(1.0, d))


def _d0(g):
    return _clamp_d(W[4] - math.exp(W[5] * (g - 1)) + 1)


def _interval(s: float) -> int:
    ivl = s / _factor() * (RETENTION ** (1 / _decay()) - 1)
    return int(min(MAX_IVL, max(1, round(ivl))))


def schedule(card, grade: int) -> dict:
    """FSRS update. grade 0 again, 1 hard, 2 good, 3 easy (FSRS ratings 1-4). Returns the new fields."""
    g = grade + 1
    s, d = card["stability"], card["difficulty"]
    reps, lapses = card["reps"], card["lapses"]
    last = card["last_review"]
    if s is None or d is None:
        if reps == 0:                                   # brand new card
            s, d = W[g - 1], _d0(g)
            return _out(s, d, reps + 1, lapses + (g == 1), g)
        s = max(1.0, float(card["interval"] or 1))      # a card scheduled by the old method: start from its interval
        d = _clamp_d(11 - 4 * (card["ease"] - 1.3))    # ease 1.3..2.8 -> difficulty ~11..5
    elapsed = max(0, (today() - dt.date.fromisoformat(last)).days) if last else int(card["interval"] or 0)
    if elapsed == 0:                                    # reviewed again the same day
        s2 = s * math.exp(W[17] * (g - 3 + W[18])) * s ** -W[19]
        s = max(s2, s) if g >= 3 else s2
    else:
        r = recall(elapsed, s)
        if g == 1:
            s = min(s, W[11] * d ** -W[12] * ((s + 1) ** W[13] - 1) * math.exp(W[14] * (1 - r)))
        else:
            s = s * (math.exp(W[8]) * (11 - d) * s ** -W[9] * (math.exp(W[10] * (1 - r)) - 1)
                     * (W[15] if g == 2 else 1) * (W[16] if g == 4 else 1) + 1)
    dd = -W[6] * (g - 3)
    d = _clamp_d(W[7] * _d0(4) + (1 - W[7]) * (d + dd * (10 - d) / 9))
    return _out(max(0.01, s), d, reps + 1, lapses + (g == 1), g)


def _out(s, d, reps, lapses, g):
    ivl = 0 if g == 1 else _interval(s)               # "again": see it again today
    return {"stability": s, "difficulty": d, "interval": ivl, "reps": reps, "lapses": lapses,
            "ease": round(1.3 + (11 - d) / 4, 2), "due": (today() + dt.timedelta(days=ivl)).isoformat()}


def preview(card) -> dict:
    """Next interval in days for each grade, shown on the buttons."""
    return {gr: schedule(card, gr)["interval"] for gr in GRADES}


def review(con: sqlite3.Connection, card_id: int, grade: int) -> dict:
    if grade not in GRADES:
        raise ValueError("grade must be 0-3")
    card = con.execute("SELECT * FROM cards WHERE id=?", (card_id,)).fetchone()
    if not card:
        raise ValueError("no such card")
    new = schedule(card, grade)
    con.execute("UPDATE cards SET ease=?, interval=?, reps=?, lapses=?, due=?, stability=?, difficulty=?, last_review=?"
                " WHERE id=?", (new["ease"], new["interval"], new["reps"], new["lapses"], new["due"],
                               new["stability"], new["difficulty"], today().isoformat(), card_id))
    con.execute("INSERT INTO reviews(card_id, day, grade, at) VALUES (?,?,?,?)",
                (card_id, today().isoformat(), grade, now()))
    con.commit()
    return new


def _rows(con, sql, args=()):
    return [dict(r) for r in con.execute(sql, args).fetchall()]


def _card(d: dict) -> dict:
    d["options"] = json.loads(d.get("options") or "[]")
    if "reps" in d and "stability" in d:
        d["next"] = preview(d)
    return d


def new_per_day(con) -> int:
    row = con.execute("SELECT v FROM kv WHERE k='new_per_day'").fetchone()
    return int(row[0]) if row else 15


def queue(con: sqlite3.Connection, deck: str | None = None, limit: int = 200) -> dict:
    """Cards to study now: everything due, plus today's allowance of new cards."""
    t = today().isoformat()
    dq, args = "", []
    if deck:
        dq, args = " AND deck=?", [deck]
    due = _rows(con, f"SELECT * FROM cards WHERE suspended=0 AND due IS NOT NULL AND due<=?{dq}"
                     " ORDER BY due, RANDOM() LIMIT ?", (t, *args, limit))
    introduced = con.execute(
        "SELECT COUNT(DISTINCT card_id) FROM reviews r WHERE day=? AND NOT EXISTS"
        " (SELECT 1 FROM reviews r2 WHERE r2.card_id=r.card_id AND r2.day<?)", (t, t)).fetchone()[0]
    allowance = max(0, new_per_day(con) - introduced)
    # New cards: papers' quiz first, then glossary, then the "why" cards.
    new = _rows(con, f"SELECT * FROM cards WHERE suspended=0 AND due IS NULL{dq}"
                     " ORDER BY CASE WHEN kind='mcq' THEN 0 WHEN deck='Glossary' THEN 1 ELSE 2 END, id"
                     " LIMIT ?", (*args, allowance))
    return {"due": [_card(c) for c in due], "new": [_card(c) for c in new],
            "new_left_today": allowance}


def quiz(con: sqlite3.Connection, n: int = 10, deck: str | None = None) -> list:
    if deck:
        rows = _rows(con, "SELECT * FROM cards WHERE kind='mcq' AND suspended=0 AND deck=?"
                          " ORDER BY RANDOM() LIMIT ?", (deck, n))
    else:
        rows = _rows(con, "SELECT * FROM cards WHERE kind='mcq' AND suspended=0"
                          " ORDER BY RANDOM() LIMIT ?", (n,))
    return [_card(c) for c in rows]


def decks(con: sqlite3.Connection) -> list:
    t = today().isoformat()
    since = (today() - dt.timedelta(days=30)).isoformat()
    return _rows(con, """
        SELECT c.deck,
               COUNT(*) AS cards,
               SUM(c.due IS NULL) AS unseen,
               SUM(c.due IS NOT NULL AND c.due<=?) AS due,
               SUM(c.lapses) AS lapses,
               (SELECT COUNT(*) FROM reviews r JOIN cards c2 ON c2.id=r.card_id
                 WHERE c2.deck=c.deck AND r.day>=?) AS recent,
               (SELECT AVG(r.grade>0) FROM reviews r JOIN cards c2 ON c2.id=r.card_id
                 WHERE c2.deck=c.deck AND r.day>=?) AS recall
        FROM cards c WHERE c.suspended=0 GROUP BY c.deck ORDER BY c.deck""", (t, since, since))


def gaps(con: sqlite3.Connection) -> dict:
    """What to work on: weakest decks, most-forgotten cards, papers read but never explained."""
    d = [x for x in decks(con) if x["recent"]]
    weak = sorted(d, key=lambda x: (x["recall"] if x["recall"] is not None else 1))[:6]
    leeches = [_card(c) for c in _rows(
        con, "SELECT * FROM cards WHERE lapses>=2 AND suspended=0 ORDER BY lapses DESC LIMIT 10")]
    unexplained = _rows(con, """
        SELECT p.id, p.title, p.status FROM papers p
        WHERE p.status IN ('done','reading')
          AND NOT EXISTS (SELECT 1 FROM explanations e WHERE e.paper_id=p.id)
        ORDER BY p.status='done' DESC, p.updated DESC LIMIT 10""")
    missed = _rows(con, "SELECT topic, created FROM explanations WHERE rating IN ('partly','missed')"
                        " ORDER BY created DESC LIMIT 10")
    return {"weak_decks": weak, "leeches": leeches, "unexplained": unexplained, "missed": missed}


def stats(con: sqlite3.Connection) -> dict:
    t = today().isoformat()
    q = queue(con)
    week = (today() - dt.timedelta(days=6)).isoformat()
    return {
        "due": len(q["due"]),
        "new": len(q["new"]),
        "reviewed_today": con.execute("SELECT COUNT(*) FROM reviews WHERE day=?", (t,)).fetchone()[0],
        "reviewed_week": con.execute("SELECT COUNT(*) FROM reviews WHERE day>=?", (week,)).fetchone()[0],
        "total": con.execute("SELECT COUNT(*) FROM cards WHERE suspended=0").fetchone()[0],
        "learned": con.execute("SELECT COUNT(*) FROM cards WHERE reps>=1").fetchone()[0],
        "new_per_day": new_per_day(con),
    }
