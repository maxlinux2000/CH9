package org.ch9.monitor;

import com.k2fsa.sherpa.onnx.OfflineRecognizer;
import com.k2fsa.sherpa.onnx.OfflineRecognizerConfig;
import com.k2fsa.sherpa.onnx.OfflineStream;
import com.k2fsa.sherpa.onnx.OnlineRecognizer;
import com.k2fsa.sherpa.onnx.OnlineRecognizerConfig;
import com.k2fsa.sherpa.onnx.OnlineStream;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;

/** Voz a texto con sherpa-onnx, los mismos modelos que en el ordenador. */
final class Oido {
    private String cargado = "";
    private OfflineRecognizer entero;               // Parakeet
    private OnlineRecognizer continuo;              // Zipformer

    private static int hilos() { return Math.max(1, Math.min(4, Runtime.getRuntime().availableProcessors() - 1)); }

    synchronized String transcribe(String modelo, String[] f, byte[] muestras, int fs) {
        if (!cargado.equals(modelo)) carga(modelo, f);
        float[] x = new float[muestras.length / 4];
        ByteBuffer.wrap(muestras).order(ByteOrder.LITTLE_ENDIAN).asFloatBuffer().get(x);
        if (entero != null) {
            OfflineStream s = entero.createStream();
            try {
                s.acceptWaveform(x, fs);
                entero.decode(s);
                return entero.getResult(s).getText();
            } finally { s.release(); }
        }
        OnlineStream s = continuo.createStream("");
        try {
            s.acceptWaveform(x, fs);
            s.inputFinished();
            while (continuo.isReady(s)) continuo.decode(s);
            return continuo.getResult(s).getText();
        } finally { s.release(); }
    }

    /** f: codificador, decodificador, unión y símbolos, como en modelos.py. */
    private void carga(String modelo, String[] f) {
        acaba();                                    // libera la memoria antes de cargar otro
        if (modelo.equals("parakeet")) {
            OfflineRecognizerConfig c = new OfflineRecognizerConfig();
            c.getModelConfig().getTransducer().setEncoder(f[0]);
            c.getModelConfig().getTransducer().setDecoder(f[1]);
            c.getModelConfig().getTransducer().setJoiner(f[2]);
            c.getModelConfig().setTokens(f[3]);
            c.getModelConfig().setModelType("nemo_transducer");
            c.getModelConfig().setNumThreads(hilos());
            entero = new OfflineRecognizer(null, c);
        } else {
            OnlineRecognizerConfig c = new OnlineRecognizerConfig();
            c.getModelConfig().getTransducer().setEncoder(f[0]);
            c.getModelConfig().getTransducer().setDecoder(f[1]);
            c.getModelConfig().getTransducer().setJoiner(f[2]);
            c.getModelConfig().setTokens(f[3]);
            c.getModelConfig().setNumThreads(hilos());
            c.setEnableEndpoint(false);
            continuo = new OnlineRecognizer(null, c);
        }
        cargado = modelo;
    }

    synchronized void acaba() {
        cargado = "";
        if (entero != null) entero.release();
        if (continuo != null) continuo.release();
        entero = null;
        continuo = null;
    }
}
