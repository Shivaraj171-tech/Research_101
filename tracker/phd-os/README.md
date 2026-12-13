# PhD OS (Android home screen)

A tiny Android app that replaces the tablet's home screen with the study platform
(`http://localhost:8765`, served by Termux). The ⊞ button (top right) lists the few apps a
study tablet needs; long-press it for every app. PDFs from the Library open in Adobe Reader
through a read-only provider over `/sdcard/PhD-papers`.

Build on a PC with the Android SDK (no Gradle): `bash build.sh` → `PhD-OS.apk`.
The signing key (`phdos.keystore`) stays on the PC and is not committed; keep it to update the app.

Install and make it the home screen:

    adb install -r PhD-OS.apk
    adb shell pm grant org.phdos android.permission.READ_EXTERNAL_STORAGE
    adb shell cmd package set-home-activity org.phdos/.MainActivity

Go back to the stock Lenovo home screen at any time:

    adb shell cmd package set-home-activity com.tblenovo.launcher/com.android.searchlauncher.SearchLauncher

(or Settings → Apps → Default apps → Home app).
