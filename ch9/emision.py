"""Emisión por la radio. Con VOX, un pitido la pone a transmitir justo antes del mensaje; con cable
de PTT, se pulsa y se suelta por el puerto serie."""
import logging
import threading
import time

import numpy as np

from .audio import SONIDO, buscar_dispositivo, cambiar_frecuencia, guardar_wav, leer_wav
from . import sistema
from .modelos import VOCES
from .ptt import AJUSTES, PTT
from .textos import tr

log = logging.getLogger("ch9.emision")
COLA_VOX_S = 1.2        # lo que tarda la radio en volver a recepción
PAUSA_MAX_S = 0.5       # un silencio mayor cerraría el VOX a mitad de mensaje
COLA_PTT_S = 0.4        # con PTT se suelta en el acto
MARGEN_PTT_S = 8        # si el sonido se atasca, el PTT no se queda pulsado más de esto
HUECO_S = 0.08          # entre el pitido y la voz


def quitar_silencios(x, frecuencia):
    """Recorta el silencio de los extremos y acorta las pausas largas."""
    n = max(1, int(frecuencia * 0.02))
    x = x[:len(x) // n * n]
    if not len(x):
        return x
    bloques = x.reshape(-1, n)
    nivel = np.sqrt((bloques ** 2).mean(axis=1))
    voz = nivel > max(np.percentile(nivel, 95) * 0.06, 1e-4)
    if not voz.any():
        return x[:0]
    conservar = np.zeros(len(voz), bool)
    margen = int(PAUSA_MAX_S / 0.02 / 2)
    for i in np.flatnonzero(voz):
        conservar[max(0, i - margen):i + margen + 1] = True
    primero, ultimo = np.flatnonzero(voz)[[0, -1]]
    conservar[:max(0, primero - 2)] = False     # casi nada antes: el VOX acaba de abrirse
    conservar[ultimo + 10:] = False
    return bloques[conservar].ravel()


def preparar(muestras, frecuencia):
    """Voz continua y con volumen parejo, venga de un móvil o del sintetizador."""
    x = np.asarray(muestras, np.float32) / 32768
    x = quitar_silencios(x - x.mean() if len(x) else x, frecuencia)
    if not len(x):
        raise ValueError(tr("el audio está en silencio"))
    fuerte = np.percentile(np.abs(x), 95)
    return np.tanh(x / max(fuerte, 1e-4)) * 0.9


def tono(ms, hz, frecuencia):
    n = int(frecuencia * ms / 1000)
    x = 0.8 * np.sin(2 * np.pi * hz * np.arange(n) / frecuencia)
    rampa = min(n // 2, int(frecuencia * 0.01))
    if rampa:
        x[:rampa] *= np.linspace(0, 1, rampa)
        x[-rampa:] *= np.linspace(1, 0, rampa)
    return x.astype(np.float32)


def partir(x, frecuencia, maximo_s):
    """Trozos de hasta maximo_s, cortando en el punto más silencioso."""
    trozos, tope, busca = [], int(maximo_s * frecuencia), int(5 * frecuencia)
    n = int(0.1 * frecuencia)
    while len(x) > tope:
        zona = x[tope - busca:tope]
        energia = np.convolve(zona ** 2, np.ones(n) / n, "valid")
        corte = tope - busca + int(energia.argmin()) + n // 2
        trozos.append(x[:corte])
        x = x[corte:]
    return trozos + [x]


def reproducir(x, frecuencia, salida, parar):
    """Suena por la tarjeta conectada a la radio. False si se ha parado a medias."""
    if sistema.movil:
        return sistema.movil.reproducir(x, frecuencia, salida, parar)
    import sounddevice as sd
    with SONIDO:
        indice = buscar_dispositivo(salida, "output")
        info = sd.query_devices(indice, "output")
        nativa = int(info["default_samplerate"])
        datos = cambiar_frecuencia((x * 32767).astype(np.int16), frecuencia, nativa)
        canales = min(2, info["max_output_channels"])
        datos = np.repeat(datos[:, None], canales, axis=1)
        paso = nativa // 20
        with sd.OutputStream(device=indice, channels=canales, dtype="int16", samplerate=nativa) as s:
            for i in range(0, len(datos), paso):
                if parar.is_set():
                    s.abort()
                    return False
                s.write(datos[i:i + paso])
    return True


class Emisor(threading.Thread):
    def __init__(self, config, almacen, escucha, locutor, al_terminar=None, reproducir=reproducir):
        super().__init__(name="emision", daemon=True)
        self.config, self.almacen = config, almacen
        self.escucha, self.locutor = escucha, locutor
        self.al_terminar = al_terminar or (lambda fila, texto: None)
        self.reproducir = reproducir
        self.parar, self.cancelar = threading.Event(), threading.Event()
        self.turno = threading.Lock()
        self.emitiendo, self.error = False, ""
        self.peligro = ""               # la radio puede haberse quedado transmitiendo
        self._ptt = None

    def ptt(self):
        """El PTT según los ajustes de ahora. El puerto queda abierto y en reposo entre emisiones."""
        ajustes = tuple(self.config[k] for k in AJUSTES)
        if self._ptt is None or self._ptt[0] != ajustes:
            self.soltar()
            self._ptt = ajustes, PTT(*ajustes)
        return self._ptt[1]

    def soltar(self):
        if self._ptt:
            self._ptt[1].cierra()
            self._ptt = None

    def _pulsado(self, segundos, sonar):
        """Pulsa el PTT, ejecuta sonar() y suelta pase lo que pase."""
        ptt = self.ptt()

        def suelta():
            try:
                ptt.pon(False)
                self.peligro = ""
            except Exception as e:
                ptt.cierra()                    # último recurso: al cerrar el puerto bajan RTS y DTR
                self.peligro = tr("¡Revisa la radio! No se pudo soltar el PTT: {error}", error=e)
                log.error(self.peligro)

        def atascado():
            log.error("El sonido no termina: se suelta el PTT")
            self.cancelar.set()
            suelta()
        seguro = threading.Timer(segundos + MARGEN_PTT_S, atascado)
        seguro.daemon = True
        self.escucha.muda_hasta = float("inf")
        self.emitiendo = True
        try:
            try:
                ptt.pon(True)
            except Exception:
                try:
                    ptt.pon(False)              # por si la orden llegó y lo que falló fue la respuesta
                except Exception:
                    ptt.cierra()
                raise
            seguro.start()
            try:
                return sonar()
            finally:
                seguro.cancel()
                suelta()
        finally:
            self.emitiendo = False
            self.escucha.muda_hasta = time.monotonic() + (COLA_VOX_S if ptt.tipo == "vox" else COLA_PTT_S)

    def _sonar(self, x, frecuencia):
        """Pitido + mensaje, con la escucha en silencio para no oírse a sí mismo."""
        nivel = (self.config["nivel_tx"] / 100) ** 2        # curva cómoda al oído
        completo = np.concatenate([tono(self.config["vox_tono_ms"], self.config["vox_hz"], frecuencia),
                                   np.zeros(int(HUECO_S * frecuencia), np.float32), x]) * nivel
        return self._pulsado(len(completo) / frecuencia, lambda: self.reproducir(
            completo, frecuencia, self.config["salida"], self.cancelar))

    def probar(self, tipo):
        """Para el asistente: solo el PTT, solo el pitido, o el pitido y una cuenta."""
        if not self.turno.acquire(blocking=False):
            raise ValueError(tr("Ya se está emitiendo"))
        try:
            self.cancelar.clear()
            self.error = ""
            if tipo == "ptt":
                self._pulsado(1, lambda: self.cancelar.wait(1))
            elif tipo == "tono":
                self._sonar(tono(2000, self.config["vox_hz"], 24000), 24000)
            else:
                idioma = self.config["idioma"]
                datos, frecuencia = self.locutor.decir(VOCES[idioma][3], idioma)
                self._sonar(preparar(datos, frecuencia), frecuencia)
        except Exception as e:
            self.error = tr("No se pudo emitir: {error}", error=e)
            log.error(self.error)
        finally:
            self.turno.release()

    def detener(self):
        self.cancelar.set()

    def run(self):
        while not self.parar.is_set():
            fila = self.almacen.por_emitir()
            if fila is None:
                self.parar.wait(0.3)
                continue
            with self.turno:
                self.atender(fila)
        self.soltar()

    def _caducada(self, fila):
        return not fila["tx_forzar"] and time.time() - fila["fecha"] > self.config["caduca_min"] * 60

    def atender(self, fila):
        id_ = fila["id"]
        try:
            self.cancelar.clear()
            if self._caducada(fila):
                return self._cerrar(fila, "caducado",
                                    tr("⌛ No la he emitido: ha llegado demasiado tarde. Vuelve a enviarla si sigue haciendo falta."))
            if fila["audio"]:
                datos, frecuencia = leer_wav(self.almacen.ruta(fila))
            else:
                datos, frecuencia = self.locutor.decir(fila["texto"], self.config["idioma"])
                nombre = f"tx_{id_}.wav"
                guardar_wav(self.almacen.audios / nombre, datos, frecuencia)
                self.almacen.cambiar(id_, audio=nombre, segundos=len(datos) / frecuencia)
            trozos = partir(preparar(datos, frecuencia), frecuencia, self.config["tx_maximo_s"])
            for i, trozo in enumerate(trozos):
                # Entre trozos se deja hueco por si alguien necesita hablar.
                if not self._esperar_canal(fila, 4 if i else 1):
                    return None
                self.almacen.cambiar(id_, tx="emitiendo", error="")
                if not self.almacen.uno(id_):
                    return None                 # borrada justo antes de salir
                if not self._sonar(trozo, frecuencia):
                    return self._cerrar(fila, "parado", tr("⏹️ La emisión se ha detenido a mitad."))
            self.almacen.cambiar(id_, tx_fecha=time.time())
            self._cerrar(fila, "emitido", tr("📻 Emitido por radio a las {hora}.", hora=time.strftime("%H:%M:%S")))
        except Exception as e:
            log.exception("Fallo al emitir %s", id_)
            self.almacen.cambiar(id_, error=str(e))
            self._cerrar(fila, "error", tr("❌ No se ha podido emitir: {error}", error=e))

    def _esperar_canal(self, fila, libre_s):
        """Espera a que nadie hable. False si caduca, se cancela o se cierra CH9."""
        while not self.escucha.libre(libre_s) or time.monotonic() < self.escucha.muda_hasta:
            if self.parar.is_set():
                return False                    # sigue pendiente para el próximo arranque
            if self.cancelar.is_set() or not self.almacen.uno(fila["id"]):     # o borrada
                self._cerrar(fila, "parado", tr("⏹️ La emisión se ha cancelado."))
                return False
            if self._caducada(fila):
                self._cerrar(fila, "caducado", tr("⌛ No la he emitido: el canal ha estado ocupado todo el tiempo."))
                return False
            time.sleep(0.05)
        return True

    def _cerrar(self, fila, tx, texto):
        self.almacen.cambiar(fila["id"], tx=tx)
        log.info("Respuesta %s: %s", fila["id"], tx)
        self.al_terminar(fila, texto)
