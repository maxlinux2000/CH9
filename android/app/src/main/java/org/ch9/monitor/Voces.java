package org.ch9.monitor;

import android.content.Context;
import android.os.Bundle;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import android.speech.tts.Voice;
import android.util.Log;
import java.io.File;
import java.util.Locale;
import java.util.Set;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;

/** Texto a voz con la del propio teléfono. Solo vale una instalada: en una emergencia puede no haber Internet. */
final class Voces {
    private final TextToSpeech motor;
    private final CountDownLatch lista = new CountDownLatch(1);
    private volatile boolean funciona, bien;
    private volatile CountDownLatch espera;

    Voces(Context c) {
        motor = new TextToSpeech(c.getApplicationContext(), estado -> { funciona = estado == TextToSpeech.SUCCESS; lista.countDown(); });
        motor.setOnUtteranceProgressListener(new UtteranceProgressListener() {
            @Override public void onStart(String id) { }
            @Override public void onDone(String id) { acabada(true); }
            @Override public void onError(String id) { acabada(false); }
            @Override public void onError(String id, int codigo) { Log.e(Puente.LOG, "voz: error " + codigo); acabada(false); }
        });
    }

    private void acabada(boolean si) {
        bien = si;
        CountDownLatch e = espera;
        if (e != null) e.countDown();
    }

    private boolean preparada() {
        try { return lista.await(10, TimeUnit.SECONDS) && funciona; } catch (InterruptedException e) { Thread.currentThread().interrupt(); return false; }
    }

    /** La del mismo país si la hay (en-GB), y si no otra del idioma. */
    private Voice busca(String idioma) {
        Locale q = Locale.forLanguageTag(idioma);
        Voice otra = null;
        try {
            Set<Voice> v = motor.getVoices();
            if (v == null) return null;
            for (Voice x : v) {
                if (x.isNetworkConnectionRequired() || x.getFeatures().contains(TextToSpeech.Engine.KEY_FEATURE_NOT_INSTALLED)) continue;
                if (!mismo(x.getLocale(), q)) continue;
                boolean pais = pais(x.getLocale()).equals(pais(q));
                if (pais && (otra == null || !pais(otra.getLocale()).equals(pais(q)) || x.getQuality() > otra.getQuality())) otra = x;
                else if (otra == null) otra = x;
            }
        } catch (RuntimeException e) { Log.w(Puente.LOG, "voces", e); }      // algunos motores fallan aquí
        return otra;
    }

    // los motores antiguos dan «spa» y «ESP» en vez de «es» y «ES»
    private static boolean mismo(Locale a, Locale b) { try { return a.getISO3Language().equals(b.getISO3Language()); } catch (RuntimeException e) { return false; } }
    private static String pais(Locale a) { try { return a.getISO3Country(); } catch (RuntimeException e) { return a.getCountry(); } }

    boolean hay(String idioma) { return preparada() && busca(idioma) != null; }

    synchronized boolean sintetiza(String texto, String idioma, String ruta) {
        if (!preparada()) return false;
        Voice v = busca(idioma);
        if (v == null || motor.setVoice(v) != TextToSpeech.SUCCESS) return false;
        motor.setSpeechRate(0.9f);                  // algo más lento, como en el ordenador
        bien = false;
        espera = new CountDownLatch(1);
        if (motor.synthesizeToFile(texto, new Bundle(), new File(ruta), "ch9") != TextToSpeech.SUCCESS) return false;
        try {
            if (!espera.await(60, TimeUnit.SECONDS)) { motor.stop(); return false; }
        } catch (InterruptedException e) { Thread.currentThread().interrupt(); return false; }
        return bien;
    }

    void acaba() { motor.shutdown(); }
}
