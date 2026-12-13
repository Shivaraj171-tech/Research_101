#!/data/data/com.termux/files/usr/bin/bash
# Upgrade everything under PhD OS without a PC: Termux packages, then the Debian (proot) system.
# Started from the platform's System page; output goes to ~/phd-maint.log.
set -o pipefail
export DEBIAN_FRONTEND=noninteractive
echo "-- Termux packages"
yes | pkg upgrade -y -o Dpkg::Options::=--force-confdef -o Dpkg::Options::=--force-confold || echo "termux upgrade had errors"
if command -v proot-distro >/dev/null; then
  echo "-- Debian packages"
  proot-distro login debian -- sh -c 'export DEBIAN_FRONTEND=noninteractive; apt-get update -q && apt-get -y -q -o Dpkg::Options::=--force-confold upgrade && apt-get -y -q autoremove' \
    || echo "debian upgrade had errors"
fi
echo "-- done. Restart the tablet if Termux itself was upgraded."
