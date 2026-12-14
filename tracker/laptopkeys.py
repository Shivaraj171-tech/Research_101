"""Let a laptop copy the tablet over SSH, approved with one tap on the tablet.

The laptop's setup (tracker/laptop/lumen_laptop.py setup) puts its public key in
Lumen-transfer/lumen-laptop-*.pub over the USB cable. Lumen → System lists it; Allow appends it to
~/.ssh/authorized_keys. Only well-formed single-line ed25519 public keys are accepted.
"""
from __future__ import annotations

import os
import re
from pathlib import Path

import transfer

AUTH = Path.home() / ".ssh" / "authorized_keys"
KEY_RE = re.compile(r"^ssh-ed25519 [A-Za-z0-9+/]{68}(?:==|=)? ?[\w@.\- ]{0,60}$")


def _pending() -> list[Path]:
    d = transfer.DIR
    return sorted(d.glob("lumen-laptop-*.pub")) if d.is_dir() else []


def _read(p: Path) -> str:
    try:
        t = p.read_text(encoding="utf-8").strip()
    except (OSError, UnicodeDecodeError):
        return ""
    return t if "\n" not in t and KEY_RE.match(t) else ""


def _installed() -> list[str]:
    try:
        return [l.strip() for l in AUTH.read_text(encoding="utf-8").splitlines() if l.strip()]
    except OSError:
        return []


def listing() -> dict:
    have = {" ".join(l.split()[:2]) for l in _installed()}
    out = []
    for p in _pending():
        k = _read(p)
        out.append({"name": p.name, "valid": bool(k), "label": (k.split(" ", 2)[2] if k.count(" ") >= 2 else p.stem),
                    "already": bool(k) and " ".join(k.split()[:2]) in have})
    laptops = [l.split(" ", 2)[2] for l in _installed() if l.count(" ") >= 2 and "lumen-laptop" in l]
    return {"pending": out, "laptops": laptops}


def _path(name: str) -> Path:
    p = (transfer.DIR / name).resolve()
    if p.parent != transfer.DIR.resolve() or not p.name.startswith("lumen-laptop-") or p.suffix != ".pub":
        raise ValueError("unknown key file")
    return p


def approve(name: str) -> str:
    p = _path(name)
    k = _read(p)
    if not k:
        raise ValueError("That file isn't a laptop key Lumen understands")
    if " ".join(k.split()[:2]) not in {" ".join(l.split()[:2]) for l in _installed()}:
        AUTH.parent.mkdir(mode=0o700, exist_ok=True)
        with open(AUTH, "a", encoding="utf-8") as fh:
            fh.write(k + "\n")
        os.chmod(AUTH, 0o600)
    p.unlink()
    return k.split(" ", 2)[2] if k.count(" ") >= 2 else "laptop"


def reject(name: str) -> None:
    _path(name).unlink(missing_ok=True)


def revoke(label: str) -> None:
    """Take a laptop's access away again."""
    keep = [l for l in _installed() if not (l.count(" ") >= 2 and l.split(" ", 2)[2] == label and "lumen-laptop" in l)]
    AUTH.write_text("".join(l + "\n" for l in keep), encoding="utf-8")
