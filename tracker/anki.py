"""Import Anki decks (.apkg / .colpkg) into Lumen flashcards. Standard library only.

Handles the old format (collection.anki2 / .anki21, media as JSON) and the new one (collection.anki21b,
zstd-compressed, media list as protobuf). Images are kept: they are copied to data/anki-media and shown
on the card as [img:/anki/<file>]. Cloze notes become "front with [...]" / "full sentence" cards.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import html
import json
import re
import sqlite3
import tempfile
import zipfile
from pathlib import Path

MAX_NOTES = 40000


def _zstd(data: bytes) -> bytes:
    from compression import zstd  # Python 3.14+
    return zstd.decompress(data)


def _varint(b: bytes, i: int) -> tuple[int, int]:
    n = shift = 0
    while True:
        c = b[i]
        i += 1
        n |= (c & 0x7F) << shift
        if c < 0x80:
            return n, i
        shift += 7


def _media_names_pb(b: bytes) -> list[str]:
    """MediaEntries{repeated MediaEntry entries=1}; MediaEntry{string name=1; ...}."""
    names, i = [], 0
    while i < len(b):
        key, i = _varint(b, i)
        if key & 7 != 2:
            raise ValueError("unexpected media list")
        ln, i = _varint(b, i)
        entry, i = b[i:i + ln], i + ln
        j, name = 0, ""
        while j < len(entry):
            k, j = _varint(entry, j)
            wt = k & 7
            if wt == 0:
                _, j = _varint(entry, j)
            elif wt == 2:
                ln2, j = _varint(entry, j)
                if k >> 3 == 1:
                    name = entry[j:j + ln2].decode("utf-8", "replace")
                j += ln2
            else:
                break
        names.append(name)
    return names


def _clean(field: str, media: dict[str, str]) -> str:
    s = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", "", field)
    s = re.sub(r"\[sound:[^\]]+\]", "", s)

    def img(m):
        src = html.unescape(m.group(1))
        return f"\n[img:/anki/{media[src]}]\n" if src in media else ""
    s = re.sub(r"""(?is)<img[^>]*src=["']?([^"' >]+)["']?[^>]*>""", img, s)
    s = re.sub(r"(?i)<br\s*/?>|</(div|p|li|tr|h\d)>", "\n", s)
    s = re.sub(r"<[^>]+>", "", s)
    s = html.unescape(s).replace("\xa0", " ")
    s = re.sub(r"[ \t]+", " ", s)
    return re.sub(r"\n\s*\n+", "\n", s).strip()


def _cloze(text: str) -> tuple[str, str]:
    front = re.sub(r"\{\{c\d+::(.*?)(?:::(.*?))?\}\}", lambda m: f"[{m.group(2) or '...'}]", text, flags=re.S)
    back = re.sub(r"\{\{c\d+::(.*?)(?:::.*?)?\}\}", r"\1", text, flags=re.S)
    return front, back


def import_apkg(con, apkg: Path, media_dir: Path, deck: str | None = None) -> dict:
    deck = (deck or f"Anki: {apkg.stem}")[:80]
    media_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(apkg) as z, tempfile.TemporaryDirectory() as td:
        names = set(z.namelist())
        if "collection.anki21b" in names:
            db = _zstd(z.read("collection.anki21b"))
        elif "collection.anki21" in names:
            db = z.read("collection.anki21")
        elif "collection.anki2" in names:
            db = z.read("collection.anki2")
        else:
            raise ValueError("not an Anki deck (.apkg)")
        dbp = Path(td) / "c.db"
        dbp.write_bytes(db)
        # media: number in the zip -> original file name
        mapping: dict[str, str] = {}
        if "media" in names:
            raw = z.read("media")
            try:
                mapping = {k: v for k, v in json.loads(raw.decode("utf-8")).items()}
            except (UnicodeDecodeError, ValueError):
                try:
                    mapping = {str(i): n for i, n in enumerate(_media_names_pb(_zstd(raw))) if n}
                except Exception:  # noqa: BLE001
                    mapping = {}
        src = sqlite3.connect(dbp)
        notes = src.execute("SELECT id, flds FROM notes LIMIT ?", (MAX_NOTES,)).fetchall()
        src.close()
        text = "\n".join(f for _, f in notes)
        media: dict[str, str] = {}
        for num, name in mapping.items():          # copy only images the cards use
            if num in names and name in text and re.search(r"\.(png|jpe?g|gif|webp|svg)$", name, re.I):
                data = z.read(num)
                if data[:4] == b"\x28\xb5\x2f\xfd":    # zstd frame (new format)
                    data = _zstd(data)
                fn = hashlib.sha1(data).hexdigest()[:16] + Path(name).suffix.lower()
                (media_dir / fn).write_bytes(data)
                media[name] = fn
    have = {r[0] for r in con.execute("SELECT front FROM cards WHERE deck=?", (deck,))}
    now = dt.datetime.now().isoformat(timespec="seconds")
    added = skipped = 0
    for _, flds in notes:
        f = flds.split("\x1f")
        if re.search(r"\{\{c\d+::", f[0]):
            front, back = _cloze(_clean(f[0], media))
            extra = _clean(f[1], media) if len(f) > 1 else ""
            back = back + (f"\n{extra}" if extra else "")
        else:
            front = _clean(f[0], media)
            back = "\n".join(x for x in (_clean(v, media) for v in f[1:3]) if x)
        if not front or not back or front in have:
            skipped += 1
            continue
        con.execute("INSERT INTO cards(deck, kind, front, back, created) VALUES (?,?,?,?,?)",
                    (deck, "basic", front[:4000], back[:6000], now))
        have.add(front)
        added += 1
    con.commit()
    return {"deck": deck, "added": added, "skipped": skipped, "images": len(media),
            "truncated": len(notes) >= MAX_NOTES}
