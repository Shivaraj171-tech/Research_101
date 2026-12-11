#!/data/data/com.termux/files/usr/bin/sh
# Start the PhD tracker. Copy to ~/.termux/boot/ to start it when the phone boots (needs Termux:Boot).
# Logs go to ~/phd-tracker.log.
termux-wake-lock                       # keep the CPU awake while Termux runs (release: termux-wake-unlock)
REPO="$HOME/Research_101"
[ -f "$HOME/.phd-tracker.env" ] && . "$HOME/.phd-tracker.env"   # e.g. export GITHUB_TOKEN=...
export PHD_BACKUP_DIR="${PHD_BACKUP_DIR:-$HOME/storage/shared/PhD-backups}"
cd "$REPO" || exit 1
# Restart the server if it ever exits.
while true; do
  python tracker/server.py >> "$HOME/phd-tracker.log" 2>&1
  sleep 5
done
