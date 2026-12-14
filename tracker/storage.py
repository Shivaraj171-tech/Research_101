"""Storage: the tablet's own memory and the SD card.

The SD card is reached through Termux's own folder on it (~/storage/external-1 →
/storage/<card>/Android/data/com.termux/files). Android lets Termux write only there.
That folder is removed if Termux is ever uninstalled, so Lumen uses the card for things that
also exist elsewhere (a second copy of each backup) or that can be downloaded again (reference books),
plus whatever you choose to keep there.
"""
from __future__ import annotations

import os
import shutil
import threading
import time
from pathlib import Path

HOME = Path.home()
SHARED = HOME / "storage" / "shared"
SD_LINK = HOME / "storage" / "external-1"
SD_LUMEN = "Lumen"                         # our folder on the card
_job = {"running": False, "msg": "", "error": ""}


def sd_root() -> Path | None:
    try:
        p = SD_LINK.resolve(strict=True)
    except OSError:
        return None
    return p if p.is_dir() and os.access(p, os.W_OK) else None


def sd_dir(sub: str = "") -> Path | None:
    r = sd_root()
    if not r:
        return None
    d = r / SD_LUMEN / sub if sub else r / SD_LUMEN
    d.mkdir(parents=True, exist_ok=True)
    return d


def _space(p: Path) -> dict:
    u = shutil.disk_usage(p)
    return {"total_gb": round(u.total / 1e9, 1), "free_gb": round(u.free / 1e9, 1), "used_gb": round((u.total - u.free) / 1e9, 1)}


def _size(p: Path) -> float:
    if not p.exists():
        return 0.0
    if p.is_file():
        return p.stat().st_size / 1e9
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file()) / 1e9


def status() -> dict:
    out = {"internal": _space(SHARED) if SHARED.exists() else None, "sd": None, "job": dict(_job)}
    out["internal_folders"] = [{"name": n, "gb": round(_size(SHARED / n), 2)}
                               for n in ("PhD-papers", "Lumen-medicine", "Lumen-backups", "Lumen-transfer") if (SHARED / n).exists()]
    sd = sd_dir()
    if sd:
        out["sd"] = _space(sd) | {"path": str(sd)}
        out["sd_folders"] = [{"name": p.name, "gb": round(_size(p), 2)} for p in sorted(sd.iterdir()) if p.is_dir()]
        out["books_on_sd"] = bool(list((sd / "Lumen-medicine").glob("*.zim"))) if (sd / "Lumen-medicine").is_dir() else False
    out["books_internal_gb"] = round(sum(f.stat().st_size for f in (SHARED / "Lumen-medicine").glob("*.zim")) / 1e9, 2) \
        if (SHARED / "Lumen-medicine").is_dir() else 0
    return out


# ---------- browsing the card
def _safe(rel: str) -> Path:
    sd = sd_dir()
    if not sd:
        raise ValueError("No SD card")
    p = (sd / rel.lstrip("/")).resolve()
    if p != sd.resolve() and sd.resolve() not in p.parents:
        raise ValueError("Outside the SD card folder")
    return p


def listing(rel: str = "") -> dict:
    p = _safe(rel)
    if not p.is_dir():
        raise ValueError("Not a folder")
    items = []
    for f in sorted(p.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower())):
        if f.name.startswith(".") or f.name.endswith(".part"):
            continue
        st = f.stat()
        items.append({"name": f.name, "dir": f.is_dir(), "mb": round(st.st_size / 1e6, 1) if f.is_file() else None,
                      "when": time.strftime("%Y-%m-%d %H:%M", time.localtime(st.st_mtime))})
    base = sd_dir().resolve()
    return {"path": "" if p == base else str(p.relative_to(base)).replace(os.sep, "/"), "items": items}


def file_path(rel: str) -> Path:
    p = _safe(rel)
    if not p.is_file():
        raise ValueError("Not a file")
    return p


def mkdir(rel: str) -> None:
    _safe(rel).mkdir(parents=True, exist_ok=True)


# ---------- moving the reference books
def _copy_verified(src: Path, dst: Path) -> None:
    tmp = dst.with_name(dst.name + ".part")
    shutil.copyfile(src, tmp)
    if tmp.stat().st_size != src.stat().st_size:
        tmp.unlink()
        raise OSError(f"{src.name}: copy size mismatch")
    os.replace(tmp, dst)


def move_books(to_sd: bool, after=None) -> None:
    """Move the offline reference books (.zim) between internal storage and the card, in the background.
    Each file is copied and size-checked before the original is removed."""
    if _job["running"]:
        raise ValueError("Already moving files")
    sd = sd_dir("Lumen-medicine")
    if not sd:
        raise ValueError("No SD card")
    src, dst = (SHARED / "Lumen-medicine", sd) if to_sd else (sd, SHARED / "Lumen-medicine")
    files = sorted(src.glob("*.zim")) if src.is_dir() else []
    need = sum(f.stat().st_size for f in files)
    dst.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(dst).free < need + 200e6:
        raise ValueError(f"Not enough space: {need / 1e9:.1f} GB needed")

    def work():
        _job.update(running=True, error="", msg="")
        try:
            for i, f in enumerate(files, 1):
                _job["msg"] = f"Moving {i} of {len(files)}: {f.name} ({f.stat().st_size / 1e9:.1f} GB)"
                _copy_verified(f, dst / f.name)
                f.unlink()
            _job["msg"] = f"Moved {len(files)} books to the {'SD card' if to_sd else 'tablet'}"
            if after:
                after()
        except Exception as e:                      # keep what was copied; the rest stays where it was
            _job["error"] = str(e)
        finally:
            _job["running"] = False

    threading.Thread(target=work, daemon=True).start()
