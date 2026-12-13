#!/data/data/com.termux/files/usr/bin/sh
# Start the PhD tracker. Copy to ~/.termux/boot/ to start it when the phone boots (needs Termux:Boot).
# Logs go to ~/phd-tracker.log.
termux-wake-lock                       # keep the CPU awake while Termux runs (release: termux-wake-unlock)
REPO="$HOME/Research_101"
[ -f "$HOME/.phd-tracker.env" ] && . "$HOME/.phd-tracker.env"   # e.g. export GITHUB_TOKEN=...
export PHD_BACKUP_DIR="${PHD_BACKUP_DIR:-$HOME/storage/shared/PhD-backups}"
# Security: listen only on this device. Use the platform from the PC through SSH:
#   ssh -L 8765:localhost:8765 tablet   then open http://localhost:8765
export PHD_HOST="${PHD_HOST:-127.0.0.1}"
export PHD_PDF_DIR="${PHD_PDF_DIR:-$HOME/storage/shared/PhD-papers}"
# numpy/scipy/matplotlib live in the Debian (proot-distro) install, so run the stage0/ and sim/ scripts there.
PD="$PREFIX/var/lib/proot-distro"
if command -v proot-distro >/dev/null 2>&1 && { [ -d "$PD/installed-rootfs/debian" ] || [ -d "$PD/containers/debian" ]; }; then
  [ -n "$PHD_RUNNER" ] || export PHD_RUNNER="proot-distro login debian --bind {repo}:{repo} -- sh -c 'cd {repo} && python3 {script}'"
fi
cd "$REPO" || exit 1
# Restart the server if it ever exits.
while true; do
  python tracker/server.py >> "$HOME/phd-tracker.log" 2>&1
  sleep 5
done
