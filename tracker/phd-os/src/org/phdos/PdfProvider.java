package org.phdos;

import android.content.ContentProvider;
import android.content.ContentValues;
import android.database.Cursor;
import android.database.MatrixCursor;
import android.net.Uri;
import android.os.Environment;
import android.os.ParcelFileDescriptor;
import android.provider.OpenableColumns;
import java.io.File;
import java.io.FileNotFoundException;
import java.io.IOException;

/** Read-only access to PDFs under /sdcard/PhD-papers (and the PhD OS update), so other apps can open them. */
public class PdfProvider extends ContentProvider {
    static File root() { return new File(Environment.getExternalStorageDirectory(), "PhD-papers"); }

    /** The app update that phd-os-build writes. */
    static File update() { return new File(Environment.getExternalStorageDirectory(), "Download/PhD-OS.apk"); }
    static boolean isUpdate(Uri uri) { return "/install/PhD-OS.apk".equals(uri.getPath()); }

    static File fileFor(Uri uri) throws FileNotFoundException {
        if (isUpdate(uri)) {
            if (!update().isFile()) throw new FileNotFoundException("no update built");
            return update();
        }
        try {
            File base = root().getCanonicalFile();
            File f = new File(base, uri.getPath()).getCanonicalFile();
            if (!f.getPath().startsWith(base.getPath() + File.separator) || !f.isFile())
                throw new FileNotFoundException(uri.toString());
            return f;
        } catch (IOException e) { throw new FileNotFoundException(e.getMessage()); }
    }

    @Override public boolean onCreate() { return true; }
    @Override public String getType(Uri uri) {
        return isUpdate(uri) ? "application/vnd.android.package-archive" : "application/pdf";
    }

    @Override public ParcelFileDescriptor openFile(Uri uri, String mode) throws FileNotFoundException {
        return ParcelFileDescriptor.open(fileFor(uri), ParcelFileDescriptor.MODE_READ_ONLY);
    }

    @Override public Cursor query(Uri uri, String[] p, String s, String[] a, String o) {
        try {
            File f = fileFor(uri);
            MatrixCursor c = new MatrixCursor(new String[]{OpenableColumns.DISPLAY_NAME, OpenableColumns.SIZE});
            c.addRow(new Object[]{f.getName(), f.length()});
            return c;
        } catch (FileNotFoundException e) { return null; }
    }
    @Override public Uri insert(Uri uri, ContentValues v) { return null; }
    @Override public int delete(Uri uri, String s, String[] a) { return 0; }
    @Override public int update(Uri uri, ContentValues v, String s, String[] a) { return 0; }
}
