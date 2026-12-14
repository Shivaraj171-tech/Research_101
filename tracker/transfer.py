"""Transfer: move files and text between the tablet and your laptop or PC through Lumen.

Files land in shared storage (Lumen-transfer) so Android apps can open them too. Text clips are a
shared clipboard. Nothing leaves your devices.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
from pathlib import Path

DIR = Path(os.environ.get("PHD_TRANSFER_DIR", str(Path.home() / "storage" / "shared" / "Lumen-transfer")))
MAX_BYTES = 4 * 1024 ** 3     # 4 GB per file
CLIPS_KEY = "transfer:clips"


def safe(name: str) -> str:
    name = Path(str(name).replace("\\", "/")).name
    name = re.sub(r"[^\w.\- ()]+", "_", name).strip(" .")[:150]
    return name or "file"


def unique(name: str) -> Path:
    DIR.mkdir(parents=True, exist_ok=True)
    p = DIR / safe(name)
    stem, suf, i = p.stem, p.suffix, 1
    while p.exists():
        p = DIR / f"{stem}-{i}{suf}"
        i += 1
    return p


def receive(rfile, length: int, name: str) -> dict:
    """Stream an upload to disk in chunks (big files never sit in memory)."""
    if not 0 < length <= MAX_BYTES:
        raise ValueError("file missing or over 4 GB")
    dest = unique(name)
    part = dest.with_name(dest.name + ".part")
    left = length
    with part.open("wb") as f:
        while left:
            chunk = rfile.read(min(1 << 20, left))
            if not chunk:
                break
            f.write(chunk)
            left -= len(chunk)
    if left:
        part.unlink(missing_ok=True)
        raise ValueError("upload was cut off")
    part.replace(dest)
    return {"name": dest.name, "mb": round(length / 1e6, 1)}


def files() -> list[dict]:
    if not DIR.is_dir():
        return []
    out = []
    for p in sorted(DIR.iterdir(), key=lambda x: x.stat().st_mtime, reverse=True):
        if p.is_file() and not p.name.endswith(".part") and not p.name.startswith("lumen-laptop-"):   # laptop keys: System → Laptop copy
            st = p.stat()
            out.append({"name": p.name, "mb": round(st.st_size / 1e6, 2),
                        "when": dt.datetime.fromtimestamp(st.st_mtime).isoformat(timespec="minutes"),
                        "pdf": p.suffix.lower() == ".pdf"})
    return out


def path_of(name: str) -> Path:
    p = (DIR / safe(name)).resolve()
    if DIR.resolve() not in p.parents or not p.is_file():
        raise ValueError("no such file")
    return p


def clips(con) -> list[dict]:
    row = con.execute("SELECT v FROM kv WHERE k=?", (CLIPS_KEY,)).fetchone()
    return json.loads(row["v"]) if row else []


def add_clip(con, text: str, src: str) -> None:
    text = str(text).strip()[:20000]
    if not text:
        raise ValueError("nothing to send")
    c = [{"text": text, "from": src[:40], "when": dt.datetime.now().isoformat(timespec="minutes")}] + clips(con)
    con.execute("INSERT OR REPLACE INTO kv(k, v) VALUES (?,?)", (CLIPS_KEY, json.dumps(c[:30])))
    con.commit()


def del_clip(con, i: int) -> None:
    c = clips(con)
    if 0 <= i < len(c):
        c.pop(i)
    con.execute("INSERT OR REPLACE INTO kv(k, v) VALUES (?,?)", (CLIPS_KEY, json.dumps(c)))
    con.commit()
