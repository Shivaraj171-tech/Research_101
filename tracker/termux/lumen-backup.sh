#!/data/data/com.termux/files/usr/bin/bash
# Lumen OS backup: your study database, notes, highlights and PDFs in one file.
#   ~/storage/shared/Lumen-backups/lumen-YYYY-MM-DD.tar   (keeps the newest 3; 6 more on the SD card)
# The PC copies it with E:\tablet\backup-tablet.ps1. If rclone has a remote named "gdrive",
# the file is also copied to Google Drive (folder Lumen-backups). Run weekly by cron, or from System.
set -u
OUT="$HOME/storage/shared/Lumen-backups"
DAY=$(date +%F)
TMP="$HOME/.cache/lumen-backup"
mkdir -p "$OUT" "$TMP"
echo "== $(date '+%F %T') backup"

# a consistent copy of the live database (sqlite's own backup, safe while the platform runs)
python - "$HOME/Research_101/tracker/data/phd.sqlite3" "$TMP/phd.sqlite3" <<'EOF'
import sqlite3, sys
src, dst = sqlite3.connect(sys.argv[1]), sqlite3.connect(sys.argv[2])
src.backup(dst); dst.close(); src.close()
EOF
cat > "$TMP/README.txt" <<EOF
Lumen OS backup, $DAY
phd.sqlite3  - log, papers, notes, highlights, cards, deadlines, settings
PhD-papers/  - your PDFs
To restore: copy phd.sqlite3 to ~/Research_101/tracker/data/ and PhD-papers/ to the tablet's shared storage.
EOF
tar -cf "$OUT/lumen-$DAY.tar.part" -C "$TMP" phd.sqlite3 README.txt -C "$HOME/storage/shared" PhD-papers \
  && mv "$OUT/lumen-$DAY.tar.part" "$OUT/lumen-$DAY.tar" || { echo "backup FAILED"; exit 1; }
rm -f "$TMP/phd.sqlite3"
ls -1t "$OUT"/lumen-*.tar | tail -n +4 | xargs -r rm -f
echo "saved $OUT/lumen-$DAY.tar ($(du -h "$OUT/lumen-$DAY.tar" | cut -f1))"
date +%s > "$HOME/.lumen/last-backup" 2>/dev/null || { mkdir -p "$HOME/.lumen"; date +%s > "$HOME/.lumen/last-backup"; }

# a second copy on the SD card, if there is one (separate from the tablet's own memory); keeps 6
SD="$HOME/storage/external-1"
if [ -d "$SD" ] && [ -w "$SD" ]; then
  mkdir -p "$SD/Lumen/Lumen-backups"
  cp "$OUT/lumen-$DAY.tar" "$SD/Lumen/Lumen-backups/lumen-$DAY.tar.part" && mv "$SD/Lumen/Lumen-backups/lumen-$DAY.tar.part" "$SD/Lumen/Lumen-backups/lumen-$DAY.tar" \
    && echo "copied to the SD card"
  ls -1t "$SD/Lumen/Lumen-backups"/lumen-*.tar | tail -n +7 | xargs -r rm -f
fi

if command -v rclone >/dev/null && rclone listremotes 2>/dev/null | grep -q '^gdrive:'; then
  rclone copy "$OUT/lumen-$DAY.tar" gdrive:Lumen-backups && echo "copied to Google Drive"
fi
