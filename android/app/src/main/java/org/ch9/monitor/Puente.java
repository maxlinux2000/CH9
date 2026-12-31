package org.ch9.monitor;

import android.annotation.SuppressLint;
import android.content.Context;
import android.media.AudioAttributes;
import android.media.AudioDeviceCallback;
import android.media.AudioDeviceInfo;
import android.media.AudioFormat;
import android.media.AudioManager;
import android.media.AudioRecord;
import android.media.AudioTrack;
import android.media.MediaRecorder;
import android.os.SystemClock;
import android.util.Log;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/**
 * Lo que el motor de CH9 (Python) le pide al teléfono. Lo llama ch9/android.py: si cambia un método aquí, cambia allí.
 * El audio por cable sigue a AudioRadio.java de RadioChat para Android (GPL-3.0): el VOX del walkie hace de PTT.
 */
public final class Puente {
    static final String LOG = "CH9";
    private static final int FS = 48000, TROZO = FS * 30 / 1000;        // 30 ms, los bloques que espera audio.py
    // de cable, por orden de preferencia. Las de línea: hay móviles que toman por tal un cable que no parece unos cascos
    private static final int[] CABLES = {AudioDeviceInfo.TYPE_USB_HEADSET, AudioDeviceInfo.TYPE_USB_DEVICE, AudioDeviceInfo.TYPE_WIRED_HEADSET, AudioDeviceInfo.TYPE_WIRED_HEADPHONES,
            AudioDeviceInfo.TYPE_LINE_ANALOG, AudioDeviceInfo.TYPE_AUX_LINE};

    private final AudioManager gestor;
    private final Voces voces;
    private final Oido oido = new Oido();
    private AudioRecord grabador;                   // solo lo toca el hilo de escucha
    private volatile boolean cambio, sonando, corta;
    private volatile String fallo = "", oye = "";      // oye: por dónde entra el sonido de verdad
    private int leidos;
    private volatile int frecuencia;

    Puente(Context c) {
        voces = new Voces(c);
        gestor = (AudioManager) c.getSystemService(Context.AUDIO_SERVICE);
        gestor.registerAudioDeviceCallback(new AudioDeviceCallback() {
            @Override public void onAudioDevicesAdded(AudioDeviceInfo[] v) { cambio = true; }
            @Override public void onAudioDevicesRemoved(AudioDeviceInfo[] v) { cambio = true; }
        }, new android.os.Handler(android.os.Looper.getMainLooper()));
    }

    // ---------------------------------------------------------------- recepción
    @SuppressLint("MissingPermission")               // el servicio no arranca sin el permiso
    public boolean abre(String guardado) {
        cierra();
        cambio = false;
        try {
            boolean crudo = "true".equals(gestor.getProperty(AudioManager.PROPERTY_SUPPORT_AUDIO_SOURCE_UNPROCESSED));
            int fuente = crudo ? MediaRecorder.AudioSource.UNPROCESSED : MediaRecorder.AudioSource.VOICE_RECOGNITION;      // sin quitarruidos
            int minimo = AudioRecord.getMinBufferSize(FS, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT);
            AudioRecord r = new AudioRecord(fuente, FS, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT, Math.max(minimo, FS * 2));
            if (r.getState() != AudioRecord.STATE_INITIALIZED) { r.release(); return false; }
            AudioDeviceInfo d = elige(AudioManager.GET_DEVICES_INPUTS, guardado);
            if (d != null) r.setPreferredDevice(d);
            r.startRecording();
            if (r.getRecordingState() != AudioRecord.RECORDSTATE_RECORDING) { r.release(); return false; }
            grabador = r;
            leidos = 0;
            return true;
        } catch (RuntimeException e) {
            Log.e(LOG, "no se abre la entrada", e);
            return false;
        }
    }

    /** 30 ms de audio, o null si hay que volver a abrir. */
    public byte[] lee() {
        AudioRecord r = grabador;
        if (r == null || cambio) return null;
        byte[] x = new byte[TROZO * 2];
        for (int n = 0; n < x.length; ) {
            int k = r.read(x, n, x.length - n);
            if (k <= 0) return null;
            n += k;
        }
        if (leidos++ % 33 == 3) {                   // una vez por segundo
            AudioDeviceInfo d = r.getRoutedDevice();
            oye = d == null ? "" : clave(d).isEmpty() ? nombre(d) : clave(d);
        }
        return x;
    }

    public void cierra() {
        if (grabador != null) grabador.release();
        grabador = null;
        oye = "";
    }

    // ---------------------------------------------------------------- transmisión
    /** Empieza a sonar hacia el walkie y vuelve enseguida: ver sonando(), calla() y fallo(). */
    public void suena(byte[] pcm, int fs, String guardado, int volumen) {
        sonando = true;
        corta = false;
        fallo = "";
        new Thread(() -> {
            try {
                AudioDeviceInfo d = elige(AudioManager.GET_DEVICES_OUTPUTS, guardado);
                // Sin cable no se emite: sonaría por el altavoz y parecería que la radio no funciona.
                if (d == null) fallo = "sin_cable";
                else if (d.getType() == AudioDeviceInfo.TYPE_BUILTIN_SPEAKER) {
                    int antes = gestor.getStreamVolume(AudioManager.STREAM_MUSIC);
                    try { if (!toca(pcm, fs, d, volumen)) fallo = "otra_salida"; }
                    finally { gestor.setStreamVolume(AudioManager.STREAM_MUSIC, antes, 0); }
                } else if (!toca(pcm, fs, d, volumen)) fallo = "otra_salida";      // el volumen del cable se queda puesto: sin subidas y bajadas
            } catch (RuntimeException e) {
                Log.e(LOG, "fallo al transmitir", e);
                fallo = String.valueOf(e.getMessage());
            } finally { sonando = false; }
        }, "transmite").start();
    }

    public boolean sonando() { return sonando; }
    public void calla() { corta = true; }
    public String fallo() { return fallo; }

    /** Reproduce hasta el final o hasta calla(). false, y sin sonar, si Android no lo saca por el dispositivo pedido. */
    private boolean toca(byte[] pcm, int fs, AudioDeviceInfo d, int volumen) {
        int minimo = AudioTrack.getMinBufferSize(fs, AudioFormat.CHANNEL_OUT_MONO, AudioFormat.ENCODING_PCM_16BIT);
        AudioTrack p = new AudioTrack.Builder()
                .setAudioAttributes(new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA).setContentType(AudioAttributes.CONTENT_TYPE_MUSIC).build())
                .setAudioFormat(new AudioFormat.Builder().setEncoding(AudioFormat.ENCODING_PCM_16BIT).setSampleRate(fs).setChannelMask(AudioFormat.CHANNEL_OUT_MONO).build())
                .setBufferSizeInBytes(Math.max(minimo, fs / 2)).setTransferMode(AudioTrack.MODE_STREAM).build();
        try {
            p.setPreferredDevice(d);
            p.play();
            // silencio primero: así se sabe por dónde sale antes de que suene nada
            byte[] nada = new byte[fs / 10 * 2];
            for (int i = 0; i < 4; i++) p.write(nada, 0, nada.length);
            AudioDeviceInfo sale = p.getRoutedDevice();
            if (sale == null || !mismo(sale, d)) {
                Log.e(LOG, "se pidió la salida " + nombre(d) + " y Android usa " + (sale == null ? "ninguna" : nombre(sale)));
                return false;
            }
            int puesto = volumen > 0 ? ponVolumen(volumen, -1) : -1;
            int paso = fs / 25 * 2;                 // 40 ms
            for (int i = 0, n = 0; i < pcm.length && !corta; i += paso) {
                if (puesto >= 0 && ++n % 10 == 0) puesto = ponVolumen(volumen, puesto);      // algo lo ha movido a media emisión
                int k = p.write(pcm, i, Math.min(paso, pcm.length - i));
                if (k < 0) throw new IllegalStateException("AudioTrack " + k);
            }
            if (corta) { p.pause(); p.flush(); return true; }
            // silencio para que la última sílaba salga de la tarjeta antes de parar
            byte[] cola = new byte[fs / 5 * 2];
            p.write(cola, 0, cola.length);
            long fin = SystemClock.elapsedRealtime() + 1500, total = pcm.length / 2 + fs / 10 * 4;
            while (!corta && (p.getPlaybackHeadPosition() & 0xffffffffL) < total && SystemClock.elapsedRealtime() < fin) SystemClock.sleep(10);
            p.stop();
            return true;
        } finally {
            p.release();
        }
    }

    /** Solo lo toca si hace falta. Devuelve el que queda: Android puede no dejar subirlo tanto, y entonces no se insiste. */
    private int ponVolumen(int tanto, int puesto) {
        int hay = gestor.getStreamVolume(AudioManager.STREAM_MUSIC);
        if (hay == puesto) return hay;
        int quiero = Math.max(1, Math.round(gestor.getStreamMaxVolume(AudioManager.STREAM_MUSIC) * tanto / 100f));
        if (hay == quiero) return hay;
        gestor.setStreamVolume(AudioManager.STREAM_MUSIC, quiero, 0);
        return gestor.getStreamVolume(AudioManager.STREAM_MUSIC);
    }

    /** Escuchar una grabación en el teléfono. Con el cable puesto tiene que salir por el altavoz, nunca hacia la radio. */
    public boolean altavoz(String wav) {
        if (sonando) return false;
        AudioDeviceInfo a = null;
        for (AudioDeviceInfo d : gestor.getDevices(AudioManager.GET_DEVICES_OUTPUTS)) if (d.getType() == AudioDeviceInfo.TYPE_BUILTIN_SPEAKER) a = d;
        if (a == null) return false;
        byte[] pcm;
        try { pcm = Sonido.decodifica(wav, 600); } catch (Exception e) { Log.e(LOG, "altavoz", e); return false; }
        if (pcm == null) return false;
        final int fs = Sonido.frecuencia;
        final AudioDeviceInfo destino = a;
        final boolean[] bien = {true};
        corta = false;
        Thread h = new Thread(() -> {
            try { bien[0] = toca(pcm, fs, destino, 0); } catch (RuntimeException e) { Log.e(LOG, "altavoz", e); bien[0] = false; }
        }, "altavoz");
        h.start();
        try { h.join(700); } catch (InterruptedException e) { Thread.currentThread().interrupt(); }     // lo justo para saber por dónde sale
        return bien[0];
    }

    // ---------------------------------------------------------------- ficheros y voz
    public byte[] decodifica(String ruta, int maximo) {
        try {
            byte[] x = Sonido.decodifica(ruta, maximo);
            frecuencia = Sonido.frecuencia;
            return x;
        } catch (Exception e) { Log.e(LOG, "no se puede leer el audio", e); return null; }
    }
    public int frecuencia() { return frecuencia; }

    public boolean comprime(String wav, String m4a) {
        try { Sonido.comprime(wav, m4a); return true; } catch (Exception e) { Log.e(LOG, "no se puede comprimir", e); return false; }
    }

    public boolean hayVoz(String idioma) { return voces.hay(idioma); }
    public boolean sintetiza(String texto, String idioma, String ruta) { return voces.sintetiza(texto, idioma, ruta); }
    public String transcribe(String modelo, String rutas, byte[] muestras, int fs) { return oido.transcribe(modelo, rutas.split("\n"), muestras, fs); }

    // ---------------------------------------------------------------- dispositivos
    private static String clave(AudioDeviceInfo d) {
        String t;
        switch (d.getType()) {
            case AudioDeviceInfo.TYPE_BUILTIN_MIC: case AudioDeviceInfo.TYPE_BUILTIN_SPEAKER: t = "móvil"; break;
            case AudioDeviceInfo.TYPE_WIRED_HEADSET: case AudioDeviceInfo.TYPE_WIRED_HEADPHONES:
            case AudioDeviceInfo.TYPE_LINE_ANALOG: case AudioDeviceInfo.TYPE_AUX_LINE: t = "cable"; break;
            case AudioDeviceInfo.TYPE_USB_DEVICE: case AudioDeviceInfo.TYPE_USB_HEADSET: t = "USB"; break;
            default: return "";
        }
        return d.getProductName() + " [" + t + "]";
    }

    /** El guardado, por su nombre; si no se ha elegido o no está, el cable que haya. null: el del teléfono. */
    private AudioDeviceInfo elige(int sentido, String guardado) {
        AudioDeviceInfo[] v = gestor.getDevices(sentido);
        for (AudioDeviceInfo d : v) if (!clave(d).isEmpty() && clave(d).equals(guardado)) return d;
        for (int tipo : CABLES) for (AudioDeviceInfo d : v) if (d.getType() == tipo) return d;
        return null;
    }

    private static String nombre(AudioDeviceInfo d) { return d.getProductName() + " (" + d.getType() + ")"; }

    private static boolean usb(AudioDeviceInfo d) { return d.getType() == AudioDeviceInfo.TYPE_USB_DEVICE || d.getType() == AudioDeviceInfo.TYPE_USB_HEADSET; }
    private static boolean mismo(AudioDeviceInfo a, AudioDeviceInfo b) { return a.getType() == b.getType() || usb(a) && usb(b); }

    private boolean cable(int sentido) {
        for (AudioDeviceInfo d : gestor.getDevices(sentido)) for (int tipo : CABLES) if (d.getType() == tipo) return true;
        return false;
    }

    /** Qué ve Android: para el asistente, y para saber qué pasa cuando un cable no se reconoce. */
    public String cables(String guardada) {
        AudioDeviceInfo sale = elige(AudioManager.GET_DEVICES_OUTPUTS, guardada);
        StringBuilder s = new StringBuilder();
        for (AudioDeviceInfo d : gestor.getDevices(AudioManager.GET_DEVICES_ALL)) s.append(s.length() == 0 ? "" : ", ").append(d.isSource() ? "E" : "S").append(d.getType());
        try {
            return new JSONObject().put("entrada", cable(AudioManager.GET_DEVICES_INPUTS)).put("salida", cable(AudioManager.GET_DEVICES_OUTPUTS))
                    .put("oye", oye).put("sale", sale == null ? "" : clave(sale)).put("teclas", Principal.fantasmas).put("detalle", s.toString()).toString();
        } catch (JSONException e) { throw new IllegalStateException(e); }
    }

    private JSONArray lista(int sentido) {
        JSONArray a = new JSONArray();
        java.util.Set<String> vistos = new java.util.LinkedHashSet<>();
        for (AudioDeviceInfo d : gestor.getDevices(sentido)) if (!clave(d).isEmpty()) vistos.add(clave(d));
        for (String s : vistos) a.put(s);
        return a;
    }

    public String dispositivos() {
        try {
            return new JSONObject().put("entradas", lista(AudioManager.GET_DEVICES_INPUTS)).put("salidas", lista(AudioManager.GET_DEVICES_OUTPUTS)).toString();
        } catch (JSONException e) { throw new IllegalStateException(e); }
    }

    void acaba() { calla(); voces.acaba(); oido.acaba(); }
}
