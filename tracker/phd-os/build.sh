#!/bin/bash
# Build PhD OS without Gradle: aapt2 + javac + d8 + apksigner (Android SDK on this PC).
set -e
export JAVA_HOME="C:/Program Files/Android/Android Studio/jbr"
cd "$(dirname "$0")"
SDK="$LOCALAPPDATA/Android/Sdk"; SDK="${SDK//\\//}"
BT="$SDK/build-tools/36.1.0"; JAR="$SDK/platforms/android-36/android.jar"
JBR="/c/Program Files/Android/Android Studio/jbr/bin"
rm -rf build && mkdir -p build/res build/classes build/dex
"$BT/aapt2.exe" compile --dir res -o build/res
"$BT/aapt2.exe" link -I "$JAR" --manifest AndroidManifest.xml -o build/unsigned.apk build/res/*.flat --java build/gen
"$JBR/javac.exe" -source 11 -target 11 -classpath "$JAR" -d build/classes $(find src build/gen -name '*.java') 2>&1 | grep -v "warning: \[options\]" || true
"$BT/d8.bat" --release --lib "$JAR" --min-api 26 --output build/dex $(find build/classes -name '*.class')
cp build/unsigned.apk build/with-dex.apk
python -I -c "import zipfile; z=zipfile.ZipFile('build/with-dex.apk','a'); z.write('build/dex/classes.dex','classes.dex'); z.close()"
"$BT/zipalign.exe" -f 4 build/with-dex.apk build/aligned.apk
[ -f phdos.keystore ] || "$JBR/keytool.exe" -genkeypair -keystore phdos.keystore -storepass phdos123 -keypass phdos123 \
   -alias phdos -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=PhD OS" >/dev/null 2>&1
"$BT/apksigner.bat" sign --ks phdos.keystore --ks-pass pass:phdos123 --out PhD-OS.apk build/aligned.apk
ls -la PhD-OS.apk
