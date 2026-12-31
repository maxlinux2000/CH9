package org.ch9.monitor;

import android.Manifest;
import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Insets;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.provider.Settings;
import android.util.Log;
import android.view.Gravity;
import android.view.InputDevice;
import android.view.KeyEvent;
import android.view.View;
import android.view.WindowInsets;
import android.webkit.ConsoleMessage;
import android.webkit.JavascriptInterface;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;
import java.io.File;
import java.io.FileInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.util.ArrayList;
import java.util.List;

/** La pantalla: la misma web que en el ordenador, servida por el motor de CH9 dentro del propio teléfono. */
public final class Principal extends Activity {
    private static final int PERMISOS = 1, FICHERO = 2, GUARDA = 3;
    private final Handler reloj = new Handler(Looper.getMainLooper());
    private WebView web;
    private TextView texto;
    private String cargada = "", porGuardar = "";
    private ValueCallback<Uri[]> espera;
    private boolean encendido, pedido;

    @Override
    @SuppressLint({"SetJavaScriptEnabled", "AddJavascriptInterface"})
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        texto = new TextView(this);
        texto.setGravity(Gravity.CENTER);
        texto.setTextSize(18);
        texto.setPadding(48, 48, 48, 48);
        texto.setTextColor(getColor(R.color.texto));
        texto.setOnClickListener(v -> { pedido = false; empieza(); });
        web = new WebView(this);
        web.setVisibility(View.GONE);
        web.getSettings().setJavaScriptEnabled(true);
        web.getSettings().setDomStorageEnabled(true);
        web.getSettings().setAllowFileAccess(false);
        web.setOverScrollMode(View.OVER_SCROLL_NEVER);
        web.addJavascriptInterface(new App(), "App");
        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                if ("127.0.0.1".equals(r.getUrl().getHost())) return false;
                if ("https".equals(r.getUrl().getScheme())) abre(new Intent(Intent.ACTION_VIEW, r.getUrl()));      // en el navegador
                return true;
            }
        });
        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onConsoleMessage(ConsoleMessage m) {
                Log.println(m.messageLevel() == ConsoleMessage.MessageLevel.ERROR ? Log.ERROR : Log.INFO, Puente.LOG, "página: " + m.message() + " (" + m.sourceId().replaceAll("clave=[^&]*", "clave=…") + ":" + m.lineNumber() + ")");
                return true;
            }

            /** Elegir el .zip de una copia o la imagen de fondo. */
            @Override
            public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> r, FileChooserParams p) {
                if (espera != null) espera.onReceiveValue(null);
                espera = r;
                String[] q = p.getAcceptTypes();
                Intent i = new Intent(Intent.ACTION_GET_CONTENT).addCategory(Intent.CATEGORY_OPENABLE).setType(q != null && q.length > 0 && q[0].startsWith("image") ? "image/*" : "*/*");
                try { startActivityForResult(i, FICHERO); } catch (ActivityNotFoundException e) { espera = null; r.onReceiveValue(null); }
                return true;
            }
        });
        web.setDownloadListener((url, agente, disposicion, tipo, largo) -> {
            porGuardar = Uri.parse(url).getLastPathSegment();
            abre(new Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("application/zip").putExtra(Intent.EXTRA_TITLE, porGuardar), GUARDA);
        });
        View arriba = new View(this), abajo = new View(this);
        LinearLayout raiz = new LinearLayout(this);
        raiz.setOrientation(LinearLayout.VERTICAL);
        raiz.setBackgroundColor(getColor(R.color.fondo));
        raiz.addView(arriba, new LinearLayout.LayoutParams(-1, 0));
        raiz.addView(texto, new LinearLayout.LayoutParams(-1, 0, 1));
        raiz.addView(web, new LinearLayout.LayoutParams(-1, 0, 1));
        raiz.addView(abajo, new LinearLayout.LayoutParams(-1, 0));
        if (Build.VERSION.SDK_INT >= 30) {
            getWindow().setDecorFitsSystemWindows(false);
            raiz.setOnApplyWindowInsetsListener((v, i) -> {
                Insets s = i.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout()), t = i.getInsets(WindowInsets.Type.ime());
                arriba.getLayoutParams().height = s.top;
                abajo.getLayoutParams().height = Math.max(s.bottom, t.bottom);
                raiz.setPadding(s.left, 0, s.right, 0);
                raiz.requestLayout();
                return WindowInsets.CONSUMED;
            });
        }
        setContentView(raiz);
        setVolumeControlStream(android.media.AudioManager.STREAM_MUSIC);
    }

    @Override protected void onResume() { super.onResume(); web.onResume(); empieza(); reloj.post(this::mira); }
    @Override protected void onPause() { super.onPause(); web.onPause(); reloj.removeCallbacksAndMessages(null); }
    @Override protected void onDestroy() { web.destroy(); super.onDestroy(); }

    // ---------------------------------------------------------------- teclas del cable
    static volatile int fantasmas;                  // pulsaciones que ha «dado» el cable, para enseñarlas en el panel

    /** Unos cascos llevan botones en el mismo hilo del micrófono, y la señal del walkie puede parecer una pulsación.
     *  Las que vienen del cable o del USB no se atienden; las teclas del propio móvil, sí. */
    @Override
    public boolean dispatchKeyEvent(KeyEvent e) {
        switch (e.getKeyCode()) {
            case KeyEvent.KEYCODE_VOLUME_UP: case KeyEvent.KEYCODE_VOLUME_DOWN: case KeyEvent.KEYCODE_VOLUME_MUTE:
            case KeyEvent.KEYCODE_HEADSETHOOK: case KeyEvent.KEYCODE_MEDIA_PLAY_PAUSE:
                InputDevice d = e.getDevice();
                if (d == null || !delCable(d)) break;
                if (e.getAction() == KeyEvent.ACTION_DOWN && e.getRepeatCount() == 0) {
                    fantasmas++;
                    Log.w(Puente.LOG, "tecla " + e.getKeyCode() + " del cable, sin atender: " + d.getName());
                }
                return true;
            default:
        }
        return super.dispatchKeyEvent(e);
    }

    private static boolean delCable(InputDevice d) {
        if (Build.VERSION.SDK_INT >= 29 && d.isExternal()) return true;
        String n = String.valueOf(d.getName()).toLowerCase(java.util.Locale.ROOT);
        return n.contains("headset") || n.contains("jack") || n.contains("usb");
    }

    // ---------------------------------------------------------------- arrancar
    private boolean tiene(String p) { return checkSelfPermission(p) == PackageManager.PERMISSION_GRANTED; }

    private void empieza() {
        if (tiene(Manifest.permission.RECORD_AUDIO)) {
            if (!Servicio.vivo) { Servicio.enciende(this); encendido = true; texto.setText(R.string.arrancando); }
            return;
        }
        texto.setText(R.string.permiso);
        if (pedido) return;
        pedido = true;
        List<String> p = new ArrayList<>();
        p.add(Manifest.permission.RECORD_AUDIO);
        if (Build.VERSION.SDK_INT >= 33) p.add(Manifest.permission.POST_NOTIFICATIONS);
        requestPermissions(p.toArray(new String[0]), PERMISOS);
    }

    @Override
    public void onRequestPermissionsResult(int q, String[] p, int[] r) {
        if (tiene(Manifest.permission.RECORD_AUDIO)) return;            // onResume, que llega después, lo enciende
        if (!shouldShowRequestPermissionRationale(Manifest.permission.RECORD_AUDIO))      // Android ya no deja preguntar: a los ajustes
            texto.setOnClickListener(v -> abre(new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.parse("package:" + getPackageName()))));
    }

    /** Enseña la web en cuanto está lista, y cierra la pantalla si CH9 se apaga desde ella. */
    private void mira() {
        String d = Servicio.direccion;
        if (!d.isEmpty() && !d.equals(cargada)) { cargada = d; web.loadUrl(d); }
        if (!d.isEmpty()) { texto.setVisibility(View.GONE); web.setVisibility(View.VISIBLE); }
        else if (encendido && Servicio.fallo) { web.setVisibility(View.GONE); texto.setVisibility(View.VISIBLE); texto.setText(R.string.fallo); }
        else if (!cargada.isEmpty() && !Servicio.vivo) { finishAndRemoveTask(); return; }
        reloj.postDelayed(this::mira, 400);
    }

    @Override
    public void onBackPressed() {
        if (web.canGoBack()) { web.goBack(); return; }                   // desde el registro de hoy
        web.evaluateJavascript("(()=>{const d=document.querySelector('dialog[open]');if(d){d.close();return 1}if(document.body.classList.contains('en-chat')){document.querySelector('#volver').click();return 1}"
                + "const c=document.querySelector('#vista-panel');if(c&&!c.hidden){document.querySelector('#cerrar-panel').click();return 1}return 0})()", r -> { if (!"1".equals(r)) moveTaskToBack(true); });
    }

    // ---------------------------------------------------------------- ficheros
    private void abre(Intent i) { abre(i, -1); }
    private void abre(Intent i, int para) {
        try { startActivityForResult(i, para); } catch (ActivityNotFoundException | SecurityException e) { Toast.makeText(this, R.string.nopuedo, Toast.LENGTH_LONG).show(); }
    }

    @Override
    protected void onActivityResult(int q, int r, Intent i) {
        Uri u = r == RESULT_OK && i != null ? i.getData() : null;
        if (q == FICHERO && espera != null) {
            espera.onReceiveValue(u == null ? null : new Uri[] {u});
            espera = null;
        } else if (q == GUARDA && u != null) {
            File f = new File(getFilesDir(), "CH9/exportado/" + new File(porGuardar).getName());
            new Thread(() -> {
                boolean bien = false;
                try (InputStream e = new FileInputStream(f); OutputStream s = getContentResolver().openOutputStream(u)) {
                    byte[] x = new byte[1 << 16];
                    for (int n; (n = e.read(x)) > 0; ) s.write(x, 0, n);
                    bien = true;
                } catch (IOException | RuntimeException e) { Log.e(Puente.LOG, "no se guarda la copia", e); }
                int t = bien ? R.string.guardado : R.string.nopuedo;
                runOnUiThread(() -> Toast.makeText(this, t, Toast.LENGTH_LONG).show());
            }).start();
        }
    }

    // ---------------------------------------------------------------- lo que la web pide al teléfono
    private final class App {
        @JavascriptInterface public boolean arranque() { return CH9.app().arranque(); }

        @JavascriptInterface public void ponArranque(boolean si) {
            CH9.app().arranque(si);
            if (si && Build.VERSION.SDK_INT >= 29 && !Settings.canDrawOverlays(Principal.this))
                runOnUiThread(() -> abre(new Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, Uri.parse("package:" + getPackageName()))));
        }

        @SuppressLint("BatteryLife")
        @JavascriptInterface public void bateria() {
            runOnUiThread(() -> abre(new Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS, Uri.parse("package:" + getPackageName()))));
        }

        @JavascriptInterface public void voces() { runOnUiThread(() -> abre(new Intent("com.android.settings.TTS_SETTINGS"))); }
    }
}
