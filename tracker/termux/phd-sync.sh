#!/data/data/com.termux/files/usr/bin/bash
# Keep the tablet's Research_101 in step with GitHub, both ways. Run by cron every 30 min
# and by the "Sync now" button. Log: ~/phd-sync.log
#  1. Commit anything you changed on the tablet (notes, docs, code) and push it.
#  2. Pull what changed on GitHub (your branch, then main) and restart the tracker if its code changed.
#  3. Optional: copy the Google Drive folder "PhD" to PhD-drive/ on the tablet (needs `rclone config`, remote "gdrive").
# Battery saver (flags written by the platform): no automatic sync at night; hourly on battery.
# "$1" = now (from the Update button) always runs.
if [ "$1" != now ]; then
  [ -f "$HOME/.lumen/rest" ] && exit 0      # rest mode: no background sync
  [ -f "$HOME/.lumen/night" ] && exit 0
  [ -f "$HOME/.lumen/sync-hourly" ] && [ "$(date +%M)" -ge 30 ] && exit 0
fi
REPO="$HOME/Research_101"
BRANCH="tracker-v2"
exec >>"$HOME/phd-sync.log" 2>&1
echo "== $(date '+%F %T')"
cd "$REPO" || exit 1
before=$(git rev-parse HEAD:tracker 2>/dev/null)

if ! git diff --quiet || ! git diff --cached --quiet || [ -n "$(git ls-files --others --exclude-standard)" ]; then
  git add -A && git commit -q -m "Edits from the tablet ($(date '+%F %H:%M'))" && echo "committed local edits"
fi

if gh auth status >/dev/null 2>&1; then
  git fetch -q origin || { echo "fetch failed (offline?)"; exit 0; }
  if git rev-parse -q --verify "origin/$BRANCH" >/dev/null; then
    git rebase -q "origin/$BRANCH" || { git rebase --abort; echo "CONFLICT with origin/$BRANCH: left as is"; }
  fi
  git merge -q --no-edit origin/main || { git merge --abort; echo "CONFLICT merging main: left as is"; }
  git push -q origin "HEAD:$BRANCH" && echo "pushed $BRANCH"
else
  echo "GitHub not signed in (run: gh auth login); skipped pull/push"
fi

after=$(git rev-parse HEAD:tracker 2>/dev/null)
if [ "$before" != "$after" ]; then
  echo "tracker code changed: updating tools and restarting"
  sh "$REPO/tracker/termux/install-tools.sh"
  pkill -f "tracker/server.py"   # start-tracker.sh's loop starts it again in 5 s
fi

if rclone listremotes 2>/dev/null | grep -q '^gdrive:'; then
  rclone copy gdrive:PhD "$HOME/storage/shared/PhD-drive" --update --quiet && echo "drive: copied gdrive:PhD -> PhD-drive"
  rclone copy "$HOME/storage/shared/PhD-backups" gdrive:PhD/backups --update --quiet && echo "drive: backups uploaded"
fi
