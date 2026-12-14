# Lumen Bridge (Ubuntu): tablet and laptop as one

After the one-time setup below, install the Bridge once:

```bash
cd Research_101/tracker/laptop
python3 lumen_bridge.py install
sudo apt install libnotify-bin wl-clipboard python3-gi gir1.2-gtk-4.0   # if it says something is missing
```

Then, with no browser and nothing to start by hand:

- **Laptop to tablet:** open **Lumen Bridge** from your apps and drop PDFs or books on it, or in Files
  right-click a file and choose **Scripts → Send to tablet (Lumen)**. PDFs go straight into the
  tablet's Library; other files (EPUB and so on) into Lumen-transfer. Text and links: type them in the
  window, or **Send my clipboard**.
- **Tablet to laptop:** Lumen → System → Bridge → **Send to laptop** next to any file, the text box for
  text and links, or the **⇪** button in the PDF reader. Files land in `~/Lumen`, text on the
  clipboard, each with a notification (links get an **Open link** button).
- **AI:** while connected, the tablet's Ask and reader use the model running on this laptop
  (llama-server on port 8080 or Ollama on 11434; set `"model_port"` / `"model"` in
  `~/.config/lumen/laptop.json` for anything else).

It reconnects by itself over Wi-Fi or the USB cable. One SSH connection with the key you approved
carries everything, on loopback ports only. `python3 lumen_bridge.py status` says whether it's
connected; `python3 lumen_bridge.py uninstall` removes it.

---

# Lumen on your Linux laptop

Keeps a full copy of the tablet on the laptop (database, papers, sketches, voice notes, transfers)
and runs Lumen from that copy in the laptop's browser. Nothing on the tablet is ever deleted by it.

## One-time setup (about 5 minutes, tablet plugged in by USB)

1. Install the tools (Ubuntu/Debian; on Fedora use `sudo dnf install android-tools openssh-clients python3`):

   ```bash
   sudo apt install adb openssh-client python3 git
   ```

2. Get the code, then run setup:

   ```bash
   git clone -b tracker-v2 https://github.com/Shivaraj171-tech/Research_101.git
   cd Research_101/tracker/laptop
   python3 lumen_laptop.py setup
   ```

   No GitHub access on the laptop? The tablet carries the code too. With the tablet plugged in:

   ```bash
   adb pull /sdcard/Lumen-transfer/Research_101.bundle
   git clone -b tracker-v2 Research_101.bundle Research_101
   ```

3. If the tablet asks **Allow USB debugging?**, tap **Allow** (tick "Always allow from this computer").
   Run setup again if it stopped there.

4. On the tablet, open **Lumen → System**. A card says *A laptop asks to keep a copy of Lumen*.
   Tap **Allow**, then confirm. Setup on the laptop continues by itself.

5. Make the first copy (about 1.3 GB), then turn on the automatic copy:

   ```bash
   python3 lumen_laptop.py pull
   python3 lumen_laptop.py auto on
   ```

## Every day

| What | Command |
|---|---|
| Open Lumen on the laptop | `python3 lumen_laptop.py serve` (opens http://127.0.0.1:8775) |
| Copy now | `python3 lumen_laptop.py pull` |
| Also copy the offline reference books (~5 GB) | `python3 lumen_laptop.py pull --books` |
| Send PDFs you put in `~/Lumen-copy/PhD-papers/...` to the tablet | `python3 lumen_laptop.py push` |
| What's in the copy | `python3 lumen_laptop.py status` |
| Stop the automatic copy | `python3 lumen_laptop.py auto off` |

- The automatic copy runs every 30 minutes while you're logged in, over Wi-Fi when the tablet is on the
  same network, or over the USB cable. When the tablet isn't around it quietly does nothing.
- Lumen on the laptop shows a yellow **"copy of your tablet"** bar. Changes you make there stay on the
  laptop; the tablet is the original. New PDFs go back with `push`.
- A copy of the database is kept for each day, for 60 days, in `~/Lumen-copy/db-history/`.

## Use your laptop's AI model from the tablet

Run a model on the laptop, then link the two. While linked, the tablet's **Ask** and the reader's
**Assistant** use the laptop's model (with twice as many sources), and fall back to the tablet's own
small model the moment the laptop goes away. The answer says which one wrote it.

```bash
# 1. a model on the laptop: llama.cpp ...
llama-server -m ~/models/your-model.gguf --port 8080 -c 16384 -ngl 99
#    ... or Ollama
ollama serve            # and once: ollama pull <model>

# 2. the link (in another terminal)
python3 lumen_laptop.py link                       # finds llama-server (8080) or Ollama (11434)
python3 lumen_laptop.py link --port 1234 --model qwen3:8b   # any other OpenAI-compatible server
python3 lumen_laptop.py link on                    # keep it linked in the background (systemd)
```

While linked, the **live tablet** also opens in the laptop's browser at http://127.0.0.1:18765:
what you change there is changed on the tablet (unlike `serve`, which works on a copy).

How it works: one SSH connection from the laptop to the tablet (the key you approved in setup).
It carries the model's port to the tablet's loopback (127.0.0.1:8790) and the tablet's Lumen to the
laptop's loopback (127.0.0.1:18765). Nothing is opened to the Wi-Fi on either side.

## If the tablet's data is ever lost

```bash
python3 lumen_laptop.py restore-db                                  # the latest copy
python3 lumen_laptop.py restore-db ~/Lumen-copy/db-history/phd-2026-12-14.sqlite3   # a given day
```

It asks first, keeps the tablet's current database as `phd.sqlite3.before-restore`, and restarts Lumen.
Papers come back with `push` (put them in `~/Lumen-copy/PhD-papers/` first; they're already there).

## Good to know

- The tablet's Wi-Fi address is saved by setup in `~/.config/lumen/laptop.json`. If your router gives
  the tablet a new one, plug in by USB once and run `setup` again.
- To take a laptop's access away: tablet → Lumen → System → Laptop copy → **Stop access**.
- The copy folder is `~/Lumen-copy` (change it with `LUMEN_COPY=/path`, or `"copy"` in laptop.json).
- On the laptop, the offline reference search needs `kiwix-serve` (`sudo apt install kiwix-tools`) and
  `pull --books`; voice-note transcription only runs on the tablet; for the AI, see *Use your laptop's AI model* above.
