package org.phdos;

import android.app.AlarmManager;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.os.BatteryManager;
import android.provider.Settings;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import android.webkit.JavascriptInterface;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import org.json.JSONArray;
import org.json.JSONObject;

/** window.LumenOS: native helpers for the local web platform. Every method refuses other origins. */
public class LumenBridge {
    final MainActivity act;
    /** Current page URL, set by the WebViewClient; the bridge only answers the local platform. */
    volatile String url = "";
    TextToSpeech tts;
    boolean ttsReady = false;
    final List<Object[]> pendingSpeech = new ArrayList<>();   // {text, rate} queued until TTS is initialised
    volatile boolean talking = false;
    int speechGen = 0;

    LumenBridge(MainActivity a) { act = a; }

    boolean ok() { String u = url; return u != null && u.startsWith(MainActivity.HOME); }
    static SharedPreferences prefs(Context c) { return c.getSharedPreferences("lumen", Context.MODE_PRIVATE); }

    /** Packages hidden from app lists right now (only while a focus session runs). */
    static Set<String> hiddenNow(Context c) {
        SharedPreferences p = prefs(c);
        if (p.getLong("focus_until", 0) <= System.currentTimeMillis()) return new HashSet<>();
        return new HashSet<>(p.getStringSet("hidden_during_focus", new HashSet<>()));
    }

    /** Launchable apps except Lumen itself, sorted by label. */
    static List<ResolveInfo> launchables(Context c) {
        PackageManager pm = c.getPackageManager();
        List<ResolveInfo> ris = pm.queryIntentActivities(new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER), 0);
        List<ResolveInfo> out = new ArrayList<>();
        for (ResolveInfo ri : ris) if (!ri.activityInfo.packageName.equals(c.getPackageName())) out.add(ri);
        Collections.sort(out, (a, b) -> a.loadLabel(pm).toString().compareToIgnoreCase(b.loadLabel(pm).toString()));
        return out;
    }

    @JavascriptInterface public String version() {
        if (!ok()) return "";
        try { return act.getPackageManager().getPackageInfo(act.getPackageName(), 0).versionName; } catch (Exception e) { return ""; }
    }

    static String batteryJson(Context act) {
        try {
            Intent b = act.registerReceiver(null, new IntentFilter(Intent.ACTION_BATTERY_CHANGED));
            int level = b.getIntExtra(BatteryManager.EXTRA_LEVEL, -1), scale = b.getIntExtra(BatteryManager.EXTRA_SCALE, 100);
            int st = b.getIntExtra(BatteryManager.EXTRA_STATUS, -1);
            int pl = b.getIntExtra(BatteryManager.EXTRA_PLUGGED, 0);
            String plugged = pl == BatteryManager.BATTERY_PLUGGED_AC ? "ac" : pl == BatteryManager.BATTERY_PLUGGED_USB ? "usb"
                : pl == BatteryManager.BATTERY_PLUGGED_WIRELESS ? "wireless" : "none";
            String[] hs = {"unknown", "unknown", "good", "overheat", "dead", "over_voltage", "failure", "cold"};
            int h = b.getIntExtra(BatteryManager.EXTRA_HEALTH, 1);
            return new JSONObject().put("pct", scale > 0 ? level * 100 / scale : level)
                .put("charging", st == BatteryManager.BATTERY_STATUS_CHARGING || st == BatteryManager.BATTERY_STATUS_FULL)
                .put("plugged", plugged).put("tempC", b.getIntExtra(BatteryManager.EXTRA_TEMPERATURE, 0) / 10.0)
                .put("health", h >= 0 && h < hs.length ? hs[h] : "unknown").toString();
        } catch (Exception e) { return "null"; }
    }

    @JavascriptInterface public String battery() { return ok() ? batteryJson(act) : ""; }

    /** POST {"screen":..,"battery":{..}} to the platform (Termux can't read the battery itself). Blocking: call off the UI thread. */
    static void postState(Context c, boolean screen) {
        try {
            java.net.HttpURLConnection h = (java.net.HttpURLConnection) new java.net.URL(MainActivity.HOME + "api/power/state").openConnection();
            h.setConnectTimeout(2000);
            h.setReadTimeout(3000);
            h.setRequestMethod("POST");
            h.setDoOutput(true);
            h.setRequestProperty("Content-Type", "application/json");
            h.setRequestProperty("Origin", "http://localhost:8765");
            h.getOutputStream().write(("{\"screen\":" + screen + ",\"battery\":" + batteryJson(c) + "}").getBytes("UTF-8"));
            h.getResponseCode();
            h.disconnect();
        } catch (Exception ignored) { }
    }

    @JavascriptInterface public String apps() {
        if (!ok()) return "";
        try {
            PackageManager pm = act.getPackageManager();
            Set<String> hid = hiddenNow(act);
            JSONArray a = new JSONArray();
            for (ResolveInfo ri : launchables(act)) {
                JSONObject o = new JSONObject().put("label", ri.loadLabel(pm).toString()).put("pkg", ri.activityInfo.packageName);
                if (hid.contains(ri.activityInfo.packageName)) o.put("hidden", true);
                a.put(o);
            }
            return a.toString();
        } catch (Exception e) { return "[]"; }
    }

    @JavascriptInterface public void launch(String pkg) {
        if (!ok() || pkg == null) return;
        act.runOnUiThread(() -> {
            Intent i = act.getPackageManager().getLaunchIntentForPackage(pkg);
            if (i != null) try { act.startActivity(i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)); } catch (Exception ignored) { }
        });
    }

    /** Open the phone's calendar app with a pre-filled event; the user taps Save there (no permission needed). */
    @JavascriptInterface public void addToCalendar(String title, double startMs, double endMs, boolean allDay, String desc) {
        if (!ok()) return;
        act.runOnUiThread(() -> {
            Intent i = new Intent(Intent.ACTION_INSERT)
                .setData(android.provider.CalendarContract.Events.CONTENT_URI)
                .putExtra(android.provider.CalendarContract.Events.TITLE, title == null ? "" : title)
                .putExtra(android.provider.CalendarContract.Events.DESCRIPTION, desc == null ? "" : desc)
                .putExtra(android.provider.CalendarContract.EXTRA_EVENT_BEGIN_TIME, (long) startMs)
                .putExtra(android.provider.CalendarContract.EXTRA_EVENT_END_TIME, (long) endMs)
                .putExtra(android.provider.CalendarContract.EXTRA_EVENT_ALL_DAY, allDay)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            try { act.startActivity(i); } catch (Exception e) {
                android.widget.Toast.makeText(act, "No calendar app found", android.widget.Toast.LENGTH_SHORT).show();
            }
        });
    }

    // ---- Do not disturb / focus ----
    NotificationManager nm() { return (NotificationManager) act.getSystemService(Context.NOTIFICATION_SERVICE); }

    /** Open Android's screen-casting picker (wireless display / Miracast: smart TVs, projectors, Windows "Connect"). */
    @JavascriptInterface public void openCast() {
        if (!ok()) return;
        act.runOnUiThread(() -> {
            for (String a : new String[]{"android.settings.WIFI_DISPLAY_SETTINGS", "android.settings.CAST_SETTINGS", Settings.ACTION_DISPLAY_SETTINGS}) {
                try { act.startActivity(new Intent(a)); return; } catch (Exception ignored) { }
            }
        });
    }

    /** Name of the TV or projector showing the presenter view, or "" when none is connected. */
    @JavascriptInterface public String bigScreen() { return ok() ? act.bigScreenName() : ""; }

    /** Hide the status and navigation bars (presenting). */
    @JavascriptInterface public void immersive(boolean on) { if (ok()) act.runOnUiThread(() -> act.immersive(on)); }

    @JavascriptInterface public boolean dndAccess() { return ok() && nm().isNotificationPolicyAccessGranted(); }

    @JavascriptInterface public void requestDnd() {
        if (!ok()) return;
        act.runOnUiThread(() -> { try { act.startActivity(new Intent(Settings.ACTION_NOTIFICATION_POLICY_ACCESS_SETTINGS)); } catch (Exception ignored) { } });
    }

    static PendingIntent focusEndPi(Context c) {
        return PendingIntent.getBroadcast(c, 77, new Intent(c, NotifyReceiver.class).setAction(NotifyReceiver.FOCUS_END),
            PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
    }

    /** Restore the interruption filter saved by focusStart and clear the focus flag (also used by the alarm). */
    static void endFocus(Context c) {
        SharedPreferences p = prefs(c);
        NotificationManager n = (NotificationManager) c.getSystemService(Context.NOTIFICATION_SERVICE);
        if (p.getLong("focus_until", 0) > 0 && n.isNotificationPolicyAccessGranted())
            n.setInterruptionFilter(p.getInt("saved_filter", NotificationManager.INTERRUPTION_FILTER_ALL));
        p.edit().remove("focus_until").apply();
        ((AlarmManager) c.getSystemService(Context.ALARM_SERVICE)).cancel(focusEndPi(c));
    }

    @JavascriptInterface public void focusStart(int minutes) {
        if (!ok() || minutes <= 0 || !nm().isNotificationPolicyAccessGranted()) return;
        SharedPreferences p = prefs(act);
        long until = System.currentTimeMillis() + minutes * 60000L;
        SharedPreferences.Editor e = p.edit().putLong("focus_until", until);
        if (p.getLong("focus_until", 0) <= System.currentTimeMillis())   // don't overwrite the saved filter when extending a session
            e.putInt("saved_filter", nm().getCurrentInterruptionFilter());
        e.apply();
        nm().setInterruptionFilter(NotificationManager.INTERRUPTION_FILTER_PRIORITY);
        ((AlarmManager) act.getSystemService(Context.ALARM_SERVICE))
            .setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, until, focusEndPi(act));
    }

    @JavascriptInterface public void focusEnd() { if (ok()) endFocus(act); }

    @JavascriptInterface public void setFocusHidden(String json) {
        if (!ok()) return;
        try {
            JSONArray a = new JSONArray(json);
            Set<String> s = new HashSet<>();
            for (int i = 0; i < a.length(); i++) s.add(a.getString(i));
            prefs(act).edit().putStringSet("hidden_during_focus", s).apply();
        } catch (Exception ignored) { }
    }

    @JavascriptInterface public String getFocusHidden() {
        if (!ok()) return "";
        return new JSONArray(prefs(act).getStringSet("hidden_during_focus", new HashSet<>())).toString();
    }

    // ---- Text to speech ----
    @JavascriptInterface public void speak(String text, float rate) {
        if (!ok() || text == null || text.trim().isEmpty()) return;
        synchronized (pendingSpeech) {
            talking = true;
            if (tts == null) {
                tts = new TextToSpeech(act.getApplicationContext(), status -> {
                    synchronized (pendingSpeech) {
                        if (status != TextToSpeech.SUCCESS) { tts = null; pendingSpeech.clear(); talking = false; return; }
                        tts.setLanguage(Locale.US);
                        tts.setOnUtteranceProgressListener(new UtteranceProgressListener() {
                            @Override public void onStart(String id) { }
                            @Override public void onDone(String id) { finished(id); }
                            @Override public void onError(String id) { finished(id); }
                        });
                        ttsReady = true;
                        for (Object[] p : pendingSpeech) say((String) p[0], (Float) p[1]);
                        pendingSpeech.clear();
                    }
                });
            }
            if (ttsReady) say(text, rate); else { pendingSpeech.clear(); pendingSpeech.add(new Object[] {text, rate}); }
        }
    }

    /** Split into <=3500 char chunks (at whitespace where possible) and queue them; the first one flushes. */
    void say(String text, float rate) {
        tts.setSpeechRate(rate > 0 ? rate : 1f);
        List<String> chunks = new ArrayList<>();
        String t = text.trim();
        while (t.length() > 3500) {
            int cut = Math.max(t.lastIndexOf(". ", 3500), t.lastIndexOf('\n', 3500));
            if (cut < 1500) cut = t.lastIndexOf(' ', 3500);
            if (cut < 1) cut = 3500;
            chunks.add(t.substring(0, cut + 1).trim());
            t = t.substring(cut + 1).trim();
        }
        if (!t.isEmpty()) chunks.add(t);
        int gen = ++speechGen;
        for (int i = 0; i < chunks.size(); i++) {
            String id = (i == chunks.size() - 1 ? "last-" : "part-") + gen;
            tts.speak(chunks.get(i), i == 0 ? TextToSpeech.QUEUE_FLUSH : TextToSpeech.QUEUE_ADD, null, id);
        }
    }

    void finished(String id) {
        if (id == null || !id.equals("last-" + speechGen)) return;   // only the last chunk of the newest request
        talking = false;
        act.runOnUiThread(() -> act.web.evaluateJavascript("window.onLumenSpeechDone && window.onLumenSpeechDone()", null));
    }

    @JavascriptInterface public void stopSpeaking() {
        if (!ok()) return;
        synchronized (pendingSpeech) { pendingSpeech.clear(); talking = false; if (tts != null && ttsReady) tts.stop(); }
    }

    @JavascriptInterface public boolean speaking() { return ok() && talking; }

    void shutdown() { if (tts != null) { tts.shutdown(); tts = null; } }
}
