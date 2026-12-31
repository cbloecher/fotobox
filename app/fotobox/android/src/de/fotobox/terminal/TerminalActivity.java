package de.fotobox.terminal;

import android.app.Activity;
import android.app.ActivityManager;
import android.app.AlertDialog;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.os.Bundle;
import android.os.Handler;
import android.os.SystemClock;
import android.text.InputType;
import android.util.Base64;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.WindowManager;
import android.view.inputmethod.InputMethodManager;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;

import java.net.URI;
import java.net.URISyntaxException;
import java.security.GeneralSecurityException;
import java.security.MessageDigest;
import java.security.SecureRandom;

import javax.crypto.SecretKeyFactory;
import javax.crypto.spec.PBEKeySpec;

public final class TerminalActivity extends Activity {
    private static final String LINK = "terminal_link";
    private static final String PIN_SALT = "kiosk_pin_salt";
    private static final String PIN_HASH = "kiosk_pin_hash";
    private static final int RETRY_MS = 5000;

    private final Handler handler = new Handler();
    private final Runnable retry = this::loadTerminal;
    private SharedPreferences preferences;
    private WebView web;
    private LinearLayout connectionMessage;
    private boolean loadFailed;
    private String terminalLink;
    private int exitTaps;
    private long firstExitTap;
    private boolean pinRequested;

    @Override
    public void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        preferences = getSharedPreferences("fotobox", MODE_PRIVATE);
        terminalLink = preferences.getString(LINK, "");
        if (isTerminalLink(terminalLink)) {
            showTerminal();
        } else {
            showSetup();
        }
    }

    private static boolean isTerminalLink(String value) {
        try {
            URI uri = new URI(value);
            String scheme = uri.getScheme();
            String key = uri.getRawFragment();
            return ("http".equalsIgnoreCase(scheme) || "https".equalsIgnoreCase(scheme))
                    && uri.getHost() != null && uri.getRawUserInfo() == null
                    && uri.getRawQuery() == null && "/kiosk".equals(uri.getRawPath())
                    && key != null && key.matches("[A-Za-z0-9_-]+");
        } catch (URISyntaxException ignored) {
            return false;
        }
    }

    private boolean isGalleryLink(String value) {
        if (value == null) {
            return false;
        }
        try {
            URI gallery = new URI(value);
            URI terminal = new URI(terminalLink);
            String key = gallery.getRawFragment();
            return terminal.getScheme().equalsIgnoreCase(gallery.getScheme())
                    && terminal.getHost().equalsIgnoreCase(gallery.getHost())
                    && effectivePort(terminal) == effectivePort(gallery)
                    && gallery.getRawUserInfo() == null && gallery.getRawQuery() == null
                    && "/gallery".equals(gallery.getRawPath())
                    && key != null && key.matches("[A-Za-z0-9_-]+");
        } catch (URISyntaxException ignored) {
            return false;
        }
    }

    private static int effectivePort(URI uri) {
        if (uri.getPort() != -1) {
            return uri.getPort();
        }
        return "https".equalsIgnoreCase(uri.getScheme()) ? 443 : 80;
    }

    private void showSetup() {
        closeWebView();
        getWindow().getDecorView().setSystemUiVisibility(0);
        LinearLayout form = panel();
        TextView title = new TextView(this);
        title.setText("Fotobox-Terminal");
        title.setTextSize(26);
        form.addView(title);

        TextView instructions = new TextView(this);
        instructions.setText("Verbinde das Tablet mit dem Fotobox-WLAN. Füge dann den vollständigen Terminal-Link aus dem Adminbereich ein.");
        form.addView(instructions);

        EditText link = new EditText(this);
        link.setHint("http://10.42.42.1:8000/kiosk#…");
        link.setText(terminalLink);
        link.setSingleLine(true);
        link.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_URI);
        form.addView(link);

        EditText pin = pinField();
        pin.setHint("Kiosk-PIN (4–8 Ziffern, optional)");
        form.addView(pin);
        TextView pinHelp = new TextView(this);
        pinHelp.setText("Mit PIN: Android-Anheften bestätigen. Zum Verlassen Zurück drücken oder fünfmal oben links tippen. Feld leer lassen für Betrieb ohne Sperre.");
        form.addView(pinHelp);

        Button open = new Button(this);
        open.setText("Terminal öffnen");
        open.setOnClickListener(v -> {
            String entered = link.getText().toString().trim();
            if (!isTerminalLink(entered)) {
                link.setError("Vollständigen Terminal-Link inklusive Schlüssel eingeben.");
                return;
            }
            String enteredPin = pin.getText().toString();
            if (!enteredPin.isEmpty() && !enteredPin.matches("[0-9]{4,8}")) {
                pin.setError("4–8 Ziffern eingeben.");
                return;
            }
            terminalLink = entered;
            SharedPreferences.Editor editor = preferences.edit().putString(LINK, entered);
            if (enteredPin.isEmpty()) {
                editor.remove(PIN_SALT).remove(PIN_HASH);
            } else {
                byte[] salt = new byte[16];
                new SecureRandom().nextBytes(salt);
                editor.putString(PIN_SALT, Base64.encodeToString(salt, Base64.NO_WRAP));
                editor.putString(PIN_HASH, Base64.encodeToString(pinHash(enteredPin, salt), Base64.NO_WRAP));
            }
            editor.apply();
            InputMethodManager keyboard = (InputMethodManager) getSystemService(INPUT_METHOD_SERVICE);
            keyboard.hideSoftInputFromWindow(link.getWindowToken(), 0);
            showTerminal();
        });
        form.addView(open);
        form.setFocusableInTouchMode(true);
        setContentView(form);
        form.requestFocus();
    }

    private LinearLayout panel() {
        LinearLayout panel = new LinearLayout(this);
        int padding = Math.round(24 * getResources().getDisplayMetrics().density);
        panel.setPadding(padding, padding, padding, padding);
        panel.setOrientation(LinearLayout.VERTICAL);
        panel.setGravity(Gravity.CENTER_VERTICAL);
        panel.setBackgroundColor(Color.rgb(19, 38, 48));
        return panel;
    }

    private void showTerminal() {
        FrameLayout root = new FrameLayout(this);
        web = new WebView(this);
        WebSettings settings = web.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setAllowFileAccess(false);
        settings.setAllowContentAccess(false);
        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, String url) {
                return !terminalLink.equals(url) && !isGalleryLink(url);
            }

            @Override
            public void onPageFinished(WebView view, String url) {
                if (view == web && !loadFailed) {
                    connectionMessage.setVisibility(View.GONE);
                }
            }

            @Override
            public void onReceivedError(WebView view, int code, String description, String url) {
                if (view == web) {
                    loadFailed = true;
                    connectionMessage.setVisibility(View.VISIBLE);
                    handler.removeCallbacks(retry);
                    handler.postDelayed(retry, RETRY_MS);
                }
            }
        });
        root.addView(web, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));

        connectionMessage = panel();
        TextView waiting = new TextView(this);
        waiting.setText("Fotobox wird gesucht. Prüfe die WLAN-Verbindung.");
        connectionMessage.addView(waiting);

        Button change = new Button(this);
        change.setText("Terminal-Link ändern");
        change.setOnClickListener(v -> {
            if (hasPin()) {
                showExitDialog();
            } else {
                showSetup();
            }
        });
        connectionMessage.addView(change);
        root.addView(connectionMessage, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        if (hasPin()) {
            View exit = new View(this);
            exit.setContentDescription("Kiosk-Verwaltung. Fünfmal tippen.");
            exit.setOnClickListener(v -> countExitTap());
            float density = getResources().getDisplayMetrics().density;
            root.addView(exit, new FrameLayout.LayoutParams(
                    Math.round(88 * density), Math.round(40 * density), Gravity.TOP | Gravity.START));
        }
        setContentView(root);
        exitTaps = 0;
        pinRequested = false;
        enterFullscreen();
        loadTerminal();
        root.post(this::pinWhenFocused);
    }

    private void loadTerminal() {
        if (web != null) {
            loadFailed = false;
            web.loadUrl(terminalLink);
        }
    }

    private void enterFullscreen() {
        getWindow().getDecorView().setSystemUiVisibility(
                View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY | View.SYSTEM_UI_FLAG_FULLSCREEN
                        | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                        | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
    }

    @Override
    public void onWindowFocusChanged(boolean focused) {
        super.onWindowFocusChanged(focused);
        if (focused && web != null) {
            enterFullscreen();
            pinWhenFocused();
        }
    }

    private void pinWhenFocused() {
        if (web != null && hasWindowFocus() && hasPin() && !pinRequested) {
            pinRequested = true;
            if (!isPinned()) {
                startLockTask();
            }
        }
    }

    @Override
    public void onBackPressed() {
        if (web == null) {
            super.onBackPressed();
        } else if (isGalleryLink(web.getUrl())) {
            loadTerminal();
        } else if (hasPin()) {
            showExitDialog();
        } else {
            showSetup();
        }
    }

    private boolean hasPin() {
        return preferences.contains(PIN_HASH);
    }

    private boolean isPinned() {
        ActivityManager manager = (ActivityManager) getSystemService(ACTIVITY_SERVICE);
        return manager.isInLockTaskMode();
    }

    private EditText pinField() {
        EditText pin = new EditText(this);
        pin.setSingleLine(true);
        pin.setInputType(InputType.TYPE_CLASS_NUMBER | InputType.TYPE_NUMBER_VARIATION_PASSWORD);
        return pin;
    }

    private static byte[] pinHash(String pin, byte[] salt) {
        PBEKeySpec spec = new PBEKeySpec(pin.toCharArray(), salt, 30000, 256);
        try {
            return SecretKeyFactory.getInstance("PBKDF2WithHmacSHA1").generateSecret(spec).getEncoded();
        } catch (GeneralSecurityException ex) {
            throw new IllegalStateException("PIN konnte nicht verarbeitet werden.", ex);
        } finally {
            spec.clearPassword();
        }
    }

    private void countExitTap() {
        long now = SystemClock.elapsedRealtime();
        if (exitTaps == 0 || now - firstExitTap > 3000) {
            firstExitTap = now;
            exitTaps = 0;
        }
        if (++exitTaps == 5) {
            exitTaps = 0;
            showExitDialog();
        }
    }

    private void showExitDialog() {
        EditText pin = pinField();
        pin.setHint("Kiosk-PIN");
        AlertDialog dialog = new AlertDialog.Builder(this)
                .setTitle("Kiosk verlassen")
                .setView(pin)
                .setNegativeButton("Abbrechen", null)
                .setPositiveButton("Entsperren", null)
                .create();
        dialog.show();
        dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(v -> {
            byte[] salt = Base64.decode(preferences.getString(PIN_SALT, ""), Base64.NO_WRAP);
            byte[] hash = Base64.decode(preferences.getString(PIN_HASH, ""), Base64.NO_WRAP);
            String entered = pin.getText().toString();
            if (!entered.matches("[0-9]{4,8}") || !MessageDigest.isEqual(hash, pinHash(entered, salt))) {
                pin.setError("PIN stimmt nicht.");
                return;
            }
            if (isPinned()) {
                try {
                    stopLockTask();
                } catch (IllegalStateException | SecurityException ex) {
                    Toast.makeText(this, "Bitte zuerst die Android-Anheftung lösen.", Toast.LENGTH_LONG).show();
                    return;
                }
            }
            dialog.dismiss();
            showSetup();
        });
    }

    private void closeWebView() {
        handler.removeCallbacks(retry);
        if (web != null) {
            WebView closing = web;
            web = null;
            closing.stopLoading();
            ((ViewGroup) closing.getParent()).removeView(closing);
            closing.destroy();
        }
    }

    @Override
    protected void onDestroy() {
        closeWebView();
        super.onDestroy();
    }
}
