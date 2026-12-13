#!/data/data/com.termux/files/usr/bin/bash
# Rebuild the PhD OS home-screen app on the tablet itself and open the installer.
# Needs: pkg install openjdk-21 d8 aapt2 aapt apksigner, ~/.phdos/android.jar and ~/.phdos/phdos.keystore
# (the same key as the installed app, so it installs as an update and keeps your settings).
set -e
SRC="$HOME/Research_101/tracker/phd-os"
K="$HOME/.phdos"
JAR="$K/android.jar"
[ -f "$JAR" ] && [ -f "$K/phdos.keystore" ] || { echo "missing $JAR or $K/phdos.keystore"; exit 1; }
B="$(mktemp -d)"
trap 'rm -rf "$B"' EXIT
cd "$SRC"
mkdir -p "$B/res" "$B/classes" "$B/dex" "$B/gen"
echo "-- resources"
aapt2 compile --dir res -o "$B/res"
aapt2 link -I "$JAR" --manifest AndroidManifest.xml -o "$B/unsigned.apk" "$B"/res/*.flat --java "$B/gen"
echo "-- java"
javac -nowarn -source 11 -target 11 -classpath "$JAR" -d "$B/classes" $(find src "$B/gen" -name '*.java') 2>&1 | grep -v "warning" || true
echo "-- dex"
d8 --release --lib "$JAR" --min-api 26 --output "$B/dex" $(find "$B/classes" -name '*.class')
cp "$B/unsigned.apk" "$B/app.apk"
(cd "$B/dex" && zip -q -j "$B/app.apk" classes.dex)
zipalign -f 4 "$B/app.apk" "$B/aligned.apk"
OUT="$HOME/storage/shared/Download/PhD-OS.apk"
apksigner sign --ks "$K/phdos.keystore" --ks-pass file:"$K/pass" --out "$OUT" "$B/aligned.apk"
echo "-- built $OUT; opening the installer (tap Install)"
[ -n "$NO_OPEN" ] || termux-open --content-type application/vnd.android.package-archive "$OUT" || echo "open Downloads/PhD-OS.apk to install"
