"""Conmutación de la radio: VOX, puerto serie (RTS/DTR) o rigctld de Hamlib.

Es el sistema de RadioChat (nucleo/ptt.py, https://github.com/maxlinux2000/RadioChat, GPL-3.0),
pasado de asyncio a hilos."""
import socket
import sys
import threading
from pathlib import Path

from .textos import tr

TIPOS, LINEAS = ("vox", "serie", "rigctld"), ("rts", "dtr", "ambas")
AJUSTES = ("ptt", "ptt_puerto", "ptt_linea", "rigctld")


class PTT:
    def __init__(self, tipo, puerto, linea, rig):
        self.tipo, self.puerto, self.linea, self.rig = tipo, puerto, linea, rig
        self.serie, self.cerrojo = None, threading.Lock()

    def pon(self, activo):
        with self.cerrojo:
            if self.tipo == "serie":
                self._serie(activo)
            elif self.tipo == "rigctld":
                self._rigctld(activo)

    def _serie(self, activo):
        import serial
        if self.serie is None:
            if not self.puerto:
                raise RuntimeError(tr("elige el puerto del PTT en el panel de control"))
            s = serial.Serial()
            s.port = self.puerto
            s.rts = s.dtr = False               # se abre en reposo
            try:
                s.open()
            except serial.SerialException as e:
                if "ermission" in str(e):
                    raise RuntimeError(
                        tr("sin permiso para usar {puerto}: ejecuta permisos-usb.sh", puerto=self.puerto)
                        if sys.platform.startswith("linux") else
                        tr("{puerto} lo está usando otro programa", puerto=self.puerto)) from e
                raise RuntimeError(tr("no se encuentra {puerto}, ¿está enchufada la interfaz?", puerto=self.puerto)) from e
            self.serie = s
        try:
            for linea in ("rts", "dtr") if self.linea == "ambas" else (self.linea,):
                setattr(self.serie, linea, activo)
        except OSError as e:                    # se ha desenchufado: la próxima vez se vuelve a abrir
            self._cierra()
            raise RuntimeError(tr("la interfaz USB no responde, ¿está enchufada?")) from e

    def _rigctld(self, activo):
        host, _, puerto = self.rig.partition(":")
        with socket.create_connection((host, int(puerto or 4532)), 3) as s:
            s.sendall(b"T 1\n" if activo else b"T 0\n")
            r = s.makefile("rb").readline().decode(errors="replace").strip()
        if r != "RPRT 0":
            raise RuntimeError(tr("rigctld respondió: {r}", r=r or "-"))

    def _cierra(self):
        s, self.serie = self.serie, None
        if s:
            try:
                s.close()                       # al cerrarse, el sistema baja RTS y DTR
            except OSError:
                pass

    def cierra(self):
        with self.cerrojo:
            self._cierra()


def puertos():
    """[{puerto, nombre}]. by-id no cambia al enchufar en otro orden, y ttyUSB0 sí. Dos adaptadores
    iguales comparten by-id: by-path los separa."""
    try:
        from serial.tools import list_ports
    except ImportError:
        return []
    fijos = {str(x.resolve()): str(x) for c in ("by-path", "by-id") for x in Path("/dev/serial", c).glob("*")}
    return [{"puerto": fijos.get(p.device, p.device), "nombre": f"{p.device} ({p.description})"}
            for p in list_ports.comports()
            if p.vid or sys.platform in ("win32", "darwin") or "USB" in p.device or "ACM" in p.device]
