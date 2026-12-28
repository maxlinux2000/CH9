"""Escucha continua. La captura nunca se detiene mientras se transcribe o envía."""
import logging
import queue
import threading
import time
import wave
from collections import deque

import numpy as np

from .textos import tr

log = logging.getLogger("ch9.audio")
BLOQUE_S = 0.03
PREVIO_S = 0.5      # audio anterior a la apertura, para no comerse la primera sílaba
SONIDO = threading.Lock()   # PortAudio no se puede reiniciar mientras se emite
SOLAPE_S = 1.5      # al cortar un mensaje largo, para no partir una palabra


def nivel_db(bloque) -> float:
    """Nivel RMS en dBFS, sin la componente continua de las tarjetas baratas."""
    x = np.asarray(bloque, dtype=np.float32) / 32768
    return float(20 * np.log10(max(float(np.std(x)), 1e-5)))


class Segmentador:
    """Convierte un flujo de bloques en mensajes: lista de (fecha, muestras)."""

    def __init__(self, frecuencia, config):
        self.frecuencia = frecuencia
        self.config = config
        self.previo = deque(maxlen=round(PREVIO_S / BLOQUE_S))
        self.fuertes = deque(maxlen=3)
        self.abierto = False
        self._reiniciar()

    def _reiniciar(self):
        self.bloques, self.con_voz, self.silencio, self.heredado = [], 0, 0, 0

    def bloque(self, muestras, nivel, ahora):
        """Procesa un bloque. Devuelve un mensaje terminado o None."""
        fuerte = nivel >= self.config["umbral_db"]
        self.fuertes.append(fuerte)
        if not self.abierto:
            self.previo.append(muestras)
            if sum(self.fuertes) < 2:
                return None
            self.abierto = True
            self.bloques = list(self.previo)
            self.inicio = ahora - len(self.bloques) * BLOQUE_S
            self.con_voz, self.silencio, self.heredado = sum(self.fuertes), 0, 0
            self.previo.clear()
            return None
        self.bloques.append(muestras)
        self.con_voz += fuerte
        self.silencio = 0 if fuerte else self.silencio + 1
        if self.silencio * BLOQUE_S >= self.config["silencio_s"]:
            return self.terminar()
        if len(self.bloques) * BLOQUE_S >= self.config["maximo_s"]:
            mensaje = (self.inicio, np.concatenate(self.bloques))
            cola = self.bloques[-round(SOLAPE_S / BLOQUE_S):]
            self._reiniciar()
            self.bloques, self.heredado = cola, len(cola)
            self.inicio = ahora - len(cola) * BLOQUE_S
            return mensaje
        return None

    def terminar(self):
        """Cierra el mensaje abierto. None si no había o era demasiado corto."""
        if not self.abierto:
            return None
        mensaje = None
        # Tras un corte por duración, lo que queda es continuación: no se exige mínimo,
        # salvo que solo contenga el solape ya incluido en el mensaje anterior.
        suficiente = self.con_voz > 0 if self.heredado else \
            self.con_voz * BLOQUE_S >= self.config["minimo_s"]
        if suficiente:
            mensaje = (self.inicio, np.concatenate(self.bloques))
        self.abierto = False
        self.fuertes.clear()
        self._reiniciar()
        return mensaje


def guardar_wav(ruta, muestras, frecuencia):
    temporal = ruta.with_suffix(".tmp")
    with wave.open(str(temporal), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(frecuencia)
        w.writeframes(np.asarray(muestras, dtype="<i2").tobytes())
    temporal.replace(ruta)


def leer_wav(ruta):
    with wave.open(str(ruta), "rb") as w:
        datos = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2")
        if w.getnchannels() > 1:
            datos = datos.reshape(-1, w.getnchannels())[:, 0]
        return datos, w.getframerate()


def decodificar(ruta, frecuencia=24000, maximo_s=300):
    """Lee cualquier audio de un móvil (AAC, Opus, MP3...) como mono de 16 bits."""
    import av
    trozos, total = [], 0
    with av.open(str(ruta)) as c:
        if not c.streams.audio:
            raise ValueError(tr("el fichero no contiene audio"))
        convertir = av.AudioResampler(format="s16", layout="mono", rate=frecuencia)
        for cuadro in c.decode(c.streams.audio[0]):
            for r in convertir.resample(cuadro):
                trozos.append(r.to_ndarray()[0])
                total += len(trozos[-1])
            if total > maximo_s * frecuencia:
                raise ValueError(tr("el audio dura más de {n} minutos", n=maximo_s // 60))
        for r in convertir.resample(None):
            trozos.append(r.to_ndarray()[0])
    if not total:
        raise ValueError(tr("el audio está vacío"))
    return np.concatenate(trozos), frecuencia


def cambiar_frecuencia(muestras, de, a):
    if de == a:
        return muestras
    import av
    convertir = av.AudioResampler(format="s16", layout="mono", rate=a)
    cuadro = av.AudioFrame.from_ndarray(np.ascontiguousarray(muestras, np.int16)[None], format="s16", layout="mono")
    cuadro.sample_rate = de
    return np.concatenate([r.to_ndarray()[0] for f in (cuadro, None) for r in convertir.resample(f)])


def a_mp3(origen, destino):
    """MP3 porque se oye igual en Android, iPhone y ordenador."""
    import av
    datos, frecuencia = leer_wav(origen)
    datos = cambiar_frecuencia(datos, frecuencia, 24000)
    with av.open(str(destino), "w", format="mp3") as c:
        flujo = c.add_stream("libmp3lame", rate=24000, layout="mono")
        flujo.codec_context.bit_rate = 48000
        cuadro = av.AudioFrame.from_ndarray(np.ascontiguousarray(datos)[None], format="s16", layout="mono")
        cuadro.sample_rate = 24000
        convertir = av.AudioResampler(format=flujo.codec_context.format.name, layout="mono", rate=24000,
                                      frame_size=flujo.codec_context.frame_size or 576)
        for f in (cuadro, None):
            for r in convertir.resample(f):
                c.mux(flujo.encode(r))
        c.mux(flujo.encode(None))


def _nombres(sentido):
    import sounddevice as sd
    sistemas = sd.query_hostapis()
    return {i: f"{d['name']} [{sistemas[d['hostapi']]['name']}]"
            for i, d in enumerate(sd.query_devices()) if d[f"max_{sentido}_channels"] > 0}


def dispositivos():
    return {"entradas": list(_nombres("input").values()), "salidas": list(_nombres("output").values())}


def buscar_dispositivo(nombre, sentido):
    """Índice del dispositivo; None si se usa el predeterminado."""
    import sounddevice as sd
    if not nombre:
        if sd.default.device[0 if sentido == "input" else 1] < 0:
            raise RuntimeError(tr("no hay ninguna salida conectada" if sentido == "output"
                               else "no hay ninguna entrada conectada"))
        return None
    for i, n in _nombres(sentido).items():
        if n == nombre:
            return i
    raise RuntimeError(tr("no encuentro «{nombre}»", nombre=nombre))


class Microfono:
    """Entrada de sonido real. bloques() termina si el dispositivo falla."""

    def __init__(self, nombre=""):
        import sounddevice as sd
        self.sd = sd
        # Volver a arrancar PortAudio es lo que permite ver un USB reconectado.
        with SONIDO:
            sd._terminate()
            sd._initialize()
        indice = self.indice = buscar_dispositivo(nombre, "input")
        self.frecuencia = int(sd.query_devices(indice, "input")["default_samplerate"])
        self.cola = queue.Queue()

    def bloques(self, parar):
        def llega(datos, _n, _t, estado):
            if estado:
                log.warning("Sonido: %s", estado)
            self.cola.put(datos[:, 0].copy())

        with self.sd.InputStream(device=self.indice, channels=1, dtype="int16",
                                 samplerate=self.frecuencia, callback=llega,
                                 blocksize=round(self.frecuencia * BLOQUE_S)):
            while not parar.is_set():
                try:
                    yield self.cola.get(timeout=3)
                except queue.Empty:
                    raise RuntimeError(tr("La entrada de sonido ha dejado de responder")) from None


class Escucha(threading.Thread):
    def __init__(self, config, almacen, abrir=None):
        super().__init__(name="escucha", daemon=True)
        self.config, self.almacen = config, almacen
        self.abrir = abrir or (lambda: Microfono(config["dispositivo"]))
        self.parar, self.reabrir = threading.Event(), threading.Event()
        self.nivel, self.grabando, self.activa = -100.0, False, False
        self.error = ""
        self.recientes = deque(maxlen=round(3 / BLOQUE_S))
        self.picos = deque(maxlen=round(0.6 / BLOQUE_S))
        self.muda_hasta = 0.0           # mientras se emite no se graba a sí mismo
        self.ultimo_uso = 0.0

    def run(self):
        while not self.parar.is_set():
            try:
                self.reabrir.clear()
                self._sesion(self.abrir())
            except Exception as e:
                fallo = str(e) or type(e).__name__
                if fallo != self.error:         # una vez, no cada 5 segundos
                    log.error("Entrada de sonido: %s. Se reintentará cada 5 s", fallo)
                self.error = fallo
            self.activa = self.grabando = False
            self.nivel = -100.0
            self.recientes.clear()
            self.picos.clear()
            if not self.reabrir.is_set():
                self.parar.wait(5)

    def _sesion(self, fuente):
        seg = Segmentador(fuente.frecuencia, self.config)
        try:
            for muestras in fuente.bloques(self.parar):
                self.activa, self.error = True, ""
                self.nivel = nivel_db(muestras)
                self.recientes.append(self.nivel)
                self.picos.append(int(np.abs(muestras.astype(np.int32)).max()))
                if self.reabrir.is_set():
                    break
                if time.monotonic() < self.muda_hasta:
                    self._guardar(seg.terminar(), fuente.frecuencia)
                    self.grabando = False
                    continue
                self._guardar(seg.bloque(muestras, self.nivel, time.time()), fuente.frecuencia)
                self.grabando = seg.abierto
                if self.grabando:
                    self.ultimo_uso = time.monotonic()
        finally:
            self._guardar(seg.terminar(), fuente.frecuencia)

    def _guardar(self, mensaje, frecuencia):
        if mensaje is None:
            return
        fecha, muestras = mensaje
        nombre = time.strftime("%Y%m%d_%H%M%S", time.localtime(fecha)) + f"_{int(fecha * 1000) % 1000:03d}.wav"
        guardar_wav(self.almacen.audios / nombre, muestras, frecuencia)
        self.almacen.nuevo(fecha, nombre, len(muestras) / frecuencia)

    def libre(self, segundos=1.0) -> bool:
        """Nadie habla en el canal desde hace ese tiempo."""
        return not self.grabando and time.monotonic() - self.ultimo_uso >= segundos

    def pico_db(self) -> float:
        return round(20 * float(np.log10(max(max(self.picos, default=0), 1) / 32768)), 1)

    def calibrar(self):
        """Umbral 8 dB por encima del ruido de los últimos segundos sin voz."""
        if len(self.recientes) < self.recientes.maxlen:
            raise ValueError(tr("Espera unos segundos con la escucha en marcha"))
        ruido = float(np.percentile(list(self.recientes), 95))
        umbral = round(min(-6.0, max(-70.0, ruido + 8)), 1)
        self.config.cambiar({"umbral_db": umbral})
        return {"ruido": round(ruido, 1), "umbral_db": umbral}
