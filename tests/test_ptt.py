"""PTT por puerto serie y por rigctld, con aparatos de mentira."""
import socketserver, sys, threading, time, types
import numpy as np
import pytest
from ch9.almacen import Almacen
from ch9.audio import buscar_dispositivo
from ch9.config import Config
from ch9.emision import Emisor
from ch9.ptt import PTT

L = []


class SerialException(OSError): pass


class Serial:
    falla = False
    def __init__(s): s.__dict__.update(abierto=False, port=None)
    def __setattr__(s, k, v):
        if k in ("rts", "dtr"):
            if s.falla: raise OSError(5, "Input/output error")
            L.append((k, bool(v), s.abierto))
        s.__dict__[k] = v
    def open(s):
        if s.port == "/dev/no": raise SerialException("could not open port: No such file")
        if s.port == "/dev/mio": raise SerialException("Permission denied")
        s.__dict__["abierto"] = True
    def close(s): L.append("cierra")


@pytest.fixture(autouse=True)
def serie(monkeypatch):
    m = types.ModuleType("serial"); m.Serial, m.SerialException = Serial, SerialException
    monkeypatch.setitem(sys.modules, "serial", m); L.clear(); Serial.falla = False


@pytest.mark.parametrize("linea,k", [("rts", ["rts"]), ("dtr", ["dtr"]), ("ambas", ["rts", "dtr"])])
def test_lineas(linea, k):
    p = PTT("serie", "/dev/x", linea, ""); p.pon(True); p.pon(False); p.cierra()
    assert {x[:2] for x in L[:2]} == {("rts", False), ("dtr", False)} and not L[0][2]     # se abre en reposo
    assert L[2:] == [(x, True, True) for x in k] + [(x, False, True) for x in k] + ["cierra"]


def test_avisa_de_los_fallos():
    for puerto, texto in (("/dev/no", "no se encuentra"), ("/dev/mio", "permi" if sys.platform == "linux" else "otro programa"), ("", "elige")):
        with pytest.raises(RuntimeError, match=texto): PTT("serie", puerto, "rts", "").pon(True)
    p = PTT("serie", "/dev/x", "rts", ""); p.pon(False); Serial.falla = True
    with pytest.raises(RuntimeError, match="no responde"): p.pon(True)
    assert p.serie is None


def test_rigctld():
    dicho, contesta = [], [b"RPRT 0\n"]
    class H(socketserver.StreamRequestHandler):
        def handle(self): dicho.append(self.rfile.readline()); self.wfile.write(contesta[0])
    with socketserver.TCPServer(("127.0.0.1", 0), H) as s:
        threading.Thread(target=s.serve_forever, daemon=True).start()
        p = PTT("rigctld", "", "rts", f"127.0.0.1:{s.server_address[1]}"); p.pon(True); p.pon(False)
        contesta[0] = b"RPRT -5\n"
        with pytest.raises(RuntimeError, match="RPRT -5"): p.pon(True)
        s.shutdown()
    assert dicho[:2] == [b"T 1\n", b"T 0\n"]


@pytest.fixture
def emisor(tmp_path):
    c = Config(tmp_path); c.cambiar({"ptt": "serie", "ptt_puerto": "/dev/x"})
    suena = []
    def reproducir(x, fs, salida, parar):
        suena.append((len(x) / fs, L[-1])); return True
    e = Emisor(c, Almacen(tmp_path), types.SimpleNamespace(muda_hasta=0.0), None, reproducir=reproducir)
    e.suena = suena
    return e


VOZ = np.full(2400, .5, np.float32)


def test_se_pulsa_antes_y_se_suelta_despues(emisor):
    assert emisor._sonar(VOZ, 24000)
    assert emisor.suena[0][1] == ("rts", True, True) and L[-1] == ("rts", False, True) and not emisor.emitiendo
    assert 0 < emisor.escucha.muda_hasta - time.monotonic() <= .4
    emisor.config.cambiar({"ptt": "vox"}); n = len(L); emisor._sonar(VOZ, 24000)
    assert L[n:] == ["cierra"]                              # al cambiar de sistema se libera el puerto


def test_siempre_se_suelta(emisor):
    def rompe(*a): raise RuntimeError("se quitó la tarjeta")
    emisor.reproducir = rompe; emisor.probar("tono")
    assert "se quitó" in emisor.error and L[-1] == ("rts", False, True)
    def desenchufa(*a): Serial.falla = True; return True
    emisor.reproducir = desenchufa; emisor.probar("tono")
    assert "Revisa la radio" in emisor.peligro and L[-1] == "cierra"
    Serial.falla = False; emisor.probar("ptt"); assert not emisor.peligro and L[-1] == ("rts", False, True)


def test_sonido_atascado(emisor, monkeypatch):
    monkeypatch.setattr("ch9.emision.MARGEN_PTT_S", 0)
    visto = []
    def atasca(x, fs, s, parar): time.sleep(len(x) / fs + .3); visto.append(L[-1]); return not parar.is_set()
    emisor.reproducir = atasca
    assert emisor._sonar(VOZ, 24000) is False and visto == [("rts", False, True)]


def test_tarjetas_que_cambian_de_numero():
    t = [dict(num=3, clave="USB Audio (USB 1-2) [ALSA]", viejo="USB Audio: - (hw:2,0) [ALSA]", input=1, output=2),
         dict(num=5, clave="USB Audio (USB 1-3) [ALSA]", viejo="USB Audio: - (hw:1,0) [ALSA]", input=1, output=2)]
    assert buscar_dispositivo("USB Audio (USB 1-3) [ALSA]", "input", t) == 5
    assert buscar_dispositivo("USB Audio: - (hw:7,0) [ALSA]", "input", t[:1]) == 3      # guardada por la 0.4
    assert buscar_dispositivo("USB Audio: - (hw:1,0) [ALSA]", "input", t) == 5
    with pytest.raises(RuntimeError): buscar_dispositivo("USB Audio (USB 1-9) [ALSA]", "input", t)      # duda: no se adivina


def test_guardar_el_panel_entero(tmp_path):
    from ch9.config import POR_DEFECTO
    c = Config(tmp_path); c.cambiar({k: v for k, v in POR_DEFECTO.items() if k not in ("clave", "asistente_hecho")})
    for malo in ({"ptt": "x"}, {"ptt_linea": "x"}, {"canal": ""}, {"volumen_movil": 101}):
        with pytest.raises(ValueError): c.cambiar(malo)
