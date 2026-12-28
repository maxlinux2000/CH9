package org.ch9.monitor;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.pm.ServiceInfo;
import android.os.Build;
import android.os.IBinder;
import android.os.PowerManager;
import android.os.SystemClock;
import android.util.Log;
import com.chaquo.python.PyObject;
import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;
import java.io.File;

/** Mantiene CH9 escuchando con la pantalla apagada o en otra app. Mientras funciona hay un aviso fijo. */
public final class Servicio extends Service {
    private static final int FIJO = 1, TOCA = 2;
    /** Dirección de la web de CH9 cuando está lista. */
    static volatile String direccion = "";
    static volatile boolean vivo, fallo;

    private PowerManager.WakeLock despierto;
    private Puente puente;
    private Thread motor;

    /** Solo desde la pantalla: Android no deja usar el micrófono a un servicio que arranca en segundo plano. */
    static void enciende(Context c) {
        fallo = false;
        Intent i = new Intent(c, Servicio.class);
        if (Build.VERSION.SDK_INT >= 26) c.startForegroundService(i); else c.startService(i);
    }

    // ---------------------------------------------------------------- avisos del teléfono
    private static Notification aviso(Context c, String canal, int texto, boolean fijo) {
        NotificationManager g = c.getSystemService(NotificationManager.class);
        if (Build.VERSION.SDK_INT >= 26) {
            NotificationChannel n = new NotificationChannel(canal, c.getString(R.string.app), fijo ? NotificationManager.IMPORTANCE_LOW : NotificationManager.IMPORTANCE_DEFAULT);
            n.setSound(null, null);                 // un sonido saldría por la radio
            n.enableVibration(!fijo);
            g.createNotificationChannel(n);
        }
        Notification.Builder b = Build.VERSION.SDK_INT >= 26 ? new Notification.Builder(c, canal) : new Notification.Builder(c);
        return b.setSmallIcon(R.drawable.aviso).setContentTitle(c.getString(R.string.app)).setContentText(c.getString(texto)).setOngoing(fijo)
                .setContentIntent(PendingIntent.getActivity(c, 0, new Intent(c, Principal.class), PendingIntent.FLAG_IMMUTABLE)).setAutoCancel(!fijo).build();
    }

    static void toca(Context c) { c.getSystemService(NotificationManager.class).notify(TOCA, aviso(c, "toca", R.string.toca, false)); }

    // ---------------------------------------------------------------- vida
    @Override
    public int onStartCommand(Intent i, int marcas, int id) {
        try {
            Notification n = aviso(this, "fijo", R.string.escuchando, true);
            if (Build.VERSION.SDK_INT >= 30) startForeground(FIJO, n, ServiceInfo.FOREGROUND_SERVICE_TYPE_MICROPHONE);
            else startForeground(FIJO, n);
        } catch (RuntimeException e) {
            Log.e(Puente.LOG, "no se puede escuchar en segundo plano", e);
            fallo = true;
            stopSelf();
            return START_NOT_STICKY;
        }
        getSystemService(NotificationManager.class).cancel(TOCA);
        if (motor == null) {
            despierto = ((PowerManager) getSystemService(POWER_SERVICE)).newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "CH9:radio");
            despierto.acquire();
            vivo = true;
            puente = new Puente(this);
            motor = new Thread(this::corre, "ch9");
            motor.start();
        }
        return START_NOT_STICKY;
    }

    private static synchronized PyObject python(Context c) {
        if (!Python.isStarted()) Python.start(new AndroidPlatform(c.getApplicationContext()));
        return Python.getInstance().getModule("ch9.android");
    }

    private void corre() {
        try {
            PyObject m = python(this);
            Thread mira = new Thread(() -> {
                while (vivo) {
                    try { direccion = m.callAttr("direccion").toString(); } catch (RuntimeException e) { Log.w(Puente.LOG, "dirección", e); }
                    SystemClock.sleep(500);
                }
            }, "mira");
            mira.setDaemon(true);
            mira.start();
            // El núcleo de Delta Chat es un programa aparte. Android solo deja ejecutarlo desde la carpeta de bibliotecas.
            String deltachat = new File(getApplicationInfo().nativeLibraryDir, "libdeltachat-rpc-server.so").getPath();
            int fin = m.callAttr("arrancar", new File(getFilesDir(), "CH9").getPath(), getCacheDir().getPath(), deltachat, puente).toInt();
            fallo = fin != 0;
        } catch (RuntimeException e) {              // incluye PyException
            Log.e(Puente.LOG, "CH9 se ha parado", e);
            fallo = true;
        }
        direccion = "";
        vivo = false;
        stopSelf();
    }

    @Override
    public void onDestroy() {
        if (vivo) new Thread(() -> { try { python(this).callAttr("apagar"); } catch (RuntimeException e) { Log.e(Puente.LOG, "apagar", e); } }).start();
        else if (puente != null) puente.acaba();
        if (despierto != null) despierto.release();
        super.onDestroy();
    }

    @Override public IBinder onBind(Intent i) { return null; }
}
