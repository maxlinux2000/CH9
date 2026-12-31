"""El motor de Android sobre un teléfono de mentira."""
import threading
import numpy as np
import pytest
from ch9 import android, sistema
from ch9.almacen import Almacen
from ch9.audio import comprimir, guardar_wav
from ch9.config import Config
from ch9.servidor import Peticion


class Puente:
    def __init__(self, bloques=()): self.bloques, self.abiertos, self.dicho, self.vueltas = list(bloques), 0, [], 0
    def abre(self, n): self.abiertos += 1; return self.abiertos < 9
    def lee(self): return self.bloques.pop(0) if self.bloques else None
    def cierra(self): pass
    def hayVoz(self, i): self.dicho.append(i); return i == "es-ES"
    def sintetiza(self, t, i, f): guardar_wav(__import__("pathlib").Path(f), np.ones(100, np.int16), 22050); return True
    def suena(self, pcm, fs, s, v): self.pcm = (len(pcm), fs, v); self.vueltas = 3
    def sonando(self): self.vueltas -= 1; return self.vueltas > 0
    def calla(self): self.callado = True
    error = ""
    def fallo(self): return self.error
    def cables(self, salida): self.dicho.append("cables"); return '{"entrada": true, "salida": false, "detalle": "E3"}'
    def comprime(self, a, b): return False


@pytest.fixture
def movil(tmp_path, monkeypatch):
    m = android.Movil(Puente(), "/x", tmp_path); monkeypatch.setattr(sistema, "movil", m); return m


def test_reduce_sin_saltos():
    t = np.arange(48000); x = (8000 * np.sin(2 * np.pi * 1000 * t / 48000)).astype(np.int16)
    r = android.Reductor(); y = np.concatenate([r(x[i:i + 1441]) for i in range(0, 48000, 1441)])
    esp = 8000 * np.sin(2 * np.pi * 1000 * (np.arange(len(y)) / 16000 - 30 / 48000))
    assert abs(len(y) - 16000) <= 1 and np.abs(y - esp)[60:].max() < 60
    r = android.Reductor(); alto = (8000 * np.sin(2 * np.pi * 9500 * t / 48000)).astype(np.int16)
    assert np.abs(r(alto))[60:].max() < 100                 # lo que no cabe en 16 kHz no se convierte en ruido


def test_cambiar_el_cable_no_corta_la_escucha(movil):
    b = np.zeros(1440, "<i2").tobytes(); movil.puente.bloques = [b, None, b, b]
    movil.puente.lee = lambda: movil.puente.bloques.pop(0) if movil.puente.bloques else None
    g = movil.microfono("").bloques(threading.Event())
    assert [len(next(g)) for _ in range(3)] == [480] * 3 and movil.puente.abiertos == 2
    with pytest.raises(RuntimeError): next(g)


def test_voz_y_emision(movil, tmp_path):
    x, fs = movil.decir("hola", "es"); assert len(x) == 100 and fs == 22050 and not list(tmp_path.glob("voz_*"))
    with pytest.raises(RuntimeError): movil.decir("hello", "en")
    movil.hay_voz("es"); assert movil.puente.dicho.count("es-ES") == 1
    assert movil.reproducir(np.zeros(240, np.float32), 24000, "", threading.Event()) and movil.puente.pcm == (480, 24000, 80)
    parar = threading.Event(); parar.set()
    assert not movil.reproducir(np.zeros(240, np.float32), 24000, "", parar) and movil.puente.callado
    guardar_wav(tmp_path / "a.wav", x, fs)
    with pytest.raises(RuntimeError): comprimir(tmp_path / "a.wav", tmp_path)       # avisos.py enviará el WAV


def test_ajustes_y_clave(movil, tmp_path):
    c = android.preparar(tmp_path / "n")
    assert (c["canal"], c["vox_tono_ms"], c["ptt"]) == ("7", 600, "vox")
    c.cambiar({"canal": "8", "ptt": "serie"}); c = android.preparar(tmp_path / "n"); assert (c["canal"], c["ptt"]) == ("8", "vox")
    p = object.__new__(Peticion); p.headers, p.client_address, p.path = {"Host": "127.0.0.1:8909"}, ("127.0.0.1", 1), "/"
    p.server = type("S", (), {"app": type("A", (), {"config": c})})
    assert not p._permitido()                               # otra app del móvil, sin la clave
    p.path = "/?clave=" + c["clave"]; assert p._permitido()


def test_movil_de_32_bits(movil, tmp_path, monkeypatch):
    from ch9 import modelos
    monkeypatch.setattr(modelos, "DE_32_BITS", True)
    c = Config(tmp_path / "q"); c.cambiar({"idioma": "de", "modelo": "parakeet"})
    assert modelos.Modelos(tmp_path / "q").faltan(c) == ["zipformer"] and modelos.reconocedores() == ["zipformer"]


def test_sin_cable_no_suena_por_el_altavoz(movil):
    movil.puente.error = "sin_cable"
    with pytest.raises(RuntimeError, match="no detecta el cable"): movil.reproducir(np.zeros(9, np.float32), 24000, "", threading.Event())
    assert movil.cables() == movil.cables() and movil.cables()["entrada"] and movil.puente.dicho.count("cables") == 1
