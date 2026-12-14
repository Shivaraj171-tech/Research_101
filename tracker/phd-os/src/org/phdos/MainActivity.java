package org.phdos;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.graphics.Color;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.webkit.PermissionRequest;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.Toast;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.IntentFilter;
import java.io.File;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * PhD OS: a home screen that is the study platform (served by Termux on localhost:8765),
 * plus a small menu with the few apps a study tablet needs.
 */
public class MainActivity extends Activity {
    static final String HOME = "http://localhost:8765/";
    static final String[][] APPS = {
        {"Termux (Linux, type 'desktop')", "com.termux"},
        {"Linux desktop display", "com.termux.x11"},
        {"Files", "com.google.android.documentsui"},
        {"Files by Google", "com.google.android.apps.nbu.files"},
        {"PDF reader", "com.adobe.reader"},
        {"Chrome", "com.android.chrome"},
        {"Google Drive", "com.google.android.apps.docs"},
        {"Play Store", "com.android.vending"},
        {"Settings", "com.android.settings"},
    };

    static final String BIN = "/data/data/com.termux/files/usr/bin/";
    /** Menu label, Termux command, message shown when started. */
    static final String[][] TERMUX_ACTIONS = {
        {"\u25B6  Linux desktop", "desktop", "Starting the Linux desktop\u2026"},
        {"\u25A0  Stop Linux desktop", "desktop-stop", "Linux desktop stopped"},
        {"\u21C5  Sync with GitHub now", "phd-sync", "Syncing with GitHub\u2026"},
        {"\u27F3  Restart platform services", "phd-services", "Restarting the platform\u2026"},
    };

    WebView web;
    ValueCallback<Uri[]> fileCb;
    static final int PICK_FILE = 7;
    static final int MIC = 8;
    PermissionRequest micReq;   // a page asked for the microphone (voice notes)

    @Override public void onRequestPermissionsResult(int code, String[] perms, int[] res) {
        if (code != MIC || micReq == null) return;
        if (res.length > 0 && res[0] == PackageManager.PERMISSION_GRANTED)
            micReq.grant(new String[] { PermissionRequest.RESOURCE_AUDIO_CAPTURE });
        else micReq.deny();
        micReq = null;
    }

    @Override protected void onActivityResult(int req, int res, Intent data) {
        super.onActivityResult(req, res, data);
        if (req == PICK_FILE && fileCb != null) {
            fileCb.onReceiveValue(WebChromeClient.FileChooserParams.parseResult(res, data));
            fileCb = null;
        }
    }
    LumenBridge bridge;
    Button appsBtn;
    android.app.Presentation big;     // slides on a TV / projector the tablet casts to (a second display)
    android.hardware.display.DisplayManager dm;
    String pending;            // URL (from a share/notification) to open once the server answers
    static boolean screenRx;   // screen on/off receiver registered once per process
    final Handler handler = new Handler();
    boolean failed = false;
    int retries = 0;

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        getWindow().setStatusBarColor(Color.parseColor("#14161A"));
        getWindow().setNavigationBarColor(Color.parseColor("#14161A"));
        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(Color.parseColor("#14161A"));

        WebView.setWebContentsDebuggingEnabled(true);  // lets the PC inspect the page over USB
        web = new WebView(this);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setDatabaseEnabled(true);
        s.setLoadWithOverviewMode(true);
        s.setUseWideViewPort(true);
        s.setBuiltInZoomControls(true);
        s.setDisplayZoomControls(false);
        web.setBackgroundColor(Color.parseColor("#14161A"));
        String ver = "?";
        try { ver = getPackageManager().getPackageInfo(getPackageName(), 0).versionName; } catch (Exception ignored) { }
        s.setUserAgentString(s.getUserAgentString() + " PhDOS/" + ver);
        bridge = new LumenBridge(this);
        web.addJavascriptInterface(bridge, "LumenOS");
        web.setWebViewClient(new Client());
        web.setWebChromeClient(new WebChromeClient() {
            // voice notes: only Lumen's own pages may use the microphone, and Android asks the user once
            @Override public void onPermissionRequest(PermissionRequest req) {
                runOnUiThread(() -> {
                    String host = req.getOrigin() == null ? "" : String.valueOf(req.getOrigin().getHost());
                    boolean local = host.equals("localhost") || host.equals("127.0.0.1");
                    boolean audioOnly = req.getResources().length == 1
                        && PermissionRequest.RESOURCE_AUDIO_CAPTURE.equals(req.getResources()[0]);
                    if (!local || !audioOnly) { req.deny(); return; }
                    if (checkSelfPermission(android.Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED) {
                        req.grant(req.getResources());
                    } else {
                        if (micReq != null) micReq.deny();
                        micReq = req;
                        requestPermissions(new String[] { android.Manifest.permission.RECORD_AUDIO }, MIC);
                    }
                });
            }
            // lets the platform's "+ PDF" button pick a file from the tablet
            @Override public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> cb, FileChooserParams params) {
                if (fileCb != null) fileCb.onReceiveValue(null);
                fileCb = cb;
                try { startActivityForResult(params.createIntent(), PICK_FILE); }
                catch (ActivityNotFoundException e) { fileCb = null; return false; }
                return true;
            }
        });
        web.setDownloadListener((url, ua, cd, mime, len) -> openExternal(url));
        root.addView(web, new FrameLayout.LayoutParams(-1, -1));

        Button apps = new Button(this);
        appsBtn = apps;
        apps.setText("⊞");
        apps.setTextSize(20);
        apps.setTextColor(Color.parseColor("#E8E9EC"));
        apps.setBackgroundColor(Color.parseColor("#1D2026"));
        apps.setAlpha(0.9f);
        apps.setOnClickListener(v -> showApps(false));
        apps.setOnLongClickListener(v -> { showApps(true); return true; });
        int px = (int) (44 * getResources().getDisplayMetrics().density);
        FrameLayout.LayoutParams lp = new FrameLayout.LayoutParams(px, px, Gravity.TOP | Gravity.END);
        lp.setMargins(0, (int) (6 * getResources().getDisplayMetrics().density), (int) (8 * getResources().getDisplayMetrics().density), 0);
        root.addView(apps, lp);
        setContentView(root);
        NotifyReceiver.ensureChannel(this);
        NotifyReceiver.arm(this);
        registerScreenReporter();
        takeOpenUrl(getIntent());
        openPlatform();
        dm = (android.hardware.display.DisplayManager) getSystemService(DISPLAY_SERVICE);
        dm.registerDisplayListener(new android.hardware.display.DisplayManager.DisplayListener() {
            @Override public void onDisplayAdded(int id) { showBigScreen(); }
            @Override public void onDisplayRemoved(int id) { showBigScreen(); }
            @Override public void onDisplayChanged(int id) { }
        }, handler);
        showBigScreen();
    }

    /** When a TV or projector is connected (cast / wireless display), show the presenter view there. */
    void showBigScreen() {
        android.view.Display[] ds = dm.getDisplays(android.hardware.display.DisplayManager.DISPLAY_CATEGORY_PRESENTATION);
        android.view.Display d = ds.length > 0 ? ds[0] : null;
        if (big != null && (d == null || big.getDisplay().getDisplayId() != d.getDisplayId())) {
            try { big.dismiss(); } catch (Exception ignored) { }
            big = null;
        }
        if (d == null || big != null) return;
        big = new android.app.Presentation(this, d);
        WebView w = new WebView(big.getContext());
        w.getSettings().setJavaScriptEnabled(true);
        w.getSettings().setDomStorageEnabled(true);
        w.setBackgroundColor(Color.WHITE);
        w.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) { return true; }
        });
        w.loadUrl(HOME + "present.html");
        big.setContentView(w);
        try { big.show(); } catch (Exception e) { big = null; }
    }

    String bigScreenName() {
        return big != null ? String.valueOf(big.getDisplay().getName()) : "";
    }

    void immersive(boolean on) {
        android.view.View dv = getWindow().getDecorView();
        dv.setSystemUiVisibility(on ? (android.view.View.SYSTEM_UI_FLAG_FULLSCREEN | android.view.View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                | android.view.View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY | android.view.View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
                | android.view.View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION | android.view.View.SYSTEM_UI_FLAG_LAYOUT_STABLE) : 0);
        appsBtn.setVisibility(on ? android.view.View.GONE : android.view.View.VISIBLE);
    }

    class Client extends WebViewClient {
        @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
            Uri u = r.getUrl();
            String host = u.getHost() == null ? "" : u.getHost();
            if ("phdos".equals(u.getScheme())) {   // phdos://install from the System page
                if ("install".equals(host)) installUpdate();
                return true;
            }
            if (host.equals("localhost") || host.equals("127.0.0.1")) {
                String path = u.getPath() == null ? "" : u.getPath();
                if (path.startsWith("/pdf/")) { openPdf(path.substring(5)); return true; }
                return false;
            }
            openExternal(u.toString());
            return true;
        }
        @Override public void onReceivedError(WebView v, WebResourceRequest r, WebResourceError e) {
            if (!r.isForMainFrame()) return;
            failed = true;
            openPlatform();
        }
        @Override public void onPageStarted(WebView v, String url, android.graphics.Bitmap f) { bridge.url = url; }
        @Override public void onPageFinished(WebView v, String url) {
            bridge.url = url;
            if (url != null && url.startsWith(HOME)) { failed = false; retries = 0; }
        }
    }

    /**
     * Load the platform only once the server answers. The check goes straight to the server, so the
     * page's offline cache can't hide that it is down. If it stays down, start it through Termux.
     */
    void openPlatform() {
        new Thread(() -> {
            boolean up = false;
            try {
                java.net.HttpURLConnection c = (java.net.HttpURLConnection)
                    new java.net.URL(HOME + "api/learn/stats").openConnection();
                c.setConnectTimeout(1500);
                c.setReadTimeout(4000);
                up = c.getResponseCode() == 200;
                c.disconnect();
            } catch (Exception ignored) { }
            final boolean ok = up;
            runOnUiThread(() -> {
                if (ok) {
                    retries = 0;
                    if (pending != null) { String u = pending; pending = null; failed = false; web.loadUrl(u); return; }
                    if (failed || web.getUrl() == null || !web.getUrl().startsWith(HOME)) { failed = false; web.loadUrl(HOME); }
                    return;
                }
                failed = true;
                retries++;
                if (retries == 2 || retries % 20 == 0) runTermux("phd-services", "Starting the platform\u2026");
                String extra = retries > 15
                    ? "<p>Still starting. If this stays, open <b>Termux</b> once from the \u229E menu.</p>"
                    : "<p>Starting the study platform\u2026</p>";
                web.loadDataWithBaseURL(null, "<html><body style='background:#14161a;color:#e8e9ec;font-family:sans-serif;"
                    + "display:flex;align-items:center;justify-content:center;height:90vh;text-align:center'><div>"
                    + "<h1 style='font-weight:600'>Lumen OS</h1>" + extra + "</div></body></html>", "text/html", "utf-8", null);
                handler.postDelayed(this::openPlatform, 3000);
            });
        }).start();
    }

    /** Open Android's installer for the PhD OS build the tablet made (Download/PhD-OS.apk). */
    void installUpdate() {
        Intent i = new Intent(Intent.ACTION_VIEW)
            .setDataAndType(Uri.parse("content://org.phdos.files/install/PhD-OS.apk"), "application/vnd.android.package-archive")
            .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_ACTIVITY_NEW_TASK);
        for (ResolveInfo r : getPackageManager().queryIntentActivities(i, 0))   // skip the "Open with" chooser
            if (r.activityInfo.packageName.contains("packageinstaller")) { i.setPackage(r.activityInfo.packageName); break; }
        try { startActivity(i); Toast.makeText(this, "Tap Install to update Lumen", Toast.LENGTH_LONG).show(); }
        catch (ActivityNotFoundException e) { Toast.makeText(this, "Couldn't open the installer", Toast.LENGTH_LONG).show(); }
    }

    void openPdf(String rel) {
        Uri uri = Uri.parse("content://org.phdos.files/" + rel);
        Intent i = new Intent(Intent.ACTION_VIEW).setDataAndType(uri, "application/pdf")
            .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_ACTIVITY_NEW_TASK);
        if (getPackageManager().getLaunchIntentForPackage("com.adobe.reader") != null) i.setPackage("com.adobe.reader");
        try { startActivity(i); }
        catch (ActivityNotFoundException e) {
            i.setPackage(null);
            try { startActivity(i); }
            catch (ActivityNotFoundException e2) { Toast.makeText(this, "No PDF reader installed", Toast.LENGTH_LONG).show(); }
        }
    }

    /** Run a Termux command in the background (needs allow-external-apps=true in Termux). */
    void runTermux(String cmd, String msg) {
        Intent i = new Intent("com.termux.RUN_COMMAND")
            .setClassName("com.termux", "com.termux.app.RunCommandService")
            .putExtra("com.termux.RUN_COMMAND_PATH", BIN + cmd)
            .putExtra("com.termux.RUN_COMMAND_ARGUMENTS", cmd.equals("phd-sync") ? new String[]{"now"} : new String[0])
            .putExtra("com.termux.RUN_COMMAND_BACKGROUND", true)
            .putExtra("com.termux.RUN_COMMAND_SESSION_ACTION", "0");
        try {
            startForegroundService(i);
            Toast.makeText(this, msg, Toast.LENGTH_SHORT).show();
            if (cmd.equals("phd-services")) handler.postDelayed(this::openPlatform, 6000);
            if (cmd.equals("desktop")) handler.postDelayed(() -> {
                Intent x = getPackageManager().getLaunchIntentForPackage("com.termux.x11");
                if (x != null) startActivity(x.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
            }, 3000);
        } catch (Exception e) {
            Toast.makeText(this, "Couldn't reach Termux: " + e.getMessage(), Toast.LENGTH_LONG).show();
        }
    }

    void openExternal(String url) {
        Intent i = new Intent(Intent.ACTION_VIEW, Uri.parse(url)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        try { startActivity(i); } catch (ActivityNotFoundException e) { Toast.makeText(this, url, Toast.LENGTH_LONG).show(); }
    }

    void showApps(boolean all) {
        PackageManager pm = getPackageManager();
        final List<String> labels = new ArrayList<>();
        final List<Intent> intents = new ArrayList<>();
        if (all) {
            Intent q = new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER);
            java.util.Set<String> hid = LumenBridge.hiddenNow(this);   // distracting apps vanish during a focus session
            for (ResolveInfo ri : LumenBridge.launchables(this)) {
                if (hid.contains(ri.activityInfo.packageName)) continue;
                labels.add(ri.loadLabel(pm).toString());
                intents.add(new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER)
                    .setClassName(ri.activityInfo.packageName, ri.activityInfo.name));
            }
        } else {
            labels.add("↻  Reload the platform");
            intents.add(null);
            for (String[] t : TERMUX_ACTIONS) { labels.add(t[0]); intents.add(new Intent("org.phdos.RUN").putExtra("cmd", t[1]).putExtra("msg", t[2])); }
            for (String[] a : APPS) {
                Intent i = pm.getLaunchIntentForPackage(a[1]);
                if (i != null) { labels.add(a[0]); intents.add(i); }
            }
            labels.add("All apps…");
            intents.add(new Intent("org.phdos.ALL"));
        }
        new AlertDialog.Builder(this, android.R.style.Theme_DeviceDefault_Dialog_Alert)
            .setTitle(all ? "All apps" : "Lumen")
            .setItems(labels.toArray(new String[0]), (d, w) -> {
                Intent i = intents.get(w);
                if (i == null) { web.loadUrl(HOME); return; }
                if ("org.phdos.ALL".equals(i.getAction())) { showApps(true); return; }
                if ("org.phdos.RUN".equals(i.getAction())) { runTermux(i.getStringExtra("cmd"), i.getStringExtra("msg")); return; }
                startActivity(i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
            }).show();
    }

    @Override public void onBackPressed() {
        if (web.canGoBack() && !failed) web.goBack();
    }

    @Override protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        if (takeOpenUrl(intent)) { openPlatform(); return; }
        // Home button while already home: go back to the Today tab.
        if (Intent.ACTION_MAIN.equals(intent.getAction()) && hasWindowFocus()) web.loadUrl(HOME + "#today");
    }

    /** Read the "open_url" extra (from Share to Lumen / notifications); only local platform URLs are accepted. */
    boolean takeOpenUrl(Intent i) {
        String u = i == null ? null : i.getStringExtra("open_url");
        if (u == null || !u.startsWith("http://localhost:8765")) return false;
        i.removeExtra("open_url");
        pending = u;
        return true;
    }

    /** Tell the platform when the screen turns off/on (battery saver). Stays registered for the app's life. */
    void registerScreenReporter() {
        if (screenRx) return;
        screenRx = true;
        IntentFilter f = new IntentFilter(Intent.ACTION_SCREEN_OFF);
        f.addAction(Intent.ACTION_SCREEN_ON);
        getApplicationContext().registerReceiver(new BroadcastReceiver() {
            @Override public void onReceive(Context c, Intent in) {
                final boolean on = Intent.ACTION_SCREEN_ON.equals(in.getAction());
                new Thread(() -> LumenBridge.postState(getApplicationContext(), on)).start();
            }
        }, f);
    }
}
