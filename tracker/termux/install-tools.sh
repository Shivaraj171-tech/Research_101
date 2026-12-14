#!/data/data/com.termux/files/usr/bin/sh
# Install/refresh the PhD OS helper commands from the repo into $PREFIX/bin.
# phd-sync runs this after pulling new tracker code, so tool updates arrive without a PC.
D="$(cd "$(dirname "$0")" && pwd)"
for f in phd-sync phd-services phd-upgrade phd-os-build lumen-backup; do
  [ -f "$D/$f.sh" ] || continue
  tr -d '\r' < "$D/$f.sh" > "$PREFIX/bin/$f.new" && chmod 755 "$PREFIX/bin/$f.new" && mv "$PREFIX/bin/$f.new" "$PREFIX/bin/$f"
done
printf '#!/data/data/com.termux/files/usr/bin/sh\nphd-services\n' > "$HOME/.termux/boot/01-start-services.sh"
# cron: GitHub sync every 30 min (battery saver may skip some), backup Sundays 13:00
( crontab -l 2>/dev/null | grep -v -e phd-sync -e lumen-backup
  echo "*/30 * * * * $PREFIX/bin/phd-sync"
  echo "0 13 * * 0 $PREFIX/bin/lumen-backup >> $HOME/lumen-backup.log 2>&1" ) | crontab -
echo "tools installed: phd-sync phd-services phd-upgrade phd-os-build lumen-backup"
