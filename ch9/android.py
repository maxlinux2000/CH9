"""CH9 en Android. El motor es el mismo que en el ordenador; aquí se sustituye lo que toca el sonido
y la voz por lo que ofrece el teléfono. 'puente' es la clase Puente de la app (Java, vía Chaquopy)."""
import json
import logging
import os
import threading
import time
from pathlib import Path

import numpy as np

from . import cli, paquete, sistema
from .audio import leer_wav
from .config import Config
from .textos import tr

log = logging.getLogger("ch9.android")
FS_CABLE, FS = 48000, 16000         # se captura como en RadioChat y se guarda a 16 kHz, de sobra para voz
VOCES = {"es": "es-ES", "ca": "ca-ES", "de": "de-DE", "en": "en-GB", "fr": "fr-FR", "it": "it-IT", "pt": "pt-PT"}


class Reductor:
    """48 -> 16 kHz por bloques, sin saltos entre uno y otro."""

    def __init__(self, largo=61):
        n = np.arange(largo) - largo // 2
        self.filtro = np.sinc(n * 0.3) * np.hamming(largo)      # corta en 7,2 kHz
        self.filtro /= self.filtro.sum()
        self.cola, self.fase = np.zeros(largo - 1), 0

    def __call__(self, x):
        junto = np.concatenate([self.cola, x])
        self.cola = junto[-len(self.cola):]
        y = np.convolve(junto, self.filtro, "valid")
        salida = y[self.fase::3]
        self.fase = (self.fase - len(y)) % 3
        return np.clip(np.round(salida), -32768, 32767).astype(np.int16)


class Microfono:
    frecuencia = FS

    def __init__(self, puente, nombre):
        self.puente, self.nombre = puente, nombre
        self._abrir()

    def _abrir(self):
        if not self.puente.abre(self.nombre):
            raise RuntimeError(tr("No se puede usar el micrófono. ¿Lo está usando otra app?"))

    def bloques(self, parar):
        reducir, fallos = Reductor(), 0
        try:
            while not parar.is_set():
                x = self.puente.lee()
                if x is None:               # también al enchufar o quitar el cable: se vuelve a abrir en el acto
                    fallos += 1
                    if fallos > 3:
                        raise RuntimeError(tr("La entrada de sonido ha dejado de responder"))
                    self._abrir()
                    continue
                fallos = 0
                yield reducir(np.frombuffer(bytes(x), "<i2"))
        finally:
            self.puente.cierra()


class Movil:
    def __init__(self, puente, deltachat, temporales):
        self.puente, self.deltachat, self.temporales = puente, deltachat, Path(temporales)
        self.config, self._voces, self._cables = None, {}, (float("-inf"), {})

    def microfono(self, nombre):
        return Microfono(self.puente, nombre)

    def dispositivos(self):
        return json.loads(str(self.puente.dispositivos()))

    def reproducir(self, x, frecuencia, salida, parar):
        pcm = np.clip(x * 32767, -32768, 32767).astype("<i2").tobytes()
        self.puente.suena(pcm, frecuencia, salida, self.config["volumen_movil"] if self.config else 80)
        while self.puente.sonando():
            if parar.wait(0.02):
                self.puente.calla()
                return False
        fallo = str(self.puente.fallo() or "")
        if fallo == "sin_cable":
            raise RuntimeError(tr("el móvil no detecta el cable; no se emite para que no suene por el altavoz"))
        if fallo == "otra_salida":
            raise RuntimeError(tr("Android no deja sacar el sonido por el cable"))
        if fallo:
            raise RuntimeError(fallo)
        return True

    def cables(self):
        """Lo que Android detecta conectado. La web lo pregunta a menudo: se recuerda un segundo."""
        if time.monotonic() - self._cables[0] > 1:
            self._cables = time.monotonic(), json.loads(str(self.puente.cables(self.config["salida"] if self.config else "")))
        return self._cables[1]

    def altavoz(self, ruta):
        return bool(self.puente.altavoz(str(ruta)))

    def hay_voz(self, idioma):
        """La web lo pregunta varias veces por segundo: se recuerda unos segundos."""
        cuando, hay = self._voces.get(idioma, (0, False))
        if time.monotonic() - cuando > 5 or not cuando:
            hay = bool(self.puente.hayVoz(VOCES[idioma]))
            self._voces[idioma] = time.monotonic(), hay
        return hay

    def decir(self, texto, idioma):
        if not self.hay_voz(idioma):
            raise RuntimeError(tr("Falta la voz de ese idioma en el móvil"))
        f = self.temporales / f"voz_{threading.get_ident()}.wav"
        try:
            if not self.puente.sintetiza(texto, VOCES[idioma], str(f)):
                raise RuntimeError(tr("La voz del móvil no ha respondido"))
            return leer_wav(f)
        finally:
            f.unlink(missing_ok=True)

    def transcribir(self, modelo, carpeta, ficheros, x, frecuencia):
        rutas = "\n".join(str(carpeta / f) for f in ficheros)
        return str(self.puente.transcribe(modelo, rutas, x.astype("<f4").tobytes(), frecuencia)).strip()

    def decodificar(self, ruta, maximo_s):
        datos = self.puente.decodifica(str(ruta), maximo_s)
        if datos is None:
            raise ValueError(tr("el fichero no contiene audio"))
        x = np.frombuffer(bytes(datos), "<i2")
        if not len(x):
            raise ValueError(tr("el audio está vacío"))
        frecuencia = int(self.puente.frecuencia())
        if len(x) >= maximo_s * frecuencia:
            raise ValueError(tr("el audio dura más de {n} minutos", n=maximo_s // 60))
        return x, frecuencia

    def comprimir(self, origen, destino):
        if not self.puente.comprime(str(origen), str(destino)):
            raise RuntimeError("AAC")


def preparar(carpeta):
    """Ajustes de un móvil recién instalado: canal 7 de PMR 446 y VOX, con más pitido previo."""
    carpeta = Path(carpeta)
    nuevo = not (carpeta / "ajustes.json").exists()
    config = Config(carpeta)
    if nuevo:
        config.cambiar({"canal": "7", "vox_tono_ms": 600})
    elif config["ptt"] != "vox" or config["red_local"]:
        config.cambiar({"ptt": "vox", "red_local": False})
    return config


def arrancar(carpeta, temporales, deltachat, puente):
    """Lo llama el servicio de la app, en un hilo propio. Vuelve cuando se apaga CH9."""
    os.environ["CH9_DATOS"], os.environ["TMPDIR"] = str(carpeta), str(temporales)
    sistema.movil = Movil(puente, str(deltachat), temporales)
    paquete.aplicar(Path(str(carpeta)))
    config = preparar(str(carpeta))
    cli.preparar_registro(config.carpeta, False)
    try:
        return cli.monitor(config, False)
    except Exception:
        log.exception("CH9 se ha parado")
        return 1


def direccion():
    """La de la web, cuando ya está lista. Lleva la clave: otras apps del móvil no deben poder entrar."""
    app = cli.en_marcha
    if app is None or app.fin.is_set() or not app.web:
        return ""
    return f"http://127.0.0.1:{app.config['puerto']}/?clave={app.config['clave']}"


def resumen():
    app = cli.en_marcha
    return app.resumen() if app and not app.fin.is_set() else ""


def apagar():
    if cli.en_marcha:
        cli.en_marcha.fin.set()
