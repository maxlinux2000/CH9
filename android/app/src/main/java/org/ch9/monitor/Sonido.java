package org.ch9.monitor;

import android.media.AudioFormat;
import android.media.MediaCodec;
import android.media.MediaCodecInfo;
import android.media.MediaExtractor;
import android.media.MediaFormat;
import android.media.MediaMuxer;
import android.util.Log;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;

/** Leer y comprimir ficheros de audio con los códecs del teléfono. */
final class Sonido {
    private static final long PLAZO = 10_000;       // microsegundos
    static volatile int frecuencia;                 // la del último fichero leído

    /** PCM mono de 16 bits, como mucho «maximo» segundos. null si no hay audio. */
    static synchronized byte[] decodifica(String ruta, int maximo) throws IOException {
        MediaExtractor e = new MediaExtractor();
        MediaCodec c = null;
        try {
            e.setDataSource(ruta);
            MediaFormat f = null;
            for (int i = 0; i < e.getTrackCount() && f == null; i++) {
                MediaFormat x = e.getTrackFormat(i);
                if (x.getString(MediaFormat.KEY_MIME).startsWith("audio/")) { f = x; e.selectTrack(i); }
            }
            if (f == null) return null;
            c = MediaCodec.createDecoderByType(f.getString(MediaFormat.KEY_MIME));
            c.configure(f, null, null, 0);
            c.start();
            int canales = f.getInteger(MediaFormat.KEY_CHANNEL_COUNT), fs = f.getInteger(MediaFormat.KEY_SAMPLE_RATE);
            boolean flotante = false;
            ByteArrayOutputStream sale = new ByteArrayOutputStream();
            MediaCodec.BufferInfo b = new MediaCodec.BufferInfo();
            boolean leido = false;
            int vacias = 0;
            while (vacias < 500) {
                if (!leido) {
                    int i = c.dequeueInputBuffer(PLAZO);
                    if (i >= 0) {
                        int n = e.readSampleData(c.getInputBuffer(i), 0);
                        leido = n < 0;
                        c.queueInputBuffer(i, 0, Math.max(0, n), leido ? 0 : e.getSampleTime(), leido ? MediaCodec.BUFFER_FLAG_END_OF_STREAM : 0);
                        if (!leido) e.advance();
                    }
                }
                int o = c.dequeueOutputBuffer(b, PLAZO);
                if (o == MediaCodec.INFO_OUTPUT_FORMAT_CHANGED) {
                    MediaFormat s = c.getOutputFormat();
                    canales = s.getInteger(MediaFormat.KEY_CHANNEL_COUNT);
                    fs = s.getInteger(MediaFormat.KEY_SAMPLE_RATE);
                    flotante = s.containsKey(MediaFormat.KEY_PCM_ENCODING) && s.getInteger(MediaFormat.KEY_PCM_ENCODING) == AudioFormat.ENCODING_PCM_FLOAT;
                } else if (o >= 0) {
                    vacias = 0;
                    ByteBuffer d = c.getOutputBuffer(o);
                    d.position(b.offset).limit(b.offset + b.size);
                    mono(d.slice().order(ByteOrder.nativeOrder()), canales, flotante, sale);
                    c.releaseOutputBuffer(o, false);
                    if ((b.flags & MediaCodec.BUFFER_FLAG_END_OF_STREAM) != 0 || sale.size() >= 2L * fs * maximo) break;
                } else vacias++;
            }
            frecuencia = fs;
            byte[] x = sale.toByteArray();
            int tope = (int) Math.min(x.length, 2L * fs * maximo);
            return tope == x.length ? x : java.util.Arrays.copyOf(x, tope);
        } finally {
            if (c != null) c.release();
            e.release();
        }
    }

    private static void mono(ByteBuffer d, int canales, boolean flotante, ByteArrayOutputStream sale) {
        int n = d.remaining() / (flotante ? 4 : 2) / canales;
        for (int i = 0; i < n; i++) {
            float s = 0;
            for (int k = 0; k < canales; k++) s += flotante ? d.getFloat() * 32767 : d.getShort();
            int v = Math.max(-32768, Math.min(32767, Math.round(s / canales)));
            sale.write(v);
            sale.write(v >> 8);
        }
    }

    /** WAV -> AAC (.m4a), que se oye igual en Android, iPhone y ordenador. */
    static void comprime(String wav, String m4a) throws IOException {
        byte[] pcm;
        int fs;
        synchronized (Sonido.class) { pcm = decodifica(wav, 600); fs = frecuencia; }
        if (pcm == null || pcm.length == 0) throw new IOException("sin audio");
        MediaFormat f = MediaFormat.createAudioFormat(MediaFormat.MIMETYPE_AUDIO_AAC, fs, 1);
        f.setInteger(MediaFormat.KEY_AAC_PROFILE, MediaCodecInfo.CodecProfileLevel.AACObjectLC);
        f.setInteger(MediaFormat.KEY_BIT_RATE, 32000);
        MediaCodec c = MediaCodec.createEncoderByType(MediaFormat.MIMETYPE_AUDIO_AAC);
        MediaMuxer m = new MediaMuxer(m4a, MediaMuxer.OutputFormat.MUXER_OUTPUT_MPEG_4);
        try {
            c.configure(f, null, null, MediaCodec.CONFIGURE_FLAG_ENCODE);
            c.start();
            MediaCodec.BufferInfo b = new MediaCodec.BufferInfo();
            int k = 0, pista = -1, vacias = 0;
            boolean dado = false;
            while (true) {
                if (!dado) {
                    int i = c.dequeueInputBuffer(PLAZO);
                    if (i >= 0) {
                        ByteBuffer d = c.getInputBuffer(i);
                        int n = Math.min(d.remaining(), pcm.length - k) & ~1;
                        d.put(pcm, k, n);
                        long cuando = k / 2 * 1_000_000L / fs;
                        k += n;
                        dado = k >= pcm.length - 1;
                        c.queueInputBuffer(i, 0, n, cuando, dado ? MediaCodec.BUFFER_FLAG_END_OF_STREAM : 0);
                    }
                }
                int o = c.dequeueOutputBuffer(b, PLAZO);
                if (o == MediaCodec.INFO_OUTPUT_FORMAT_CHANGED) {
                    pista = m.addTrack(c.getOutputFormat());
                    m.start();
                } else if (o >= 0) {
                    vacias = 0;
                    if (b.size > 0 && (b.flags & MediaCodec.BUFFER_FLAG_CODEC_CONFIG) == 0) m.writeSampleData(pista, c.getOutputBuffer(o), b);
                    c.releaseOutputBuffer(o, false);
                    if ((b.flags & MediaCodec.BUFFER_FLAG_END_OF_STREAM) != 0) break;
                } else if (++vacias > 500) throw new IOException("el códec no responde");
            }
            m.stop();
        } finally {
            c.release();
            try { m.release(); } catch (RuntimeException e) { Log.w(Puente.LOG, "muxer", e); }
        }
    }
}
