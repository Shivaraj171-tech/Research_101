package org.phdos;

import android.Manifest;
import android.app.Activity;
import android.content.ContentResolver;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.database.Cursor;
import android.net.Uri;
import android.os.Bundle;
import android.os.Environment;
import android.provider.OpenableColumns;
import android.widget.Toast;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.URLEncoder;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** "Share to Lumen" / "Open with Lumen": no UI. Text becomes a library reference, PDFs are copied to PhD-papers/Inbox. */
public class ShareActivity extends Activity {
    static final Pattern REF = Pattern.compile(
        "https?://[^\\s<>\"']+|arXiv:\\s*\\d{4}\\.\\d{4,5}(v\\d+)?|\\b\\d{4}\\.\\d{4,5}(v\\d+)?\\b|\\b10\\.\\d{4,9}/[^\\s<>\"']+",
        Pattern.CASE_INSENSITIVE);
    Uri pdfUri;

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        Intent in = getIntent();
        String type = in.getType();
        if (Intent.ACTION_SEND.equals(in.getAction()) && type != null && type.startsWith("text/")) {
            String t = in.getStringExtra(Intent.EXTRA_TEXT);
            if (t == null) t = "";
            t = t.trim();
            Matcher m = REF.matcher(t);
            String ref = m.find() ? m.group().replaceAll("[.,;)\\]]+$", "") : (t.length() > 500 ? t.substring(0, 500) : t);
            if (ref.isEmpty()) { done("Nothing to add"); return; }
            openLumen(MainActivity.HOME + "#library/add?ref=" + enc(ref), "Added to Lumen");
            return;
        }
        Uri u = Intent.ACTION_VIEW.equals(in.getAction()) ? in.getData() : (Uri) in.getParcelableExtra(Intent.EXTRA_STREAM);
        if (u == null) { done("Nothing to add"); return; }
        pdfUri = u;
        if (checkSelfPermission(Manifest.permission.WRITE_EXTERNAL_STORAGE) == PackageManager.PERMISSION_GRANTED)
            copyPdf(true);
        else requestPermissions(new String[] {Manifest.permission.WRITE_EXTERNAL_STORAGE}, 1);
    }

    @Override public void onRequestPermissionsResult(int req, String[] perms, int[] res) {
        copyPdf(res.length > 0 && res[0] == PackageManager.PERMISSION_GRANTED);
    }

    static String enc(String s) { try { return URLEncoder.encode(s, "UTF-8").replace("+", "%20"); } catch (Exception e) { return s; } }

    /** Copy off the UI thread into /sdcard/PhD-papers/Inbox (or the app's own folder if storage was denied). */
    void copyPdf(boolean shared) {
        final ContentResolver cr = getContentResolver();
        final Uri u = pdfUri;
        new Thread(() -> {
            try {
                String name = null;
                try (Cursor c = cr.query(u, new String[] {OpenableColumns.DISPLAY_NAME}, null, null, null)) {
                    if (c != null && c.moveToFirst()) name = c.getString(0);
                } catch (Exception ignored) { }
                if (name == null || name.isEmpty()) name = "shared-" + System.currentTimeMillis() + ".pdf";
                name = name.replaceAll("[^A-Za-z0-9._ -]", "_").replaceAll("^\\.+", "_");
                if (!name.toLowerCase().endsWith(".pdf")) name += ".pdf";
                File dir = shared ? new File(new File(Environment.getExternalStorageDirectory(), "PhD-papers"), "Inbox")
                                  : new File(getExternalFilesDir(null), "Inbox");
                dir.mkdirs();
                File f = new File(dir, name);
                for (int n = 1; f.exists(); n++) f = new File(dir, name.replaceAll("(?i)\\.pdf$", "") + "-" + n + ".pdf");   // never overwrite
                try (InputStream in = cr.openInputStream(u); OutputStream out = new FileOutputStream(f)) {
                    byte[] buf = new byte[65536];
                    int n;
                    while ((n = in.read(buf)) > 0) out.write(buf, 0, n);
                }
                String url = MainActivity.HOME + "#library/add?file=" + enc("Inbox/" + f.getName()) + (shared ? "" : "&dir=appfiles");
                runOnUiThread(() -> openLumen(url, shared ? "Added to Lumen" : "Added to Lumen (app storage, no shared-storage permission)"));
            } catch (Exception e) {
                runOnUiThread(() -> done("Couldn't add the PDF: " + e.getMessage()));
            }
        }).start();
    }

    void openLumen(String url, String msg) {
        startActivity(new Intent(this, MainActivity.class).putExtra("open_url", url)
            .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP));
        done(msg);
    }

    void done(String msg) {
        Toast.makeText(getApplicationContext(), msg, Toast.LENGTH_SHORT).show();
        finish();
    }
}
