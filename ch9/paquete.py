"""Exportar todo a un .zip y volver a cargarlo.

La carga se hace en dos tiempos: primero se comprueba y se deja preparada en
'pendiente'; al reiniciar CH9 se cambia de golpe. Si algo falla antes, no se toca
nada, y lo que había queda en 'anterior'."""
import json
import re
import shutil
import sqlite3
import time
import zipfile
from pathlib import Path

from . import __version__
from .almacen import Almacen
from .config import POR_DEFECTO, Config
from .ptt import AJUSTES
from .textos import tr

FORMATO = 1
NOMBRE = re.compile(r"CH9_\d{8}_\d{2}-\d{2}\.zip")
# Propios de cada equipo: ni se exportan ni se cambian al cargar.
LOCALES = ("clave", "puerto", "red_local", "asistente_hecho", "volumen_movil",
           "canal", "dispositivo", "salida") + AJUSTES
FONDO = "fondo.img"
PERMITIDOS = re.compile(r"(manifiesto\.json|ajustes\.json|ch9\.db|fondo\.img|identidad/[\w.-]+\.tar|"
                        r"audios/[\w-]+\.wav|registro/\d{4}-\d\d-\d\d\.txt)")
PIEZAS = ("ch9.db", "audios", "registro", FONDO, "ajustes.json", "deltachat")


def _rehacer(carpeta: Path) -> Path:
    shutil.rmtree(carpeta, ignore_errors=True)
    carpeta.mkdir(parents=True, mode=0o700)
    return carpeta


def exportar(config, almacen, avisador, frase="") -> Path:
    """Crea el .zip. La identidad de Delta Chat solo entra si hay frase que la proteja."""
    destino = _rehacer(config.carpeta / "exportado")
    trabajo = _rehacer(config.carpeta / "temporales" / "exportar")
    try:
        identidad = avisador.copia(frase, trabajo) if frase else None
        almacen.copiar_base(trabajo / "ch9.db")
        ajustes = {k: v for k, v in config.todo().items() if k not in LOCALES}
        manifiesto = {"formato": FORMATO, "version": __version__, "fecha": time.time(),
                      "identidad": bool(identidad)}
        final = destino / time.strftime("CH9_%Y%m%d_%H-%M.zip")
        parcial = destino / "parcial"
        with zipfile.ZipFile(parcial, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as z:
            z.writestr("manifiesto.json", json.dumps(manifiesto))
            z.writestr("ajustes.json", json.dumps(ajustes, ensure_ascii=False, indent=2))
            z.write(trabajo / "ch9.db", "ch9.db")
            for carpeta, tipo in ((almacen.audios, "*.wav"), (almacen.registro, "*.txt")):
                for f in sorted(carpeta.glob(tipo)):
                    try:
                        z.write(f, f"{carpeta.name}/{f.name}")
                    except FileNotFoundError:
                        pass                    # se ha borrado mientras se exportaba
            if (config.carpeta / FONDO).exists():
                z.write(config.carpeta / FONDO, FONDO)
            if identidad:
                z.write(identidad, f"identidad/{identidad.name}")
        parcial.replace(final)
        return final
    finally:
        shutil.rmtree(trabajo, ignore_errors=True)


def _abrir(fichero):
    try:
        z = zipfile.ZipFile(fichero)
        m = json.loads(z.read("manifiesto.json"))
        if not isinstance(m, dict) or m.get("formato") != FORMATO:
            raise ValueError(tr("Este .zip es de una versión de CH9 que no conozco"))
    except (zipfile.BadZipFile, KeyError, UnicodeDecodeError, json.JSONDecodeError):
        raise ValueError(tr("Este fichero no es una exportación de CH9")) from None
    nombres = z.namelist()
    if len(nombres) != len(set(nombres)) or not all(PERMITIDOS.fullmatch(n) for n in nombres) \
            or not {"ch9.db", "ajustes.json"} <= set(nombres):
        raise ValueError(tr("El .zip contiene ficheros que no son de CH9 o le faltan"))
    return z, m


def examinar(fichero) -> dict:
    """Lo que hay dentro, para enseñarlo antes de cargarlo."""
    z, m = _abrir(fichero)
    with z:
        nombres = z.namelist()
        return {"fecha": float(m.get("fecha") or 0), "version": str(m.get("version", ""))[:20],
                "audios": sum(n.startswith("audios/") for n in nombres),
                "identidad": any(n.startswith("identidad/") for n in nombres)}


def preparar(fichero, config, avisador, frase=""):
    """Comprueba el .zip entero y lo deja listo para el próximo arranque."""
    z, _ = _abrir(fichero)
    pendiente = _rehacer(config.carpeta / "pendiente")
    try:
        with z:
            if sum(i.file_size for i in z.infolist()) > shutil.disk_usage(pendiente).free * 0.9:
                raise ValueError(tr("No hay espacio en el disco para cargarlo"))
            try:
                z.extractall(pendiente)         # comprueba también la suma de cada fichero
            except (zipfile.BadZipFile, OSError, EOFError) as e:
                raise ValueError(tr("El .zip está dañado: {error}", error=e)) from None
        for c in ("audios", "registro"):
            (pendiente / c).mkdir(exist_ok=True)
        copias = list((pendiente / "identidad").glob("*.tar"))
        con_identidad = bool(copias and frase)
        if con_identidad:
            avisador.importar_en(pendiente / "deltachat", copias[0], frase)
        shutil.rmtree(pendiente / "identidad", ignore_errors=True)
        _revisar_base(pendiente, con_identidad, config.carpeta)
        _mezclar_ajustes(pendiente, config)
        _rehacer(config.carpeta / "anterior")
        (pendiente / "LISTO").touch()
        return con_identidad
    except Exception:
        shutil.rmtree(pendiente, ignore_errors=True)
        raise


def _revisar_base(pendiente, con_identidad, actual):
    try:
        a = Almacen(pendiente)
    except sqlite3.DatabaseError:
        raise ValueError(tr("La base de datos del .zip está dañada")) from None
    try:
        a.tras_importar(None if con_identidad else actual / "ch9.db")
    except sqlite3.DatabaseError:
        raise ValueError(tr("La base de datos del .zip está dañada")) from None
    finally:
        a.cerrar()


def _mezclar_ajustes(pendiente, config):
    try:
        traidos = json.loads((pendiente / "ajustes.json").read_text(encoding="utf-8"))
    except ValueError:
        traidos = {}
    (pendiente / "ajustes.json").write_text(json.dumps(config.todo()), encoding="utf-8")
    nuevos = Config(pendiente)
    for clave, valor in traidos.items() if isinstance(traidos, dict) else ():
        if clave in POR_DEFECTO and clave not in LOCALES:
            try:
                nuevos.cambiar({clave: valor})
            except ValueError:
                pass                            # un valor raro no impide cargar el resto


def aplicar(carpeta: Path) -> bool:
    """Al arrancar: cambia lo actual por lo preparado. Si se corta a mitad, se retoma."""
    pendiente, anterior = carpeta / "pendiente", carpeta / "anterior"
    if not (pendiente / "LISTO").exists():
        shutil.rmtree(pendiente, ignore_errors=True)
        return False
    anterior.mkdir(exist_ok=True, mode=0o700)
    for pieza in PIEZAS:
        if (pendiente / pieza).exists():
            if (carpeta / pieza).exists():
                (carpeta / pieza).replace(anterior / pieza)
            (pendiente / pieza).replace(carpeta / pieza)
    shutil.rmtree(pendiente)
    return True
