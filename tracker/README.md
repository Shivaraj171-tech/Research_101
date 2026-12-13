# PhD tracker

One page to track the PhD: milestones and issues from this repo, deadline countdowns, theorem status, a daily log and a reading tracker for the papers in `library/library.csv`. It runs on a spare Android phone and you open it from any of your devices.

It is a small Python server (standard library only) with a SQLite database and a single web page. Your data lives in `tracker/data/phd.sqlite3` on the phone. That folder is git-ignored, so `git pull` updates the code without touching your data.

## Try it on a computer first

```sh
python tracker/server.py
# open http://localhost:8765
```

To see milestones from this private repo, set `GITHUB_TOKEN` to a token that can read its issues (a fine-grained token with read-only "Issues" access to this one repository is enough), then press **Sync GitHub**.

## Set it up on the phone

These steps were written in December 2026. Android and Termux change often, so check the linked pages if a menu name is different on your phone.

1. **Install Termux and Termux:Boot from [F-Droid](https://f-droid.org/packages/com.termux/)** (or from the [termux-app GitHub releases](https://github.com/termux/termux-app/releases)). The Google Play listing is a separate build. Install both apps from the same source, because add-ons must be signed the same way as the main app.
2. In Termux:
   ```sh
   pkg update && pkg upgrade
   pkg install python git
   termux-setup-storage            # lets backups go to the phone's shared storage
   git clone https://github.com/Shivaraj171-tech/Research_101.git
   ```
   The repo is private, so `git clone` asks for your GitHub username and a token as the password.
3. Optional, for milestone sync: create `~/.phd-tracker.env` containing `export GITHUB_TOKEN=...`.
4. Start it once by hand to check it works:
   ```sh
   sh ~/Research_101/tracker/termux/start-tracker.sh
   ```
   Then open `http://localhost:8765` in the phone's browser.
5. Start it automatically on boot: open the Termux:Boot app once, then
   ```sh
   mkdir -p ~/.termux/boot
   cp ~/Research_101/tracker/termux/start-tracker.sh ~/.termux/boot/
   ```

### Keep it running

Android stops background apps to save battery. On the phone:

- **Settings → Apps → Termux → Battery: Unrestricted** (the wording differs between brands; see [dontkillmyapp.com](https://dontkillmyapp.com/) for your phone).
- **Developer options → Stay awake** (screen stays on while charging). You can also turn the screen brightness to its minimum.
- The start script runs `termux-wake-lock`, which keeps a "wake lock" notification in Termux.
- Android 12 and later can kill background child processes ("phantom process killer"). One Python server is usually fine. If the server still gets killed, newer Android versions have **Developer options → Disable child process restrictions**. I have not confirmed this option exists on every phone; check yours.

### Open it from your laptop or main phone

Install [Tailscale](https://tailscale.com/download) on the spare phone and on your other devices, and sign in to the same account on all of them. Then open `http://<phone's Tailscale IP>:8765` (the IP is shown in the Tailscale app, starting with `100.`). This works from anywhere without opening ports on your router.

On the phone itself, open the page in Chrome and use **Add to Home screen**. On other devices the page is served over plain `http://`, so browsers treat it as a shortcut rather than a full offline app. That is expected.

### Safety and backups

- **No login.** Anyone who can reach port 8765 can read and edit the tracker. Over Tailscale only your devices can. On home Wi-Fi, other people on the same Wi-Fi could too, so don't run it on a shared or public network. A password can be added later.
- **Battery.** A phone that is always plugged in can have its battery swell over months. If your phone has a charging limit ("Protect battery", "Adaptive charging" or similar), turn it on, keep the phone somewhere cool and uncovered, and check it now and then for bulging. Stop using it if the back or screen starts lifting.
- **Backups.** The server writes a copy of the database every day to `PhD-backups/` in the phone's shared storage (the last 30 days are kept). That still lives on the same phone, so copy the folder off now and then, or use **Export all data (JSON)** at the bottom of the page and save the file somewhere else. To restore, stop the server and copy a backup over `tracker/data/phd.sqlite3`.

## v2: a learning platform (Today, Library, Learn, Research)

The page now has four tabs (a bottom bar on phones and tablets):

- **Today**: streak, hours, cards due, next deadline, a short plan for the day (review, next paper, explain one idea, log), deadlines, GitHub milestones and the daily log.
- **Library**: every paper in `library/library.csv`, the textbooks in `library/textbooks.csv` and all `docs/*.md` in one search. Papers whose PDF is on the device get a **PDF** button (files from `papers/download_papers.py` or `scripts/fetch_pdfs.py`, in `PHD_PDF_DIR`). Docs open in a reader with working links, and a search also lists matching sections inside the docs. The paper explainers page opens from the top card.
- **Learn**: flashcards with spaced repetition (an SM-2 schedule close to Anki's: Again / Hard / Good / Easy, keys 1-4, space to reveal). Cards are seeded from `scripts/paper_quiz.py` (multiple choice per paper, glossary) and from each paper's "why it matters"; you can write your own. 15 new cards a day by default (change it under Decks). **Quiz** asks 10 multiple-choice questions; wrong answers come back in reviews. **Explain it** asks you to write a paper or concept in your own words, then shows the library note and matching doc sections to compare and rate yourself. **Gaps** lists your weakest decks, cards you keep forgetting, papers read but never explained, and explanations you rated "partly" or "missed".
- **Research**: a page per theorem (status, one-line note and a Markdown page for statement, proof notes and open steps), a runner for `stage0/` and `sim/` scripts with their output kept, and the figures in `sim/results/`.

Seeding is idempotent: new questions added to the repo appear after a restart and never reset your review history.

## Settings

| Variable | Default | Meaning |
| --- | --- | --- |
| `PHD_PORT` | `8765` | Port |
| `PHD_HOST` | `0.0.0.0` | Address to listen on |
| `PHD_DB` | `tracker/data/phd.sqlite3` | Database file |
| `PHD_BACKUP_DIR` | `tracker/backups` (the Termux script uses `~/storage/shared/PhD-backups`) | Backup folder |
| `PHD_BACKUP_KEEP` | `30` | Daily backups to keep |
| `PHD_REPO` | `Shivaraj171-tech/Research_101` | Repo for milestones and issues |
| `GITHUB_TOKEN` | none | Needed to sync issues from a private repo |
| `PHD_PDF_DIR` | `library/pdfs` (the Termux script uses `~/storage/shared/PhD-papers`) | Downloaded PDFs, one folder per library topic |
| `PHD_RUNNER` | this Python | Command for `stage0/` and `sim/` scripts, with `{repo}` and `{script}` placeholders. The Termux script runs them in Debian (proot-distro), where numpy and scipy are installed |

## What's in v1, and what's next

v1 has the dashboard (milestones, deadlines, theorem status), the daily log and the reading tracker. The seed deadlines come from `docs/07-venues-and-roadmap.md`; check them against the venue sites. Theorem statuses start as "open"; set them to where you really are.

Possible next sections: a PDF library stored on the phone, quizzes and flashcards from the post-mortems, the paper explainers, and an experiment log that runs `stage0/` scripts.

## v3: reading and research tools

- **Reader** (`/reader.html?doc=<pdf>&paper=<id>`): the Library's *Read* button opens papers in a
  built-in pdf.js reader (vendored in `static/vendor/pdfjs`, Apache-2.0). Select text to highlight
  it in four colours, add a note, or turn it into a flashcard for Learn. Notes on a page, pinch to
  zoom, dark pages, and it reopens at the page you stopped on. Highlights live in the `annotations`
  table, so they are in exports, backups and Git sync of the data.
- **Continue reading** on Today, with progress for the last three papers.
- **Add & discover** (Library): add a paper from an arXiv id/link, a DOI or a PDF link (the PDF is
  downloaded into `PHD_PDF_DIR/<topic>/`), or pick from the newest arXiv papers for your topics.
  Papers without a free PDF get a *+ PDF* button to attach one you downloaded.
- **My highlights** (Library): every highlight and note across papers, searchable, plus a
  BibTeX export of the library at `/api/bibtex` (`?status=done` for read papers only).
- **Focus timer** on Today: 25/50/90 minute sessions that are logged automatically.
