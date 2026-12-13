#!/data/data/com.termux/files/usr/bin/sh
# (Re)start everything PhD OS needs: wake lock, SSH, cron, the study platform.
termux-wake-lock
pgrep -x sshd >/dev/null || sshd
pgrep -x crond >/dev/null || crond
if ! pgrep -f "tracker/server.py" >/dev/null; then
  tmux kill-session -t tracker 2>/dev/null
  tmux new-session -d -s tracker "sh $HOME/Research_101/tracker/termux/start-tracker.sh"
fi
