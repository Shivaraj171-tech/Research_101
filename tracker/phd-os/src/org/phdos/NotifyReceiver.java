package org.phdos;

import android.app.AlarmManager;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.io.ByteArrayOutputStream;
import org.json.JSONArray;
import org.json.JSONObject;

/** Polls the local platform for notifications every 30 min; also re-arms on boot and ends focus sessions. */
public class NotifyReceiver extends BroadcastReceiver {
    static final String POLL = "org.phdos.NOTIFY", FOCUS_END = "org.phdos.FOCUS_END";
    static final String CHANNEL = "lumen";

    /** Idempotent: the same PendingIntent replaces any earlier alarm. */
    static void arm(Context c) {
        PendingIntent pi = PendingIntent.getBroadcast(c, 76, new Intent(c, NotifyReceiver.class).setAction(POLL),
            PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        long every = 30 * 60 * 1000L;
        ((AlarmManager) c.getSystemService(Context.ALARM_SERVICE))
            .setInexactRepeating(AlarmManager.RTC, System.currentTimeMillis() + every, every, pi);
    }

    static void ensureChannel(Context c) {
        ((NotificationManager) c.getSystemService(Context.NOTIFICATION_SERVICE)).createNotificationChannel(
            new NotificationChannel(CHANNEL, "Lumen", NotificationManager.IMPORTANCE_DEFAULT));
    }

    static void post(Context c, int id, String title, String text, String openUrl) {
        ensureChannel(c);
        Notification.Builder b = new Notification.Builder(c, CHANNEL)
            .setSmallIcon(android.R.drawable.ic_dialog_info).setContentTitle(title).setContentText(text)
            .setStyle(new Notification.BigTextStyle().bigText(text)).setAutoCancel(true);
        if (openUrl != null)
            b.setContentIntent(PendingIntent.getActivity(c, id, new Intent(c, MainActivity.class).putExtra("open_url", openUrl)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP),
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE));
        ((NotificationManager) c.getSystemService(Context.NOTIFICATION_SERVICE)).notify(id, b.build());
    }

    @Override public void onReceive(Context c, Intent i) {
        String a = i.getAction();
        if (Intent.ACTION_BOOT_COMPLETED.equals(a) || Intent.ACTION_MY_PACKAGE_REPLACED.equals(a)) { arm(c); return; }
        if (FOCUS_END.equals(a)) {
            long until = LumenBridge.prefs(c).getLong("focus_until", 0);
            if (until > 0 && until <= System.currentTimeMillis() + 5000) {   // ignore stale/forged alarms
                LumenBridge.endFocus(c);
                post(c, "focus_done".hashCode(), "Focus session done", "Nice work. Time for a break.", MainActivity.HOME);
            }
            return;
        }
        if (!POLL.equals(a)) return;
        final PendingResult pr = goAsync();
        final Context app = c.getApplicationContext();
        new Thread(() -> {
            try { poll(app); } catch (Exception ignored) { } finally { pr.finish(); }
        }).start();
    }

    static void poll(Context c) throws Exception {
        LumenBridge.postState(c, ((android.os.PowerManager) c.getSystemService(Context.POWER_SERVICE)).isInteractive());
        HttpURLConnection h = (HttpURLConnection) new URL(MainActivity.HOME + "api/notify").openConnection();
        h.setConnectTimeout(2000);
        h.setReadTimeout(5000);
        String body;
        try (InputStream in = h.getInputStream()) {
            ByteArrayOutputStream o = new ByteArrayOutputStream();
            byte[] buf = new byte[4096];
            int n;
            while ((n = in.read(buf)) > 0) o.write(buf, 0, n);
            body = o.toString("UTF-8");
        } finally { h.disconnect(); }
        JSONObject j = new JSONObject(body);
        if (j.optBoolean("quiet", false)) return;
        JSONArray items = j.optJSONArray("items");
        if (items == null) return;
        SharedPreferences p = LumenBridge.prefs(c);
        String[] seen = p.getString("posted_ids", "").isEmpty() ? new String[0] : p.getString("posted_ids", "").split("\n");
        java.util.LinkedList<String> ids = new java.util.LinkedList<>(java.util.Arrays.asList(seen));
        for (int k = 0; k < items.length(); k++) {
            JSONObject it = items.getJSONObject(k);
            String id = it.optString("id", "");
            if (id.isEmpty() || id.contains("\n") || ids.contains(id)) continue;
            String url = it.optString("url", "");
            post(c, id.hashCode(), it.optString("title", "Lumen"), it.optString("text", ""),
                "http://localhost:8765" + (url.startsWith("/") ? url : "/" + url));
            ids.add(id);
        }
        while (ids.size() > 200) ids.removeFirst();
        p.edit().putString("posted_ids", android.text.TextUtils.join("\n", ids)).apply();
    }
}
