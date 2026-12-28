"""Orden 'ch9': arranca el monitor o ejecuta una tarea suelta."""
import argparse
import getpass
import logging
import os
import signal
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from logging.handlers import RotatingFileHandler

from . import __version__, paquete, sistema
from .almacen import Almacen
from .audio import Escucha, dispositivos
from .ptt import puertos
from .avisos import Avisador
from .config import Config, carpeta_datos, lengua_guardada
from .palabras import buscar
from .servidor import App, Servidor
from .emision import Emisor
from .modelos import RECONOCEDORES, Modelos, reconocedor, titulo
from .textos import tr, usar
from .voz import Locutor, Reconocedor, Transcriptor


def preparar_registro(carpeta, detalle):
    fichero = RotatingFileHandler(carpeta / "ch9.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8")
    logging.basicConfig(level=logging.DEBUG if detalle else logging.INFO,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
                        handlers=[fichero] + ([logging.StreamHandler()] if sys.stderr else []))


def ip_local():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("192.0.2.1", 9))     # no envía nada: solo elige la interfaz
            return s.getsockname()[0]
        except OSError:
            return "IP"


def abrir_web(url):
    if sistema.movil:
        return
    if sys.platform == "darwin":
        subprocess.run(["/usr/bin/open", url], check=False)
    else:
        webbrowser.open(url)


def ya_en_marcha(url) -> bool:
    """¿Lo que ocupa el puerto es otro CH9?"""
    try:
        with urllib.request.urlopen(url + "api/estado", timeout=3) as r:
            return b'"arranque"' in r.read()
    except OSError:
        return False


en_marcha = None        # la App actual, para el icono de la barra de menús de macOS


def monitor(config, abrir_navegador):
    """Arranca CH9 y, si se ha cargado un .zip, lo vuelve a arrancar con lo nuevo."""
    while (fin := _sesion(config, abrir_navegador)) == "reiniciar":
        paquete.aplicar(config.carpeta)
        config, abrir_navegador = Config(config.carpeta), False
    return fin


def _sesion(config, abrir_navegador):
    global en_marcha
    datos = config.carpeta
    almacen = Almacen(datos, lambda: config["conversacion_min"])
    modelos, escucha = Modelos(datos), Escucha(config, almacen)
    m = sistema.movil
    if m:
        m.config = config
        escucha.abrir = lambda: m.microfono(config["dispositivo"])
    app = App(config, almacen, modelos, escucha, Transcriptor(config, almacen, modelos),
              Avisador(config, almacen, datos), Emisor(config, almacen, escucha, Locutor(modelos)))
    url = f"http://localhost:{config['puerto']}/"
    try:
        web = Servidor(app)
    except OSError as e:
        almacen.cerrar()
        if ya_en_marcha(url):       # abrirlo dos veces solo enseña el que ya estaba
            print(tr("CH9 ya estaba en marcha: {url}", url=url))
            if abrir_navegador:
                abrir_web(url)
            return 0
        logging.getLogger("ch9").error(tr("No se puede usar el puerto {puerto}: {error}", puerto=config["puerto"], error=e))
        return 1
    en_marcha = app
    app.arrancar()
    threading.Thread(target=web.serve_forever, daemon=True).start()
    app.web = True
    print("\n" + tr("CH9 {version} en marcha: {url}", version=__version__, url=url))
    if config["red_local"]:
        print(tr("Desde otro equipo: {url}", url=f"http://{ip_local()}:{config['puerto']}/?clave={config['clave']}"))
    print(tr("Pulsa Ctrl+C para salir.") + "\n")
    if abrir_navegador:
        abrir_web(url)
    if threading.current_thread() is threading.main_thread():
        for s in (signal.SIGINT, signal.SIGTERM):
            signal.signal(s, lambda *_: app.fin.set())
    while not app.fin.wait(0.5):
        pass
    print(tr("Cerrando..."))
    web.shutdown()
    web.server_close()
    app.cerrar()
    almacen.cerrar()
    return "reiniciar" if app.reiniciar else 0


def descargar(modelos, claves):
    hilo = threading.Thread(target=modelos.descargar, args=(claves,))
    hilo.start()
    while hilo.is_alive():
        if modelos.bajando:
            print(f"\r{titulo(modelos.bajando)}: {modelos.progreso} %   ", end="", flush=True)
        time.sleep(0.5)
    print("\n" + (modelos.error or tr("Modelos listos.")))
    return 1 if modelos.error else 0


def main(argumentos=None):
    usar(lengua_guardada())
    p = argparse.ArgumentParser(prog="ch9", description=tr("Monitor de emergencias por radio"))
    p.add_argument("--version", action="version", version=__version__)
    p.add_argument("--detalle", action="store_true", help=tr("registro detallado"))
    p.add_argument("--sin-navegador", action="store_true", help=tr("no abrir la web al arrancar"))
    p.add_argument("--red-local", choices=("si", "no"), help=tr("abrir la web a otros equipos (con clave)"))
    sub = p.add_subparsers(dest="orden")
    sub.add_parser("dispositivos", help=tr("lista las entradas de sonido"))
    s = sub.add_parser("modelo", help=tr("descarga los modelos de voz"))
    s.add_argument("nombre", nargs="?", choices=list(RECONOCEDORES))
    s = sub.add_parser("probar", help=tr("transcribe un WAV y busca las palabras"))
    s.add_argument("wav", nargs="+")
    s = sub.add_parser("restaurar", help=tr("recupera la identidad de Delta Chat desde una copia"))
    s.add_argument("copia")
    sub.add_parser("cambiar-cuenta", help=tr("cuenta nueva con la misma identidad"))
    a = p.parse_args(argumentos)

    if sys.stdout and sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if a.orden is None:
        paquete.aplicar(carpeta_datos())       # por si se cerró justo al cargar un .zip
    config = Config(carpeta_datos())
    preparar_registro(config.carpeta, a.detalle)
    if a.red_local:
        config.cambiar({"red_local": a.red_local == "si"})

    if a.orden is None:
        if os.environ.get("CH9_APP") == "macos":
            from . import mac
            return mac.ejecutar(lambda: monitor(config, not a.sin_navegador), config)
        return monitor(config, not a.sin_navegador)
    if a.orden == "dispositivos":
        d = dispositivos()
        for nombre, lista in ((tr("Entradas"), d["entradas"]), (tr("Salidas"), d["salidas"]),
                              (tr("Puertos para el PTT"), [f"{x['nombre']}: {x['puerto']}" for x in puertos()])):
            print(f"{nombre}:\n  " + ("\n  ".join(lista) or tr("ninguna")))
        return 0
    if a.orden in ("modelo", "probar"):
        modelos = Modelos(config.carpeta)
        if a.orden == "modelo":
            if a.nombre:
                config.cambiar({"modelo": a.nombre})
            return descargar(modelos, modelos.necesarios(config))
        nombre, motor = reconocedor(config), Reconocedor(modelos)
        if not modelos.instalado(nombre) and descargar(modelos, [nombre]):
            return 1
        for f in a.wav:
            inicio = time.monotonic()
            texto = motor.transcribir(f, nombre)
            print(f"{f} ({time.monotonic() - inicio:.1f} s)\n  {tr('Texto')}: {texto or tr('(sin voz reconocible)')}"
                  f"\n  {tr('Alertas')}: {', '.join(buscar(texto, config['palabras'])) or tr('ninguna')}")
        return 0

    avisador = Avisador(config, Almacen(config.carpeta), config.carpeta)
    try:
        avisador.conectar()
        if a.orden == "restaurar":
            avisador.restaurar(a.copia, getpass.getpass(tr("Frase de la identidad") + ": "))
            print(tr("Identidad recuperada. Contacto: {quien}", quien=avisador.destino or "-"))
        else:
            avisador.cambiar_cuenta()
            print(tr("Cuenta cambiada. Haz una copia nueva desde la web."))
        return 0
    except Exception as e:
        print(tr("No se pudo: {error}", error=e) + "\n" + tr("(CH9 tiene que estar cerrado para usar esta orden)"))
        return 1
    finally:
        avisador.desconectar()
