"""Voz a texto (sherpa-onnx) y texto a voz (Piper), sin conexión."""
import logging
import os
import re
import threading

import numpy as np

from . import sistema
from .audio import leer_wav
from .modelos import CATALOGO, reconocedor
from .palabras import buscar
from .textos import tr

log = logging.getLogger("ch9.voz")


class Reconocedor:
    def __init__(self, modelos):
        self.modelos = modelos
        self._cargado = self._motor = None

    def _cargar(self, modelo):
        if self._cargado == modelo:
            return self._motor
        import sherpa_onnx
        self._cargado = self._motor = None      # libera la memoria antes de cargar otro
        r = self.modelos.ruta(modelo)
        e, d, j, t = (str(r / f) for f in CATALOGO[modelo]["ficheros"])
        comun = dict(encoder=e, decoder=d, joiner=j, tokens=t,
                     num_threads=max(1, min(4, (os.cpu_count() or 2) - 1)))
        if modelo == "parakeet":
            self._motor = sherpa_onnx.OfflineRecognizer.from_transducer(
                model_type="nemo_transducer", **comun)
        else:
            self._motor = sherpa_onnx.OnlineRecognizer.from_transducer(**comun)
        self._cargado = modelo
        return self._motor

    def transcribir(self, ruta_wav, modelo) -> str:
        motor = None if sistema.movil else self._cargar(modelo)
        datos, frecuencia = leer_wav(ruta_wav)
        x = datos.astype(np.float32) / 32768
        x = x - x.mean() if len(x) else x
        pico = float(np.abs(x).max()) if len(x) else 0.0
        if pico < 1e-4:
            return ""
        x = np.concatenate([np.zeros(int(.3 * frecuencia), np.float32), x * (0.7 / pico),
                            np.zeros(int(.6 * frecuencia), np.float32)])
        if motor is None:
            return sistema.movil.transcribir(modelo, self.modelos.ruta(modelo), CATALOGO[modelo]["ficheros"], x, frecuencia)
        flujo = motor.create_stream()
        flujo.accept_waveform(frecuencia, x)
        if modelo == "parakeet":
            motor.decode_stream(flujo)
            return flujo.result.text.strip()
        flujo.input_finished()
        while motor.is_ready(flujo):
            motor.decode_stream(flujo)
        return motor.get_result(flujo).strip()


class Locutor:
    """Convierte un texto en voz con la del idioma elegido."""

    def __init__(self, modelos):
        self.modelos = modelos
        self._cargado = self._voz = None
        self._cerrojo = threading.Lock()

    def decir(self, texto, idioma):
        """Devuelve (muestras int16, frecuencia)."""
        clave = f"voz-{idioma}"
        if not self.modelos.instalado(clave):
            raise RuntimeError(tr("Falta descargar la voz sintética"))
        # Emoticonos y símbolos se leerían en voz alta o darían ruidos.
        texto = " ".join(re.sub(r"https?://\S+|[^\w\s.,;:!?¡¿%/€$()'\"+-]", " ", texto).split())
        if not re.search(r"\w", texto):
            raise ValueError(tr("No hay nada que leer en ese texto"))
        if sistema.movil:
            with self._cerrojo:
                return sistema.movil.decir(texto, idioma)
        with self._cerrojo:
            from piper_tts import PiperVoice, SynthesisConfig
            if self._cargado != clave:
                self._voz = PiperVoice.load(self.modelos.ruta(clave) / CATALOGO[clave]["ficheros"][0])
                self._cargado = clave
            trozos = []
            for t in self._voz.synthesize(texto, SynthesisConfig(length_scale=1.1)):   # algo más lento
                trozos += [t.audio_int16_array, np.zeros(t.sample_rate // 4, np.int16)]
                frecuencia = t.sample_rate
        return np.concatenate(trozos), frecuencia


class Transcriptor(threading.Thread):
    """Vacía la cola de grabaciones. Lo que quedó pendiente se retoma al arrancar."""

    def __init__(self, config, almacen, modelos, motor=None):
        super().__init__(name="voz", daemon=True)
        self.config, self.almacen, self.modelos = config, almacen, modelos
        self.motor = motor or Reconocedor(modelos)
        self.parar = threading.Event()

    def run(self):
        while not self.parar.is_set():
            fila = self.almacen.sin_transcribir()
            if fila is None or not self.modelos.instalado(reconocedor(self.config)):
                self.parar.wait(0.5)
                continue
            self.procesar(fila)

    def procesar(self, fila):
        try:
            texto = self.motor.transcribir(self.almacen.ruta(fila), reconocedor(self.config))
        except Exception as e:
            log.exception("Fallo al transcribir el mensaje %s", fila["id"])
            intentos = fila["intentos"] + 1
            self.almacen.cambiar(fila["id"], intentos=intentos, error=str(e),
                                 estado="error" if intentos >= 3 else "nuevo")
            self.parar.wait(2)
            return
        # Las respuestas propias se transcriben para el registro, pero nunca dan alerta.
        halladas = buscar(texto, self.config["palabras"]) if fila["sentido"] == "rx" else []
        self.almacen.transcrito(fila, texto, halladas, self.config["seguir"])
        log.info("%s%s", f"ALERTA ({', '.join(halladas)}): " if halladas else "", texto or "(sin voz)")
