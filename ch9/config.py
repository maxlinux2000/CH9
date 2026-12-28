"""Rutas y ajustes. Los ajustes se guardan en un JSON legible."""
import json
import os
import secrets
import sys
import threading
from pathlib import Path

from .ptt import LINEAS, TIPOS
from .textos import IDIOMAS, PALABRAS, tr, usar

POR_DEFECTO = {
    "lengua": "",               # de la interfaz y los avisos; vacío = la elige la web al abrirse
    "estacion": "CH9",
    "palabras": PALABRAS["es"],
    "canal": "9",               # el que se vigila: 9 en CB, 7 en PMR 446
    "dispositivo": "",          # vacío = entrada predeterminada del sistema
    "umbral_db": -40.0,         # nivel a partir del cual se graba
    "silencio_s": 1.5,          # silencio que da por terminado un mensaje
    "minimo_s": 0.3,            # se descarta lo más corto (chasquidos)
    "maximo_s": 30.0,           # se corta y se sigue grabando sin perder nada
    "modelo": "",               # vacío = se elige según la memoria del equipo
    "servidor": "nine.testrun.org",
    "latido_horas": 0,          # 0 = sin mensaje periódico de "todo bien"
    "dias_audio": 30,
    "conversacion_min": 5.0,    # silencio que separa dos conversaciones
    "seguir": True,             # tras una alerta, enviar también lo que siga
    "idioma": "es",             # de la voz sintética
    "emitir_auto": True,        # False = cada respuesta espera el visto bueno en la web
    "salida": "",               # vacío = salida predeterminada del sistema
    "nivel_tx": 60,
    "ptt": "vox",               # vox | serie | rigctld
    "ptt_puerto": "",
    "ptt_linea": "rts",         # rts | dtr | ambas
    "rigctld": "127.0.0.1:4532",
    "volumen_movil": 80,        # solo Android: volumen multimedia mientras se emite
    "vox_tono_ms": 500,         # pitido que abre el VOX antes del mensaje
    "vox_hz": 1000,
    "caduca_min": 15,           # una respuesta más vieja no se emite sola
    "tx_maximo_s": 60,          # se parte en trozos, dejando escuchar entre ellos
    "fondo": "dibujos",         # dibujos | imagen | liso
    "asistente_hecho": False,
    "puerto": 8909,
    "red_local": False,         # True = la web se abre también a otros equipos
    "clave": "",
}
LIMITES = {
    "umbral_db": (-90, 0), "silencio_s": (0.3, 10), "minimo_s": (0.1, 10),
    "maximo_s": (5, 120), "latido_horas": (0, 720), "dias_audio": (1, 3650),
    "puerto": (1024, 65535), "conversacion_min": (0.5, 120), "nivel_tx": (1, 100), "volumen_movil": (10, 100),
    "vox_tono_ms": (0, 3000), "vox_hz": (300, 2500), "caduca_min": (1, 1440), "tx_maximo_s": (10, 180),
}


def carpeta_datos() -> Path:
    programa = Path(__file__).resolve().parent.parent
    if os.environ.get("CH9_DATOS"):
        return Path(os.environ["CH9_DATOS"]).expanduser().resolve()
    if (programa / "portable.txt").exists():        # versión portable: todo en su carpeta
        return programa / "datos"
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home()))
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    return base / "CH9"


def lengua_guardada() -> str:
    """Para la ayuda de la línea de órdenes, antes de cargar nada."""
    try:
        return json.loads((carpeta_datos() / "ajustes.json").read_text(encoding="utf-8")).get("lengua", "es")
    except (OSError, ValueError):
        return "es"


class Config:
    def __init__(self, carpeta: Path):
        self.carpeta = Path(carpeta)
        self.carpeta.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.fichero = self.carpeta / "ajustes.json"
        self._cerrojo = threading.Lock()
        self._datos = dict(POR_DEFECTO)
        if self.fichero.exists():
            guardado = json.loads(self.fichero.read_text(encoding="utf-8"))
            self._datos.update({k: v for k, v in guardado.items() if k in POR_DEFECTO})
            self._datos["lengua"] = guardado.get("lengua", "es")     # hasta la 0.3 solo había español
        if not self._datos["clave"]:
            self._datos["clave"] = secrets.token_urlsafe(12)
            self._guardar(self._datos)
        usar(self._datos["lengua"])

    def __getitem__(self, clave):
        return self._datos[clave]

    def todo(self):
        return dict(self._datos)

    def cambiar(self, cambios: dict):
        """Valida y guarda. Lanza ValueError sin tocar nada si algo no es válido."""
        nuevos = {}
        for clave, valor in cambios.items():
            if clave not in POR_DEFECTO or clave == "clave":
                raise ValueError(tr("Ajuste desconocido: {clave}", clave=clave))
            base = POR_DEFECTO[clave]
            if clave == "palabras":
                if isinstance(valor, str):
                    valor = valor.replace("\n", ",").split(",")
                if not isinstance(valor, list):
                    raise ValueError(tr("La lista de palabras no es válida"))
                valor = list(dict.fromkeys(str(p).strip() for p in valor if str(p).strip()))
                if not any(c.isalnum() for p in valor for c in p):
                    raise ValueError(tr("Pon al menos una palabra de alerta"))
            elif isinstance(base, bool):
                if not isinstance(valor, bool):
                    raise ValueError(tr("Valor no válido en {clave}", clave=clave))
            elif isinstance(base, (int, float)):
                try:
                    valor = type(base)(valor)
                except (TypeError, ValueError):
                    raise ValueError(tr("{clave} tiene que ser un número", clave=clave)) from None
                menor, mayor = LIMITES[clave]
                if not menor <= valor <= mayor:
                    raise ValueError(tr("{clave} tiene que estar entre {menor} y {mayor}",
                                        clave=clave, menor=menor, mayor=mayor))
            elif clave == "fondo" and valor not in ("dibujos", "imagen", "liso"):
                raise ValueError(tr("Fondo desconocido"))
            elif clave in ("ptt", "ptt_linea") and valor not in (TIPOS if clave == "ptt" else LINEAS):
                raise ValueError(tr("Valor no válido en {clave}", clave=clave))
            elif clave == "canal" and not 0 < len(valor) <= 12:
                raise ValueError(tr("Valor no válido en {clave}", clave=clave))
            elif clave == "lengua" and valor not in ("", *IDIOMAS):
                raise ValueError(tr("Idioma desconocido"))
            else:
                valor = str(valor).strip()[:200]
            nuevos[clave] = valor
        with self._cerrojo:
            datos = {**self._datos, **nuevos}
            self._guardar(datos)
            self._datos = datos
        usar(datos["lengua"])

    def _guardar(self, datos):
        temporal = self.fichero.with_suffix(".tmp")
        temporal.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
        os.chmod(temporal, 0o600)
        os.replace(temporal, self.fichero)
