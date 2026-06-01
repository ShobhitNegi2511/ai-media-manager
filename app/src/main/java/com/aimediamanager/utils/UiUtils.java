package com.aimediamanager.utils;

import android.app.Activity;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.view.View;
import android.widget.Toast;
import com.google.android.material.snackbar.Snackbar;

public class UiUtils {

    public static void showToast(Context ctx, String msg) {
        Toast.makeText(ctx, msg, Toast.LENGTH_SHORT).show();
    }

    public static void showSnackbar(View root, String msg) {
        Snackbar.make(root, msg, Snackbar.LENGTH_LONG).show();
    }

    public static void showSnackbarAction(View root, String msg,
                                          String actionLabel, Runnable action) {
        Snackbar.make(root, msg, Snackbar.LENGTH_LONG)
                .setAction(actionLabel, v -> action.run())
                .show();
    }

    public static void copyToClipboard(Context ctx, String label, String text) {
        ClipboardManager cm = (ClipboardManager) ctx.getSystemService(Context.CLIPBOARD_SERVICE);
        if (cm != null) {
            cm.setPrimaryClip(ClipData.newPlainText(label, text));
            showToast(ctx, "Copied to clipboard ✓");
        }
    }

    public static void setVisible(View v, boolean visible) {
        v.setVisibility(visible ? View.VISIBLE : View.GONE);
    }
}
