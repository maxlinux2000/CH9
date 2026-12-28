"""Orden 'ch9': arranca el monitor o ejecuta una tarea suelta."""
import argparse
import getpass
import logging
import signal
import socket
import sys
import threading
import time
import webbrowser
from logging.handlers import RotatingFileHandler

from . import __version__, paquete
from .almacen import Almacen
from .audio import Escucha, dispositivos
from .avisos import Avisador
from .config import Config, carpeta_datos
from .palabras import buscar
from .servidor import App, Servidor
from .emision import Emisor
from .modelos import CATALOGO, RECONOCEDORES, Modelos, reconocedor
from .voz import Locutor, Reconocedor, Transcriptor


def preparar_registro(carpeta, detalle):
    fichero = RotatingFileHandler(carpeta / "ch9.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8")
    logging.basicConfig(level=logging.DEBUG if detalle else logging.INFO,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
                        handlers=[fichero, logging.StreamHandler()])


def ip_local():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("192.0.2.1", 9))     # no envía nada: solo elige la interfaz
            return s.getsockname()[0]
        except OSError:
            return "IP-DE-ESTE-EQUIPO"


def monitor(config, abrir_navegador):
    """Arranca CH9 y, si se ha cargado un .zip, lo vuelve a arrancar con lo nuevo."""
    while (fin := _sesion(config, abrir_navegador)) == "reiniciar":
        paquete.aplicar(config.carpeta)
        config, abrir_navegador = Config(config.carpeta), False
    return fin


def _sesion(config, abrir_navegador):
    datos = config.carpeta
    almacen = Almacen(datos, lambda: config["conversacion_min"])
    modelos, escucha = Modelos(datos), Escucha(config, almacen)
    app = App(config, almacen, modelos, escucha, Transcriptor(config, almacen, modelos),
              Avisador(config, almacen, datos), Emisor(config, almacen, escucha, Locutor(modelos)))
    try:
        web = Servidor(app)
    except OSError as e:
        print(f"No se puede usar el puerto {config['puerto']}: ¿ya está CH9 en marcha? ({e})")
        return 1
    app.arrancar()
    threading.Thread(target=web.serve_forever, daemon=True).start()
    url = f"http://localhost:{config['puerto']}/"
    print(f"\nCH9 {__version__} en marcha: {url}")
    if config["red_local"]:
        print(f"Desde otro equipo: http://{ip_local()}:{config['puerto']}/?clave={config['clave']}")
    print("Pulsa Ctrl+C para salir.\n")
    if abrir_navegador:
        webbrowser.open(url)
    for s in (signal.SIGINT, signal.SIGTERM):
        signal.signal(s, lambda *_: app.fin.set())
    while not app.fin.wait(0.5):
        pass
    print("Cerrando...")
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
            print(f"\r{CATALOGO[modelos.bajando]['titulo']}: {modelos.progreso} %   ", end="", flush=True)
        time.sleep(0.5)
    print("\n" + (modelos.error or "Modelos listos."))
    return 1 if modelos.error else 0


def main(argumentos=None):
    p = argparse.ArgumentParser(prog="ch9", description="Monitor de emergencias del canal 9")
    p.add_argument("--version", action="version", version=__version__)
    p.add_argument("--detalle", action="store_true", help="registro detallado")
    p.add_argument("--sin-navegador", action="store_true", help="no abrir la web al arrancar")
    p.add_argument("--red-local", choices=("si", "no"), help="abrir la web a otros equipos (con clave)")
    sub = p.add_subparsers(dest="orden")
    sub.add_parser("dispositivos", help="lista las entradas de sonido")
    s = sub.add_parser("modelo", help="descarga los modelos de voz")
    s.add_argument("nombre", nargs="?", choices=list(RECONOCEDORES))
    s = sub.add_parser("probar", help="transcribe un WAV y busca las palabras")
    s.add_argument("wav", nargs="+")
    s = sub.add_parser("restaurar", help="recupera la identidad de Delta Chat desde una copia")
    s.add_argument("copia")
    sub.add_parser("cambiar-cuenta", help="cuenta nueva con la misma identidad")
    a = p.parse_args(argumentos)

    if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if a.orden is None:
        paquete.aplicar(carpeta_datos())       # por si se cerró justo al cargar un .zip
    config = Config(carpeta_datos())
    preparar_registro(config.carpeta, a.detalle)
    if a.red_local:
        config.cambiar({"red_local": a.red_local == "si"})

    if a.orden is None:
        return monitor(config, not a.sin_navegador)
    if a.orden == "dispositivos":
        for titulo, lista in dispositivos().items():
            print(f"{titulo.capitalize()}:\n  " + ("\n  ".join(lista) or "ninguna"))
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
            print(f"{f} ({time.monotonic() - inicio:.1f} s)\n  Texto:   {texto or '(sin voz)'}"
                  f"\n  Alertas: {', '.join(buscar(texto, config['palabras'])) or 'ninguna'}")
        return 0

    avisador = Avisador(config, Almacen(config.carpeta), config.carpeta)
    try:
        avisador.conectar()
        if a.orden == "restaurar":
            avisador.restaurar(a.copia, getpass.getpass("Frase de la copia: "))
            print("Identidad recuperada. Destinatario:", avisador.destino or "ninguno")
        else:
            avisador.cambiar_cuenta()
            print("Cuenta cambiada. Haz una copia nueva desde la web.")
        return 0
    except Exception as e:
        print(f"No se pudo: {e}\n(CH9 tiene que estar cerrado para usar esta orden)")
        return 1
    finally:
        avisador.desconectar()
