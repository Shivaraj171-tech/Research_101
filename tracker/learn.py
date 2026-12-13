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

def schedule(card: sqlite3.Row, grade: int) -> dict:
    """SM-2 style update (close to Anki's defaults). Returns the new fields."""
    ease, interval, reps, lapses = card["ease"], card["interval"], card["reps"], card["lapses"]
    if grade == 0:
        return {"ease": max(1.3, ease - 0.2), "interval": 0, "reps": 0,
                "lapses": lapses + 1, "due": today().isoformat()}
    if reps == 0:
        interval = {1: 1, 2: 1, 3: 4}[grade]
    elif reps == 1:
        interval = {1: 2, 2: 4, 3: 7}[grade]
    else:
        factor = {1: 1.2, 2: ease, 3: ease * 1.3}[grade]
        interval = max(interval + 1, round(interval * factor))
    ease = max(1.3, ease + {1: -0.15, 2: 0.0, 3: 0.15}[grade])
    return {"ease": ease, "interval": interval, "reps": reps + 1, "lapses": lapses,
            "due": (today() + dt.timedelta(days=interval)).isoformat()}


def review(con: sqlite3.Connection, card_id: int, grade: int) -> dict:
    if grade not in GRADES:
        raise ValueError("grade must be 0-3")
    card = con.execute("SELECT * FROM cards WHERE id=?", (card_id,)).fetchone()
    if not card:
        raise ValueError("no such card")
    new = schedule(card, grade)
    con.execute("UPDATE cards SET ease=?, interval=?, reps=?, lapses=?, due=? WHERE id=?",
                (new["ease"], new["interval"], new["reps"], new["lapses"], new["due"], card_id))
    con.execute("INSERT INTO reviews(card_id, day, grade, at) VALUES (?,?,?,?)",
                (card_id, today().isoformat(), grade, now()))
    con.commit()
    return new


def _rows(con, sql, args=()):
    return [dict(r) for r in con.execute(sql, args).fetchall()]


def _card(d: dict) -> dict:
    d["options"] = json.loads(d.get("options") or "[]")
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
