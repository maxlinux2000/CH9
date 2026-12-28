"""Catálogo y descarga de los modelos de voz. Una vez bajados no hace falta internet."""
import hashlib
import logging
import os
import shutil
import ssl
import sys
import tarfile
import threading
import urllib.request
from pathlib import Path

from . import sistema
from .textos import tr

log = logging.getLogger("ch9.modelos")
BASE = "https://github.com/k2-fsa/sherpa-onnx/releases/download/"
RECONOCEDORES = {
    "parakeet": {
        "titulo": "Parakeet v3: el más preciso (unos 900 MB de RAM)",
        "nombre": "sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8",
        "sha256": "45894326b0394a80b928be7f80dad937e94275acd0ebbd8de356c95f4d539f9d",
        "megas": 488,
        "ficheros": ("encoder.int8.onnx", "decoder.int8.onnx", "joiner.int8.onnx", "tokens.txt"),
    },
    "zipformer": {
        "titulo": "Zipformer: ligero, solo español (unos 300 MB de RAM)",
        "nombre": "sherpa-onnx-streaming-zipformer-es-kroko-2025-08-06",
        "sha256": "31b2230a95d23290b308b393da930015a4b2105cb3abb9367aed35f7fcf29cf1",
        "megas": 124,
        "ficheros": ("encoder.onnx", "decoder.onnx", "joiner.onnx", "tokens.txt"),
    },
}
# idioma: (título, voz de Piper, huella del paquete, texto del asistente)
VOCES = {
    "es": ("Español", "es_ES-davefx-medium", "a3f6beb54a9cb893279f72978a22f807a4d9fc9c7848157b524d5cc7b7f58b22",
           "Uno, dos, tres, cuatro, cinco. Prueba de sonido."),
    "ca": ("Català", "ca_ES-upc_ona-medium", "b6c50f22e13cfc72ce51c496d22b987adf6704047f6d342968197b4b0b3127a5",
           "U, dos, tres, quatre, cinc. Prova de so."),
    "de": ("Deutsch", "de_DE-thorsten-medium", "50487d9c95fdf2191f31d2588569381063ba1591dcd4c7d4bdd30f12b2191714",
           "Eins, zwei, drei, vier, fünf. Tonprobe."),
    "en": ("English (UK)", "en_GB-cori-medium", "49c9a5361bbdd95d7ca9687c4de11e5908481f65e7c7c368960df79949fdac2b",
           "One, two, three, four, five. Sound check."),
    "fr": ("Français", "fr_FR-siwis-medium", "375909aa30842b3a4efa10b1beb1d761af792960ae6873b4d53889f96c66195b",
           "Un, deux, trois, quatre, cinq. Essai de son."),
    "it": ("Italiano", "it_IT-paola-medium", "7541f75778afa164e44e34baaef63befad7698595df26a95ca944b63ef1a16b4",
           "Uno, due, tre, quattro, cinque. Prova audio."),
    "pt": ("Português", "pt_PT-tugao-medium", "6b4f0a7bfc957bef26d6ac0703a8fa1ba659c8ab2df8b294f20206551859070c",
           "Um, dois, três, quatro, cinco. Teste de som."),
}
CATALOGO = {k: {**m, "ruta": "asr-models/"} for k, m in RECONOCEDORES.items()}
CATALOGO |= {f"voz-{k}": {"titulo": titulo, "nombre": f"vits-piper-{voz}", "sha256": huella,
                          "megas": 67, "ficheros": (f"{voz}.onnx", f"{voz}.onnx.json"), "ruta": "tts-models/"}
             for k, (titulo, voz, huella, _) in VOCES.items()}


def titulo(clave) -> str:
    nombre = CATALOGO[clave]["titulo"]
    return tr("Voz sintética: {idioma}", idioma=nombre) if clave.startswith("voz-") else tr(nombre)


def memoria_gb() -> float:
    if sys.platform == "win32":
        import ctypes

        class Estado(ctypes.Structure):
            _fields_ = [("largo", ctypes.c_ulong), ("carga", ctypes.c_ulong)] + \
                       [(f"c{i}", ctypes.c_ulonglong) for i in range(7)]
        e = Estado(largo=ctypes.sizeof(Estado))
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(e))
        return e.c0 / 2**30
    return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2**30


DE_32_BITS = sys.maxsize < 2**32        # Parakeet no cabe en un proceso de 32 bits


def reconocedores():
    return ["zipformer"] if DE_32_BITS else list(RECONOCEDORES)


def reconocedor(config) -> str:
    """El elegido, o el que cabe en la memoria del equipo."""
    if DE_32_BITS:
        return "zipformer"
    if config["modelo"] in RECONOCEDORES:
        return config["modelo"]
    # Zipformer solo entiende español (y algo de catalán).
    return "parakeet" if memoria_gb() >= 3 or config["idioma"] not in ("es", "ca") else "zipformer"


class Modelos:
    def __init__(self, carpeta):
        self.carpeta = Path(carpeta) / "modelos"
        self.carpeta.mkdir(parents=True, exist_ok=True)
        self.bajando, self.progreso, self.error = "", 0, ""
        self._una = threading.Lock()

    def ruta(self, clave) -> Path:
        return self.carpeta / CATALOGO[clave]["nombre"]

    def instalado(self, clave) -> bool:
        if sistema.movil and clave.startswith("voz-"):
            return sistema.movil.hay_voz(clave[4:])
        return all((self.ruta(clave) / f).exists() for f in CATALOGO[clave]["ficheros"])

    def necesarios(self, config):
        return [reconocedor(config), f"voz-{config['idioma']}"]

    def faltan(self, config):
        # En Android la voz sintética es la del propio teléfono: no se descarga.
        return [c for c in self.necesarios(config) if not (sistema.movil and c.startswith("voz-")) and not self.instalado(c)]

    def descargar(self, claves):
        """Baja lo que falte, de uno en uno. Si ya hay una descarga, no hace nada."""
        if not self._una.acquire(blocking=False):
            return
        try:
            self.error = ""
            for clave in claves:
                if not self.instalado(clave):
                    self._bajar(clave)
        except Exception as e:
            self.error = tr("No se pudo descargar «{que}»: {error}", que=titulo(self.bajando), error=e)
            log.error(self.error)
        finally:
            self.bajando = ""
            self._una.release()

    def _bajar(self, clave):
        import certifi
        m = CATALOGO[clave]
        self.bajando, self.progreso = clave, 0
        paquete = self.carpeta / (m["nombre"] + ".parte")
        provisional = self.carpeta / (m["nombre"] + ".provisional")
        contexto = ssl.create_default_context()
        contexto.load_verify_locations(certifi.where())
        huella, leido = hashlib.sha256(), 0
        try:
            with urllib.request.urlopen(BASE + m["ruta"] + m["nombre"] + ".tar.bz2", timeout=60,
                                        context=contexto) as r, open(paquete, "wb") as f:
                total = int(r.headers.get("Content-Length") or m["megas"] * 1_000_000)
                while trozo := r.read(1 << 18):
                    f.write(trozo)
                    huella.update(trozo)
                    leido += len(trozo)
                    self.progreso = min(95, int(95 * leido / total))
            if huella.hexdigest() != m["sha256"]:
                raise RuntimeError(tr("la descarga está dañada; vuelve a intentarlo"))
            shutil.rmtree(provisional, ignore_errors=True)
            with tarfile.open(paquete, "r:bz2") as t:
                t.extractall(provisional, filter="data")
            shutil.rmtree(self.ruta(clave), ignore_errors=True)
            (provisional / m["nombre"]).replace(self.ruta(clave))
        finally:
            paquete.unlink(missing_ok=True)
            shutil.rmtree(provisional, ignore_errors=True)
