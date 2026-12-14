#!/usr/bin/env python3
"""Lumen Bridge for Ubuntu: your tablet and laptop as one, without a browser.

    ./lumen_bridge.py install           one time: background service, app in the launcher,
                                        "Send to tablet" in the Files right-click menu (Scripts)
    ./lumen_bridge.py                   open the Lumen Bridge window
    ./lumen_bridge.py send FILE...      send PDFs, books or any file to the tablet (PDFs go into its Library)
    ./lumen_bridge.py text "..."        send text or a link to the tablet
    ./lumen_bridge.py clip              send what's on this laptop's clipboard
    ./lumen_bridge.py status            is the tablet connected?
    ./lumen_bridge.py daemon            the background link (the service runs this)
    ./lumen_bridge.py uninstall         remove the service, launcher entry and Files script

What arrives from the tablet lands in ~/Lumen (files) or on the clipboard (text), with a notification.
While connected, the tablet's Ask and reader also use the AI model running on this laptop
(llama-server on port 8080 or Ollama on 11434).

One SSH connection to the tablet (the key approved in setup: ./lumen_laptop.py setup) carries
everything, on loopback ports only; nothing is opened to the network:
    tablet 127.0.0.1:8791  -> laptop 127.0.0.1:8792  (this Bridge's receiver)
    tablet 127.0.0.1:8790  -> laptop model port      (AI)
    laptop 127.0.0.1:18765 -> tablet Lumen           (sending to the tablet)
Python 3.9+ standard library; the window needs GTK 4 (python3-gi, gir1.2-gtk-4.0), notifications
use notify-send (libnotify-bin), the clipboard wl-clipboard or xclip.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, unquote

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lumen_laptop as L  # noqa: E402  (SSH to the tablet, config)

RECV_PORT = 8792            # this laptop's receiver (loopback)
TABLET_RECV = 8791          # where the tablet reaches it
TABLET_AI = 8790            # where the tablet looks for the AI model
LIVE = 18765                # the tablet's Lumen, on this laptop's loopback
STATE = L.CONF_DIR / "bridge-state.json"
NAME = socket.gethostname()


def cfg() -> dict:
    c = L.conf()
    c.setdefault("inbox", str(Path.home() / "Lumen"))
    return c


INBOX = Path(cfg()["inbox"]).expanduser()


# ------------------------------------------------------------------ small helpers
def notify(title: str, body: str, open_target: str | None = None, action: str = "Open"):
    """Desktop notification; with open_target, a button that opens the file, folder or link."""
    if not shutil.which("notify-send"):
        print(f"{title}: {body}", flush=True)
        return

    def run():
        args = ["notify-send", "--app-name=Lumen Bridge", "-i", "phone", title, body]
        if open_target:
            try:
                r = subprocess.run(args[:1] + ["-A", f"open={action}"] + args[1:], capture_output=True, text=True,
                                   timeout=600)
                if r.returncode == 0 and r.stdout.strip() == "open":
                    subprocess.Popen(["xdg-open", open_target])
                if r.returncode == 0:
                    return
            except (OSError, subprocess.SubprocessError):
                pass
        subprocess.run(args, capture_output=True)
    threading.Thread(target=run, daemon=True).start()


def clip_set(text: str) -> bool:
    for cmd in (["wl-copy"], ["xclip", "-selection", "clipboard"], ["xsel", "-ib"]):
        if shutil.which(cmd[0]):
            try:
                subprocess.run(cmd, input=text.encode(), timeout=5)
                return True
            except (OSError, subprocess.SubprocessError):
                pass
    return False


def clip_get() -> str:
    for cmd in (["wl-paste", "-n"], ["xclip", "-selection", "clipboard", "-o"], ["xsel", "-ob"]):
        if shutil.which(cmd[0]):
            r = subprocess.run(cmd, capture_output=True, timeout=5)
            if r.returncode == 0:
                return r.stdout.decode("utf-8", "replace")
    raise SystemExit("Can't read the clipboard: sudo apt install wl-clipboard")


def unique(name: str) -> Path:
    INBOX.mkdir(parents=True, exist_ok=True)
    name = re.sub(r"[^\w.\- ()]+", "_", Path(name.replace("\\", "/")).name).strip(" .")[:150] or "file"
    p = INBOX / name
    i = 1
    while p.exists():
        p = INBOX / f"{Path(name).stem}-{i}{Path(name).suffix}"
        i += 1
    return p


def state() -> dict:
    try:
        s = json.loads(STATE.read_text())
        if time.time() - s.get("at", 0) > 90:          # the daemon writes every 30 s
            s["connected"] = False
        return s
    except (OSError, ValueError):
        return {"connected": False}


def write_state(**kw):
    L.CONF_DIR.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps({"at": time.time(), **kw}))


def model_port() -> int | None:
    c = cfg()
    ports = [int(c["model_port"])] if c.get("model_port") else [8080, 11434]
    for p in ports:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{p}/v1/models", timeout=2):
                return p
        except Exception:  # noqa: BLE001
            pass
    return None


# ------------------------------------------------------------------ receiver: what the tablet sends
class Receiver(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def reply(self, obj, code=200):
        b = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if self.path == "/hello":
            return self.reply({"name": NAME, "inbox": str(INBOX)})
        self.reply({"error": "not found"}, 404)

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        if self.path == "/file":
            dest = unique(unquote(self.headers.get("X-File-Name") or "file"))
            part = dest.with_name(dest.name + ".part")
            left = n
            with part.open("wb") as f:
                while left:
                    chunk = self.rfile.read(min(1 << 20, left))
                    if not chunk:
                        break
                    f.write(chunk)
                    left -= len(chunk)
            if left:
                part.unlink(missing_ok=True)
                return self.reply({"error": "cut off"}, 400)
            part.replace(dest)
            notify("From your tablet", f"{dest.name} is in {INBOX.name}/", str(dest))
            return self.reply({"saved": dest.name})
        if self.path == "/text":
            text = str(json.loads(self.rfile.read(n) or b"{}").get("text", ""))[:20000]
            copied = clip_set(text)
            link = re.match(r"^https?://\S+$", text.strip())
            notify("From your tablet" + (" (copied)" if copied else ""), text[:200],
                   text.strip() if link else None, "Open link")
            return self.reply({"ok": True})
        self.reply({"error": "not found"}, 404)


def daemon():
    if not L.KEY.exists():
        raise SystemExit("Set up the link once first: ./lumen_laptop.py setup")
    srv = ThreadingHTTPServer(("127.0.0.1", RECV_PORT), Receiver)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    L.log(f"Bridge receiver on 127.0.0.1:{RECV_PORT}; files go to {INBOX}")
    first = True
    while True:
        L._ssh = None
        try:
            base = L.ssh_cmd(quiet=True)
        except SystemExit:
            write_state(connected=False)
            time.sleep(20)
            continue
        mp = model_port() or (11434 if shutil.which("ollama") else 8080)
        mname = cfg().get("model", "")
        subprocess.run(base + [f"mkdir -p ~/.lumen && printf %s '{mname}' > ~/.lumen/laptop-model"],
                       capture_output=True, timeout=30)
        cmd = base[:-1] + ["-N", "-o", "ExitOnForwardFailure=yes", "-o", "ServerAliveCountMax=3",
                           "-R", f"{TABLET_RECV}:127.0.0.1:{RECV_PORT}", "-R", f"{TABLET_AI}:127.0.0.1:{mp}",
                           "-L", f"{LIVE}:127.0.0.1:8765", base[-1]]
        p = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        time.sleep(3)
        if p.poll() is None:
            L.log("Connected to the tablet")
            if first:
                notify("Lumen Bridge", "Connected to your tablet")
            first = False
            while p.poll() is None:
                write_state(connected=True, ai=model_port() is not None)
                time.sleep(30)
        err = (p.stderr.read() or b"").decode(errors="replace").strip()
        write_state(connected=False)
        L.log("Link dropped" + (f": {err[-200:]}" if err else "") + "; reconnecting")
        time.sleep(10)


# ------------------------------------------------------------------ sending to the tablet
def _tablet(path: str, data, headers: dict, timeout=3600) -> dict:
    req = urllib.request.Request(f"http://127.0.0.1:{LIVE}{path}", data=data, method="POST",
                                 headers={"X-Lumen-From": NAME, **headers})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError(json.load(e).get("error", str(e))) from None
    except OSError:
        raise RuntimeError("The tablet isn't connected (is Lumen Bridge running? ./lumen_bridge.py install)") from None


def send_file(path: Path) -> str:
    with path.open("rb") as f:
        r = _tablet("/api/transfer/upload", f, {"X-File-Name": quote(path.name), "X-Lumen-Auto": "1",
                                               "Content-Length": str(path.stat().st_size),
                                               "Content-Type": "application/octet-stream"})
    return f"“{r['title']}” is in the tablet's Library" if "title" in r else f"{r.get('name', path.name)} is on the tablet"


def send_text(text: str) -> str:
    text = text.strip()
    if not text:
        raise RuntimeError("Nothing to send")
    _tablet("/api/transfer/text", json.dumps({"text": text}).encode(), {"Content-Type": "application/json"}, 20)
    return "Sent to the tablet"


def cli_send(files: list[str]):
    ok = 0
    for f in files:
        p = Path(f)
        if not p.is_file():
            print("Not a file:", f)
            continue
        try:
            msg = send_file(p)
            ok += 1
            print(msg)
        except RuntimeError as e:
            notify("Lumen Bridge", f"Couldn't send {p.name}: {e}")
            raise SystemExit(str(e))
    if ok:
        notify("Sent to your tablet", f"{ok} file{'s' if ok > 1 else ''}" if ok > 1 else msg)


# ------------------------------------------------------------------ the window (GTK 4)
def window():
    try:
        import gi
        gi.require_version("Gtk", "4.0")
        from gi.repository import Gdk, Gio, GLib, Gtk, Pango
    except (ImportError, ValueError):
        raise SystemExit("The window needs GTK 4: sudo apt install python3-gi gir1.2-gtk-4.0")

    app = Gtk.Application(application_id="org.lumen.Bridge", flags=Gio.ApplicationFlags.DEFAULT_FLAGS)

    def activate(app):
        if app.get_windows():
            return app.get_windows()[0].present()
        win = Gtk.ApplicationWindow(application=app, title="Lumen Bridge", default_width=460, default_height=560)
        css = Gtk.CssProvider()
        css_text = """
            .drop { border: 2px dashed alpha(currentColor, .25); border-radius: 16px; padding: 28px; }
            .drop.over { border-color: @accent_color; background: alpha(@accent_color, .08); }
            .big { font-size: 15pt; font-weight: 600; } .dim { opacity: .65; }
            .pill { border-radius: 999px; padding: 4px 12px; background: alpha(currentColor, .06); }
            .pill.on { background: alpha(@success_color, .18); }
        """
        if hasattr(css, "load_from_string"):          # GTK 4.12+
            css.load_from_string(css_text)
        else:
            css.load_from_data(css_text.encode())
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14, margin_top=18, margin_bottom=18,
                      margin_start=18, margin_end=18)
        win.set_child(box)
        status = Gtk.Label(xalign=0, css_classes=["pill"])
        box.append(status)

        drop = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, css_classes=["drop"])
        drop.append(Gtk.Label(label="Drop PDFs or books here", css_classes=["big"]))
        drop.append(Gtk.Label(label="They go to your tablet. PDFs land in its Library.", css_classes=["dim"]))
        choose = Gtk.Button(label="Choose files…", halign=Gtk.Align.CENTER)
        drop.append(choose)
        box.append(drop)
        msg = Gtk.Label(xalign=0, wrap=True, css_classes=["dim"])
        box.append(msg)

        row = Gtk.Box(spacing=8)
        entry = Gtk.Entry(placeholder_text="Text or a link for the tablet", hexpand=True)
        sendb = Gtk.Button(label="Send")
        row.append(entry)
        row.append(sendb)
        box.append(row)
        clipb = Gtk.Button(label="Send my clipboard")
        box.append(clipb)

        head = Gtk.Box(spacing=8)
        head.append(Gtk.Label(label="From your tablet", xalign=0, hexpand=True, css_classes=["big"]))
        openf = Gtk.Button(label="Open folder")
        head.append(openf)
        box.append(head)
        lst = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE, css_classes=["boxed-list"])
        sc = Gtk.ScrolledWindow(vexpand=True)
        sc.set_child(lst)
        box.append(sc)

        def say(text):
            GLib.idle_add(msg.set_label, text)

        def bg(fn, *a):
            def run():
                try:
                    say(fn(*a))
                except RuntimeError as e:
                    say(str(e))
            threading.Thread(target=run, daemon=True).start()

        def send_paths(paths):
            def run():
                for i, p in enumerate(paths, 1):
                    say(f"Sending {p.name} ({i}/{len(paths)})…")
                    try:
                        say(send_file(p))
                    except RuntimeError as e:
                        return say(str(e))
            threading.Thread(target=run, daemon=True).start()

        def on_drop(_t, value, _x, _y):
            drop.remove_css_class("over")
            send_paths([Path(f.get_path()) for f in value.get_files() if f.get_path()])
            return True
        dt = Gtk.DropTarget.new(Gdk.FileList, Gdk.DragAction.COPY)
        dt.connect("drop", on_drop)
        dt.connect("enter", lambda *_: (drop.add_css_class("over"), Gdk.DragAction.COPY)[1])
        dt.connect("leave", lambda *_: drop.remove_css_class("over"))
        drop.add_controller(dt)

        def on_choose(_b):
            dlg = Gtk.FileChooserNative(title="Send to tablet", transient_for=win, action=Gtk.FileChooserAction.OPEN,
                                        select_multiple=True)

            def done(d, resp):
                if resp == Gtk.ResponseType.ACCEPT:
                    fs = d.get_files()
                    send_paths([Path(fs.get_item(i).get_path()) for i in range(fs.get_n_items())])
                d.destroy()
            dlg.connect("response", done)
            dlg.show()
            win._dlg = dlg                        # keep a reference while it is open
        choose.connect("clicked", on_choose)

        def on_send(*_):
            t = entry.get_text()
            entry.set_text("")
            bg(send_text, t)
        sendb.connect("clicked", on_send)
        entry.connect("activate", on_send)
        clipb.connect("clicked", lambda *_: bg(lambda: send_text(clip_get())))
        openf.connect("clicked", lambda *_: (INBOX.mkdir(parents=True, exist_ok=True), subprocess.Popen(["xdg-open", str(INBOX)])))

        shown = {"files": None}

        def refresh():
            s = state()
            if s.get("connected"):
                status.set_label("● Tablet connected" + (" · AI from this laptop" if s.get("ai") else ""))
                status.add_css_class("on")
            else:
                status.set_label("○ Looking for your tablet…  (same Wi-Fi or USB cable)")
                status.remove_css_class("on")
            files = sorted((p for p in INBOX.glob("*") if p.is_file() and not p.name.endswith(".part")),
                           key=lambda p: p.stat().st_mtime, reverse=True)[:12] if INBOX.is_dir() else []
            if [f.name for f in files] != shown["files"]:
                shown["files"] = [f.name for f in files]
                while (c := lst.get_first_child()):
                    lst.remove(c)
                for f in files:
                    r = Gtk.Box(spacing=8, margin_top=6, margin_bottom=6, margin_start=8, margin_end=8)
                    r.append(Gtk.Label(label=f.name, xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.END))
                    b = Gtk.Button(label="Open", css_classes=["flat"])
                    b.connect("clicked", lambda _b, p=f: subprocess.Popen(["xdg-open", str(p)]))
                    r.append(b)
                    lst.append(r)
                if not files:
                    lst.append(Gtk.Label(label="Nothing yet. On the tablet: System → Bridge → Send to laptop.",
                                         css_classes=["dim"], margin_top=12, margin_bottom=12, wrap=True))
            return True
        refresh()
        GLib.timeout_add_seconds(3, refresh)
        win.present()

    app.connect("activate", activate)
    app.run([])


# ------------------------------------------------------------------ install
UNIT = Path.home() / ".config" / "systemd" / "user" / "lumen-bridge.service"
DESKTOP = Path.home() / ".local" / "share" / "applications" / "lumen-bridge.desktop"
SCRIPT = Path.home() / ".local" / "share" / "nautilus" / "scripts" / "Send to tablet (Lumen)"


def install():
    if not L.KEY.exists():
        raise SystemExit("First connect the laptop to the tablet once: ./lumen_laptop.py setup")
    me = f"{sys.executable} {Path(__file__).resolve()}"
    UNIT.parent.mkdir(parents=True, exist_ok=True)
    UNIT.write_text("[Unit]\nDescription=Lumen Bridge (tablet link)\nAfter=network-online.target\n\n"
                    f"[Service]\nExecStart={me} daemon\nRestart=always\nRestartSec=15\n\n[Install]\nWantedBy=default.target\n")
    DESKTOP.parent.mkdir(parents=True, exist_ok=True)
    DESKTOP.write_text("[Desktop Entry]\nType=Application\nName=Lumen Bridge\nComment=Send files, books and text to your tablet\n"
                       f"Exec={me}\nIcon=phone\nTerminal=false\nCategories=Utility;\nStartupNotify=true\n")
    SCRIPT.parent.mkdir(parents=True, exist_ok=True)
    SCRIPT.write_text(f'#!/bin/sh\nexec {me} send "$@"\n')
    SCRIPT.chmod(0o755)
    subprocess.run(["systemctl", "--user", "daemon-reload"])
    subprocess.run(["systemctl", "--user", "enable", "--now", "lumen-bridge.service"])
    missing = [pkg for exe, pkg in (("notify-send", "libnotify-bin"), ("wl-copy", "wl-clipboard")) if not shutil.which(exe)]
    try:
        import gi  # noqa: F401
    except ImportError:
        missing += ["python3-gi", "gir1.2-gtk-4.0"]
    print("Installed:\n  · runs in the background whenever you're logged in\n  · 'Lumen Bridge' in your apps\n"
          "  · Files → right-click → Scripts → Send to tablet (Lumen)\n  · things from the tablet land in", INBOX)
    if missing:
        print("\nFor notifications, clipboard and the window, also run:\n  sudo apt install " + " ".join(missing))


def uninstall():
    subprocess.run(["systemctl", "--user", "disable", "--now", "lumen-bridge.service"])
    for f in (UNIT, DESKTOP, SCRIPT):
        f.unlink(missing_ok=True)
    print("Removed. Your files in", INBOX, "stay where they are.")


if __name__ == "__main__":
    a = sys.argv[1:]
    try:
        cmd = a[0] if a else "window"
        if cmd == "daemon":
            daemon()
        elif cmd == "send":
            cli_send(a[1:])
        elif cmd == "text":
            print(send_text(" ".join(a[1:])))
        elif cmd == "clip":
            print(send_text(clip_get()))
        elif cmd == "install":
            install()
        elif cmd == "uninstall":
            uninstall()
        elif cmd == "status":
            s = state()
            print("Tablet:", "connected" if s.get("connected") else "not connected",
                  "· AI from this laptop" if s.get("ai") else "")
        else:
            window()
    except RuntimeError as e:
        raise SystemExit(str(e))
    except KeyboardInterrupt:
        pass
