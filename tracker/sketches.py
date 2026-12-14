"""Handwritten sketches (derivations, diagrams): strokes as JSON plus a PNG for viewing and notebook links."""
from __future__ import annotations

import base64
import datetime as dt
import json
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS sketches (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL DEFAULT 'Untitled',
    project TEXT NOT NULL DEFAULT '',
    created TEXT NOT NULL,
    updated TEXT NOT NULL
);
"""


def _now() -> str:
    return dt.datetime.now().isoformat(timespec="seconds")


def listing(con) -> list[dict]:
    return [dict(r) for r in con.execute("SELECT * FROM sketches ORDER BY updated DESC LIMIT 200")]


def load(folder: Path, sid: int) -> dict:
    p = folder / f"{sid}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"strokes": []}


def save(con, folder: Path, b: dict) -> int:
    png = str(b.get("png", ""))
    if not png.startswith("data:image/png;base64,"):
        raise ValueError("missing drawing")
    data = base64.b64decode(png.split(",", 1)[1])
    if not data.startswith(b"\x89PNG"):
        raise ValueError("bad image")
    title = str(b.get("title") or "Untitled").strip()[:120]
    project = str(b.get("project") or "").strip()[:60]
    if b.get("id"):
        sid = int(b["id"])
        con.execute("UPDATE sketches SET title=?, project=?, updated=? WHERE id=?", (title, project, _now(), sid))
    else:
        sid = con.execute("INSERT INTO sketches(title, project, created, updated) VALUES (?,?,?,?)",
                          (title, project, _now(), _now())).lastrowid
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{sid}.png").write_bytes(data)
    (folder / f"{sid}.json").write_text(json.dumps({"strokes": b.get("strokes", []), "bg": b.get("bg", "lines"),
                                                    "h": b.get("h", 2200)}), encoding="utf-8")
    con.commit()
    return sid


def delete(con, folder: Path, sid: int) -> None:
    con.execute("DELETE FROM sketches WHERE id=?", (sid,))
    con.commit()
    for ext in ("png", "json"):
        (folder / f"{sid}.{ext}").unlink(missing_ok=True)
