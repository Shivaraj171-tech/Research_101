#!/usr/bin/env python3
"""Lumen on your Linux laptop: keep a full copy of the tablet, and run Lumen from it.

    ./lumen_laptop.py setup             one time, tablet plugged in by USB (see README.md)
    ./lumen_laptop.py pull              copy everything new or changed from the tablet
    ./lumen_laptop.py pull --books      also copy the offline reference books (about 5 GB)
    ./lumen_laptop.py serve             open Lumen from the copy at http://127.0.0.1:8775
    ./lumen_laptop.py push              send PDFs you added to the copy's PhD-papers or Lumen-transfer to the tablet
    ./lumen_laptop.py restore-db [file] put a database copy back on the tablet (asks first; keeps the tablet's current one)
    ./lumen_laptop.py status            what is in the copy and when it was last updated
    ./lumen_laptop.py auto on|off       copy every 30 minutes in the background (systemd user timer)

Connection: Wi-Fi first (the tablet's SSH), then the USB cable (adb forwards the SSH port).
Nothing is ever deleted on the tablet; files deleted on the tablet stay in the copy.
Python 3.9+ standard library, plus ssh and (for USB and setup) adb.
"""
from __future__ import annotations

import datetime as dt
import getpass
import json
import os
import shutil
import socket
import sqlite3
import subprocess
import sys
import tarfile
import threading
import time
import webbrowser
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]                                   # Research_101
CONF_DIR = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "lumen"
CONF = CONF_DIR / "laptop.json"
KEY = Path.home() / ".ssh" / "lumen_tablet"
USB_PORT = 18022
PC_PORT = 8775
KEEP_DB = 60                                             # one database copy per day

T_HOME = "/data/data/com.termux/files/home"
SHARED = f"{T_HOME}/storage/shared"
FOLDERS = {                                              # copy folder -> tablet folder
    "data": f"{T_HOME}/Research_101/tracker/data",
    "PhD-papers": f"{SHARED}/PhD-papers",
    "Lumen-transfer": f"{SHARED}/Lumen-transfer",
    "PhD-backups": f"{SHARED}/PhD-backups",
}
BOOKS = {"Lumen-medicine": f"{SHARED}/Lumen-medicine"}
SKIP = {"phd.sqlite3", "phd.sqlite3-wal", "phd.sqlite3-shm", "search.sqlite3-wal", "search.sqlite3-shm"}


def conf() -> dict:
    c = {"ip": "192.168.0.103", "copy": str(Path.home() / "Lumen-copy")}
    if CONF.exists():
        c.update(json.loads(CONF.read_text()))
    return c


COPY = Path(os.environ.get("LUMEN_COPY", conf()["copy"])).expanduser()
_ssh: list[str] | None = None


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def adb() -> str | None:
    return shutil.which("adb")


def adb_ready() -> bool:
    a = adb()
    if not a:
        return False
    try:
        out = subprocess.run([a, "devices"], capture_output=True, text=True, timeout=15).stdout
    except (OSError, subprocess.SubprocessError):
        return False
    return any(l.endswith("\tdevice") for l in out.splitlines())


def ssh_cmd(quiet=False) -> list[str]:
    """A working way to reach the tablet: Wi-Fi, then USB."""
    global _ssh
    if _ssh:
        return _ssh
    base = ["ssh", "-i", str(KEY), "-o", "IdentitiesOnly=yes", "-o", "BatchMode=yes", "-o", "ConnectTimeout=6",
            "-o", "ServerAliveInterval=15", "-o", f"UserKnownHostsFile={CONF_DIR / 'known_hosts'}",
            "-o", "StrictHostKeyChecking=accept-new"]
    tries = [("Wi-Fi", base + ["-p", "8022", "-o", "HostKeyAlias=lumen-tablet", conf()["ip"]])]
    if adb_ready():
        subprocess.run([adb(), "forward", f"tcp:{USB_PORT}", "tcp:8022"], capture_output=True, timeout=15)
        tries.append(("USB cable", base + ["-p", str(USB_PORT), "-o", "HostKeyAlias=lumen-tablet", "127.0.0.1"]))
    for how, t in tries:
        try:
            if subprocess.run(t + ["true"], capture_output=True, timeout=20).returncode == 0:
                quiet or log("Connected over", how)
                _ssh = t
                return t
        except subprocess.SubprocessError:
            pass
    raise SystemExit("Can't reach the tablet: not on the same Wi-Fi and no USB cable (or setup not done). Nothing changed.")


def run(remote: str, **kw) -> subprocess.CompletedProcess:
    return subprocess.run(ssh_cmd() + [remote], capture_output=True, timeout=kw.pop("timeout", 600), **kw)


# ---------- setup
def setup():
    CONF_DIR.mkdir(parents=True, exist_ok=True)
    for tool in ("ssh", "ssh-keygen"):
        if not shutil.which(tool):
            raise SystemExit(f"{tool} is missing. Install it: sudo apt install openssh-client")
    if not adb():
        raise SystemExit("adb is missing. Install it: sudo apt install adb   (Fedora: sudo dnf install android-tools)")
    if not KEY.exists():
        KEY.parent.mkdir(mode=0o700, exist_ok=True)
        name = f"lumen-laptop-{getpass.getuser()}@{socket.gethostname()}".replace(" ", "-")[:60]
        subprocess.run(["ssh-keygen", "-t", "ed25519", "-N", "", "-C", name, "-f", str(KEY)], check=True)
    pub = KEY.with_suffix(".pub")
    if not adb_ready():
        raise SystemExit("Plug the tablet in by USB. If the tablet asks 'Allow USB debugging?', tap Allow, then run setup again.")
    try:
        ssh_cmd(quiet=True)
        log("This laptop can already reach the tablet.")
    except SystemExit:
        dest = f"/sdcard/Lumen-transfer/lumen-laptop-{socket.gethostname()}.pub"
        r = subprocess.run([adb(), "push", str(pub), dest], capture_output=True, text=True)
        if r.returncode:
            raise SystemExit("Couldn't send the key over USB: " + r.stderr.strip())
        print("\nOn the tablet: open Lumen → System → Laptop copy, and tap Allow.")
        for _ in range(60):                                # wait up to 3 minutes for the tap
            time.sleep(3)
            try:
                ssh_cmd(quiet=True)
                break
            except SystemExit:
                continue
        else:
            raise SystemExit("Still not allowed. Tap Allow on the tablet, then run setup again.")
        log("Allowed.")
    ip = run("ip -4 addr show wlan0 2>/dev/null | sed -n 's/.*inet \\([0-9.]*\\).*/\\1/p' | head -1").stdout.decode().strip()
    c = conf()
    if ip:
        c["ip"] = ip
    CONF.write_text(json.dumps(c, indent=1))
    log(f"Tablet's Wi-Fi address: {c['ip']}. Copy folder: {c['copy']}")
    print("\nNext: ./lumen_laptop.py pull     (first copy is about 1.3 GB)\n      ./lumen_laptop.py auto on  (keep it updated every 30 minutes)")


# ---------- copy
MANIFEST = r"""
import json, os, sys
root = sys.argv[1]; out = {}
for d, _, fs in os.walk(root):
    for f in fs:
        if f.endswith(('.part', '.tmp')): continue
        p = os.path.join(d, f)
        try: st = os.stat(p)
        except OSError: continue
        out[os.path.relpath(p, root)] = [st.st_size, int(st.st_mtime)]
print(json.dumps(out))
"""


def remote_manifest(root: str) -> dict:
    r = run(f"test -d '{root}' && python -c \"$(cat)\" '{root}'", input=MANIFEST.encode())
    return json.loads(r.stdout or b"{}") if r.returncode == 0 else {}


def fetch(root: str, names: list[str], dest: Path) -> int:
    total = 0
    for i in range(0, len(names), 400):
        p = subprocess.Popen(ssh_cmd() + [f"cd '{root}' && tar cf - -T -"], stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        p.stdin.write("\n".join(names[i:i + 400]).encode())
        p.stdin.close()
        with tarfile.open(fileobj=p.stdout, mode="r|") as tf:
            for m in tf:
                if not m.isfile():
                    continue
                target = (dest / m.name).resolve()
                if dest.resolve() not in target.parents:     # never write outside the copy
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                tmp = target.with_name(target.name + ".part")
                with open(tmp, "wb") as fh:
                    shutil.copyfileobj(tf.extractfile(m), fh, 1 << 20)
                os.replace(tmp, target)
                os.utime(target, (m.mtime, m.mtime))
                total += m.size
        p.wait()
    return total


def sync_folder(name: str, root: str) -> tuple[int, int]:
    dest = COPY / name
    dest.mkdir(parents=True, exist_ok=True)
    rem = remote_manifest(root)
    want = []
    for rel, (size, mtime) in rem.items():
        if name == "data" and os.path.basename(rel) in SKIP:
            continue
        f = dest / rel
        if not f.exists() or f.stat().st_size != size or abs(int(f.stat().st_mtime) - mtime) > 2:
            want.append(rel)
    if not want:
        log(f"{name}: up to date ({len(rem)} files)")
        return 0, 0
    n = fetch(root, want, dest)
    log(f"{name}: {len(want)} new or changed files, {n / 1e6:.1f} MB")
    return len(want), n


def _ok_db(p: Path) -> bool:
    try:
        con = sqlite3.connect(f"file:{p}?mode=ro", uri=True)
        ok = con.execute("pragma quick_check").fetchone()[0] == "ok"
        con.close()
        return ok
    except sqlite3.Error:
        return False


def snapshot_db():
    """A consistent copy of the live database (SQLite's own backup), plus one dated copy per day."""
    snap = f"{T_HOME}/.lumen-laptop-snap.sqlite3"
    py = "import sqlite3,sys;s=sqlite3.connect(sys.argv[1]);d=sqlite3.connect(sys.argv[2]);s.backup(d);d.close();s.close()"
    r = run(f"python -c '{py}' {T_HOME}/Research_101/tracker/data/phd.sqlite3 {snap}")
    if r.returncode:
        raise SystemExit("Couldn't snapshot the database: " + r.stderr.decode()[-300:])
    tmp = COPY / "data" / "phd.sqlite3.part"
    tmp.parent.mkdir(parents=True, exist_ok=True)
    with open(tmp, "wb") as fh:
        p = subprocess.run(ssh_cmd() + [f"cat {snap} && rm -f {snap}"], stdout=fh, timeout=600)
    if p.returncode or not _ok_db(tmp):
        tmp.unlink(missing_ok=True)
        raise SystemExit("The database copy didn't check out; the previous copy is kept.")
    live = COPY / "data" / "phd.sqlite3"
    os.replace(tmp, live)
    hist = COPY / "db-history"
    hist.mkdir(exist_ok=True)
    shutil.copy2(live, hist / f"phd-{dt.date.today()}.sqlite3")
    for f in sorted(hist.glob("phd-*.sqlite3"))[:-KEEP_DB]:
        f.unlink()
    log(f"database: copied ({live.stat().st_size / 1e6:.1f} MB)")


def pull(books: bool):
    t0 = time.time()
    snapshot_db()
    files = size = 0
    for name, root in {**FOLDERS, **(BOOKS if books else {})}.items():
        a, b = sync_folder(name, root)
        files, size = files + a, size + b
    st = {"last_pull": dt.datetime.now().isoformat(timespec="seconds"), "files": files,
          "mb": round(size / 1e6, 1), "seconds": round(time.time() - t0)}
    (COPY / "last-pull.json").write_text(json.dumps(st, indent=1))
    log(f"Done in {st['seconds']} s. Copy is in {COPY}")


def push():
    """Upload files in the copy's PhD-papers / Lumen-transfer that the tablet doesn't have. Never overwrites."""
    sent = 0
    for name in ("PhD-papers", "Lumen-transfer"):
        root, dest = FOLDERS[name], COPY / name
        if not dest.is_dir():
            continue
        have = set(remote_manifest(root))
        for f in sorted(dest.rglob("*")):
            if not f.is_file() or f.name.endswith(".part") or f.relative_to(dest).as_posix() in have:
                continue
            rel = f.relative_to(dest).as_posix().replace("'", "")
            with open(f, "rb") as fh:
                r = subprocess.run(ssh_cmd() + [f"mkdir -p \"$(dirname '{root}/{rel}')\" && test ! -e '{root}/{rel}' && cat > '{root}/{rel}'"],
                                   stdin=fh, capture_output=True, timeout=900)
            log(("sent " if r.returncode == 0 else "skipped ") + f"{name}/{rel}")
            sent += r.returncode == 0
    log(f"{sent} file(s) sent. On the tablet, Library → Scan picks up new PDFs.")


def restore_db(path: str | None):
    src = Path(path) if path else COPY / "data" / "phd.sqlite3"
    if not _ok_db(src):
        raise SystemExit(f"{src} isn't a healthy database.")
    if input(f"Replace the tablet's database with {src}?\nThe tablet's current one is kept as phd.sqlite3.before-restore. Type yes: ").strip() != "yes":
        raise SystemExit("Cancelled.")
    d = f"{T_HOME}/Research_101/tracker/data"
    stop = "kill $(ps -eo pid,args | awk '/[p]ython tracker\\/server.py/{print $1}') 2>/dev/null; sleep 2"
    keep = "python -c 'import sqlite3;s=sqlite3.connect(\"phd.sqlite3\");d=sqlite3.connect(\"phd.sqlite3.before-restore\");s.backup(d)'"
    with open(src, "rb") as fh:
        r = run(f"{stop}; cd {d} && {keep} && cat > phd.sqlite3.new && mv phd.sqlite3.new phd.sqlite3 && rm -f phd.sqlite3-wal phd.sqlite3-shm", stdin=fh)
    run("tmux kill-session -t tracker 2>/dev/null; phd-services")
    log("Restored and restarted Lumen on the tablet." if r.returncode == 0 else "Failed: " + r.stderr.decode()[-300:])


# ---------- run Lumen from the copy
def _last() -> str:
    f = COPY / "last-pull.json"
    return json.loads(f.read_text())["last_pull"].replace("T", " ") if f.exists() else "never"


def serve():
    if not (COPY / "data" / "phd.sqlite3").exists():
        raise SystemExit("No copy yet. Run: ./lumen_laptop.py pull")
    work = COPY / "laptop-session"        # the laptop works on its own copy, so the tablet copy stays exact
    work.mkdir(exist_ok=True)
    shutil.copy2(COPY / "data" / "phd.sqlite3", work / "phd.sqlite3")
    for sub in ("anki-media", "sketches", "voice"):
        if (COPY / "data" / sub).is_dir():
            shutil.copytree(COPY / "data" / sub, work / sub, dirs_exist_ok=True)
    env = {**os.environ, "PHD_DB": str(work / "phd.sqlite3"), "PHD_PDF_DIR": str(COPY / "PhD-papers"),
           "PHD_MED_DIR": str(COPY / "Lumen-medicine"), "PHD_TRANSFER_DIR": str(COPY / "Lumen-transfer"),
           "PHD_BACKUP_DIR": str(work / "backups"), "PHD_HOST": "127.0.0.1", "PHD_PORT": str(PC_PORT),
           "PHD_PC_COPY": _last()}
    url = f"http://127.0.0.1:{PC_PORT}/"
    log(f"Lumen (laptop copy from {_last()}) at {url}. Changes made here are not sent to the tablet. Ctrl+C to stop.")
    threading.Timer(2.5, lambda: webbrowser.open(url)).start()
    subprocess.run([sys.executable, str(REPO / "tracker" / "server.py")], cwd=REPO, env=env)


# ---------- background copy
UNIT = Path.home() / ".config" / "systemd" / "user"


def auto(on: bool):
    if not shutil.which("systemctl"):
        raise SystemExit("No systemd here. Add a cron line instead:  */30 * * * * " + f"{sys.executable} {Path(__file__)} pull --quiet")
    svc, tmr = UNIT / "lumen-copy.service", UNIT / "lumen-copy.timer"
    if on:
        UNIT.mkdir(parents=True, exist_ok=True)
        svc.write_text(f"[Unit]\nDescription=Copy the Lumen tablet to {COPY}\n\n[Service]\nType=oneshot\n"
                       f"ExecStart={sys.executable} {Path(__file__)} pull --quiet\n")
        tmr.write_text("[Unit]\nDescription=Copy the Lumen tablet every 30 minutes\n\n[Timer]\nOnBootSec=3min\n"
                       "OnUnitActiveSec=30min\nPersistent=true\n\n[Install]\nWantedBy=timers.target\n")
        subprocess.run(["systemctl", "--user", "daemon-reload"])
        subprocess.run(["systemctl", "--user", "enable", "--now", "lumen-copy.timer"])
        log("On: copies every 30 minutes while you're logged in. Log: journalctl --user -u lumen-copy")
    else:
        subprocess.run(["systemctl", "--user", "disable", "--now", "lumen-copy.timer"])
        log("Off. The copy stays where it is.")


def status():
    print("Copy folder:", COPY)
    print("Last copy:  ", _last())
    for name in [*FOLDERS, *BOOKS]:
        d = COPY / name
        if d.is_dir():
            fs = [f for f in d.rglob("*") if f.is_file()]
            print(f"  {name:15} {len(fs):6} files  {sum(f.stat().st_size for f in fs) / 1e9:6.2f} GB")
    h = sorted((COPY / "db-history").glob("*.sqlite3")) if (COPY / "db-history").is_dir() else []
    print(f"  daily database copies: {len(h)}" + (f" (newest {h[-1].name})" if h else ""))


if __name__ == "__main__":
    a = sys.argv[1:] or ["status"]
    try:
        if a[0] == "setup":
            setup()
        elif a[0] == "pull":
            if "--quiet" in a:
                try:
                    ssh_cmd(quiet=True)
                except SystemExit:
                    sys.exit(0)                     # tablet not around: nothing to do, not an error
            pull("--books" in a)
        elif a[0] == "push":
            push()
        elif a[0] == "serve":
            serve()
        elif a[0] == "restore-db":
            restore_db(a[1] if len(a) > 1 else None)
        elif a[0] == "auto":
            auto(len(a) < 2 or a[1] != "off")
        else:
            status()
    except KeyboardInterrupt:
        pass
