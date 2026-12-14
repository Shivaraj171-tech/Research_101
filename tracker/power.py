"""Battery saver and notifications for Lumen OS.

The Android app reports screen on/off and battery state (POST /api/power/state); Termux itself
can't read the battery. A loop here applies the saver settings once a minute:
- drop Termux's wake lock after the screen has been off a while on battery (take it back on wake)
- stop the AI model when the screen turns off
- hourly GitHub sync on battery, none at night (flag files read by phd-sync)
- SSH server on/off
and logs the battery so the System page can show real drain and standby numbers.
"""
from __future__ import annotations

import datetime as dt
import json
import shutil
import subprocess
import threading
import time
from pathlib import Path

FLAGS = Path.home() / ".lumen"
DEFAULTS = {"saver": True, "idle_sleep": True, "idle_minutes": 30, "ai_screen_off": True, "sync_hourly": True,
            "ssh": True, "night": True, "night_start": "23:00", "night_end": "07:00", "unplug_reminder": True}

SCHEMA = """
CREATE TABLE IF NOT EXISTS power_log (ts INTEGER PRIMARY KEY, pct INTEGER, charging INTEGER, screen INTEGER, temp REAL);
"""

state = {"screen": True, "screen_since": time.time(), "battery": None, "battery_at": 0, "wakelock": None,
         "last_log": 0}


def settings(con) -> dict:
    row = con.execute("SELECT v FROM kv WHERE k='power'").fetchone()
    s = dict(DEFAULTS)
    if row:
        try:
            s.update({k: v for k, v in json.loads(row[0]).items() if k in DEFAULTS})
        except ValueError:
            pass
    return s


def save_settings(con, new: dict) -> dict:
    s = settings(con)
    for k, v in new.items():
        if k in DEFAULTS and type(v) is type(DEFAULTS[k]):
            s[k] = v
    con.execute("INSERT OR REPLACE INTO kv(k, v) VALUES ('power', ?)", (json.dumps(s),))
    con.commit()
    return s


def in_night(s: dict, now: dt.datetime | None = None) -> bool:
    if not s["night"]:
        return False
    now = now or dt.datetime.now()
    t = now.strftime("%H:%M")
    a, b = s["night_start"], s["night_end"]
    return (a <= t or t < b) if a > b else (a <= t < b)


def charging() -> bool:
    b = state["battery"]
    return bool(b and b.get("charging"))


def report(con, body: dict) -> None:
    """From the app: {"screen": bool, "battery": {...}}."""
    if "screen" in body:
        on = bool(body["screen"])
        if on != state["screen"]:
            state["screen"], state["screen_since"] = on, time.time()
    if isinstance(body.get("battery"), dict):
        state["battery"], state["battery_at"] = body["battery"], time.time()
        b = body["battery"]
        if time.time() - state["last_log"] > 540:   # at most every ~10 min
            state["last_log"] = time.time()
            con.execute("INSERT OR REPLACE INTO power_log VALUES (?,?,?,?,?)",
                        (int(time.time()), int(b.get("pct", -1)), int(bool(b.get("charging"))),
                         int(state["screen"]), float(b.get("tempC") or 0)))
            con.execute("DELETE FROM power_log WHERE ts < ?", (int(time.time()) - 30 * 86400,))
            con.commit()


def _run(*cmd) -> None:
    if shutil.which(cmd[0]):
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20)


def _wakelock(want: bool) -> None:
    if state["wakelock"] is want:
        return
    _run("termux-wake-lock" if want else "termux-wake-unlock")
    state["wakelock"] = want


def _flag(name: str, on: bool) -> None:
    FLAGS.mkdir(exist_ok=True)
    p = FLAGS / name
    if on:
        p.touch()
    elif p.exists():
        p.unlink()


def _sshd_running() -> bool:
    r = subprocess.run(["pgrep", "-x", "sshd"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return r.returncode == 0


ON_TABLET = "com.termux" in __import__("os").environ.get("PREFIX", "")


REST = FLAGS / "rest"


def resting() -> bool:
    return REST.exists()


def set_rest(on: bool, stop_model) -> dict:
    """Rest mode: stop every background job until you wake Lumen again. The app and your data keep working."""
    _flag("rest", on)
    if on and ON_TABLET:
        stop_model()
        _run("pkill", "-f", "kiwix-serve .*--port=8767")   # the reference books restart on first use
        _wakelock(False)
    elif ON_TABLET:
        _wakelock(True)
    return {"rest": on}


def apply(con, stop_model) -> None:
    if not ON_TABLET:   # only manage wake locks and sshd on the tablet, never on a PC
        return
    if resting():       # nothing runs in the background; let Android put the CPU to sleep
        _wakelock(False)
        if not state["screen"]:
            stop_model()
        return
    s = settings(con)
    night = in_night(s)
    off_for = 0 if state["screen"] else time.time() - state["screen_since"]
    if not s["saver"]:
        _wakelock(True)
        _flag("night", False)
        _flag("sync-hourly", False)
    else:
        sleepy = (s["idle_sleep"] and off_for > s["idle_minutes"] * 60 and not charging()) or (night and not state["screen"])
        _wakelock(not sleepy)
        if s["ai_screen_off"] and not state["screen"]:
            stop_model()
        _flag("night", night)
        _flag("sync-hourly", s["sync_hourly"] and not charging())
    if shutil.which("sshd"):
        running = _sshd_running()
        if s["ssh"] and not running:
            _run("sshd")
        elif not s["ssh"] and running:
            _run("pkill", "-x", "sshd")


def loop(get_con, stop_model) -> None:
    while True:
        try:
            apply(get_con(), stop_model)
        except Exception as e:  # noqa: BLE001
            print("power loop:", e, flush=True)
        time.sleep(60)


def summary(con) -> dict:
    s = settings(con)
    rows = con.execute("SELECT ts, pct, charging, screen FROM power_log WHERE ts > ? ORDER BY ts",
                       (int(time.time()) - 7 * 86400,)).fetchall()
    drain = {"off": [], "on": []}   # %/h between consecutive samples on battery
    for (t0, p0, c0, s0), (t1, p1, c1, s1) in zip(rows, rows[1:]):
        if c0 or c1 or p0 < 0 or p1 < 0 or not 300 < t1 - t0 < 4 * 3600 or s0 != s1:
            continue
        drain["on" if s0 else "off"].append(((p0 - p1) / ((t1 - t0) / 3600), t1 - t0))

    def rate(xs):
        tot = sum(w for _, w in xs)
        return round(sum(r * w for r, w in xs) / tot, 2) if tot >= 2 * 3600 else None   # need 2 h of data
    off, on = rate(drain["off"]), rate(drain["on"])
    b = state["battery"] if time.time() - state["battery_at"] < 3600 else None
    return {"settings": s, "battery": b, "screen": state["screen"], "wakelock": state["wakelock"], "rest": resting(),
            "night_now": in_night(s), "drain_off": off, "drain_on": on,
            "standby_hours": round(100 / off) if off and off > 0 else None, "samples": len(rows)}


def notify_items(con, learn_due: int) -> dict:
    """What the app should show as notifications now. Ids make each one appear once."""
    s = settings(con)
    now = dt.datetime.now()
    today = now.date().isoformat()
    items = []
    if learn_due and now.hour >= 9:
        items.append({"id": f"cards-{today}", "title": f"{learn_due} cards to review",
                      "text": "About %d min. Keep the streak going." % max(1, learn_due // 3), "url": "/#learn"})
    for did, title, day in con.execute("SELECT id, title, due FROM deadlines WHERE done=0 AND due >= ?", (today,)):
        try:
            left = (dt.date.fromisoformat(day) - now.date()).days
        except ValueError:
            continue
        for mark in (7, 1):
            if left == mark:
                items.append({"id": f"dl-{did}-{mark}", "title": f"{title}: {'tomorrow' if mark == 1 else 'in a week'}",
                              "text": f"Due {day}.", "url": "/#research"})
    last = FLAGS / "last-backup"
    try:
        age = (time.time() - int(last.read_text().strip())) / 86400 if last.exists() else 99
    except ValueError:
        age = 99
    if age > 8 and now.hour >= 10:
        items.append({"id": f"backup-{now.isocalendar()[1]}", "title": "No backup this week",
                      "text": "Open System and tap Back up now.", "url": "/#system"})
    b = state["battery"]
    if s["unplug_reminder"] and b and b.get("charging") and int(b.get("pct", 0)) >= 85:
        items.append({"id": f"unplug-{today}", "title": "Battery at %d%%" % b["pct"],
                      "text": "Unplug now to keep the battery healthy for longer.", "url": "/#system"})
    return {"items": items, "quiet": in_night(s)}
