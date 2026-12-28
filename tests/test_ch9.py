import json, threading, time, urllib.error, urllib.request
import numpy as np
import pytest
from ch9.almacen import Almacen
from ch9.audio import BLOQUE_S, Escucha, Segmentador, leer_wav
from ch9.audio import a_mp3, cambiar_frecuencia, decodificar, guardar_wav
from ch9.avisos import Avisador
from ch9.config import Config
from ch9.palabras import buscar
from ch9.servidor import App, Servidor
from ch9.emision import Emisor, partir, preparar, quitar_silencios
from ch9.modelos import Modelos
from ch9.voz import Transcriptor

FR = 16000
N = round(FR * BLOQUE_S)
rng = np.random.default_rng(1)


@pytest.fixture
def config(tmp_path):
    return Config(tmp_path)


def pcm(segundos, db):
    n = round(segundos / BLOQUE_S) * N
    return (rng.normal(size=n) * 32768 * 10 ** (db / 20)).clip(-32768, 32767).astype(np.int16)


class Fuente:
    """Sustituye al micrófono."""
    frecuencia = FR

    def __init__(self, audio, fallo=False):
        self.audio, self.fallo = audio, fallo

    def bloques(self, parar):
        for i in range(0, len(self.audio) - N + 1, N):
            yield self.audio[i:i + N]
        if self.fallo:
            raise RuntimeError("USB desconectado")


def grabar(config, almacen, audio, **k):
    e = Escucha(config, almacen)
    try:
        e._sesion(Fuente(audio, **k))
    except RuntimeError:
        pass
    return [m for c in almacen.conversaciones()[::-1] for m in almacen.mensajes(c['id'])]


@pytest.mark.parametrize("texto,lista,esperado", [
    ("¡AYUDA!", ["ayuda"], ["ayuda"]),
    ("Pedimos auxílio ya", ["auxilio"], ["auxilio"]),
    ("Hubo tres accidentes", ["accidente"], []),
    ("Hubo tres accidentes", ["accident*"], ["accident*"]),
    ("un cortafuegos nuevo", ["fuego"], []),
    ("hay un corte  de luz", ["corte de luz"], ["corte de luz"]),
    ("fuego y accidente", ["accidente", "fuego"], ["accidente", "fuego"]),
    ("", ["ayuda"], []), ("hola", ["*", ""], []),
])
def test_palabras(texto, lista, esperado):
    assert buscar(texto, lista) == esperado


def test_dos_mensajes_y_chasquido(config, tmp_path):
    s, v = lambda t: pcm(t, -65), lambda t: pcm(t, -20)
    m = grabar(config, Almacen(tmp_path), np.concatenate([s(1), v(2), s(3), v(.09), s(3), v(1), s(.6), v(1), s(3)]))
    assert len(m) == 2                              # el chasquido se descarta
    assert 3.5 < m[0]["segundos"] < 4.3             # previo + voz + silencio
    assert 4.1 < m[1]["segundos"] < 4.9             # una pausa corta no parte el mensaje


def test_mensaje_largo_no_pierde_muestras(config, tmp_path):
    config.cambiar({"maximo_s": 5})
    a = Almacen(tmp_path)
    voz = pcm(17, -20)
    voz[:] = np.arange(len(voz)) % 20000 + rng.integers(-9000, 9000, len(voz))
    m = grabar(config, a, voz)
    completo = leer_wav(a.ruta(m[0]))[0]
    for fila in m[1:]:
        x = leer_wav(a.ruta(fila))[0]
        cola = round(1.5 / BLOQUE_S) * N
        assert (completo[-cola:] == x[:cola]).all()  # se solapan
        completo = np.concatenate([completo, x[cola:]])
    assert (completo == voz[:len(completo)]).all() and len(completo) >= len(voz) - N


def test_usb_desconectado_guarda_lo_grabado(config, tmp_path):
    assert len(grabar(config, Almacen(tmp_path), pcm(2, -20), fallo=True)) == 1


def test_escucha_se_recupera(config, tmp_path):
    a, veces = Almacen(tmp_path), []

    def abrir():
        veces.append(1)
        if len(veces) == 1:
            raise RuntimeError("no hay tarjeta")
        return Fuente(np.concatenate([pcm(1, -20), pcm(3, -65)]))
    e = Escucha(config, a, abrir)
    esperar, e.parar.wait = e.parar.wait, lambda t: esperar(.01)
    e.start(); time.sleep(.6); e.parar.set(); e.join(5)
    assert len(veces) > 1 and a.mensajes(1)


class VozFalsa:
    def __init__(self, r): self.r = r
    def transcribir(self, *_):
        if isinstance(self.r, Exception): raise self.r
        return self.r


def test_alerta_y_error(config, tmp_path):
    a = Almacen(tmp_path)
    for r in ("Ayuda, un accidente.\nKilómetro cinco.", "buenos días", RuntimeError("x")):
        a.nuevo(time.time(), "x.wav", 1)
        t = Transcriptor(config, a, None, VozFalsa(r)); t.parar.set()
        while f := a.sin_transcribir(): t.procesar(f)
    al, n, e = a.mensajes(1)
    assert (al["palabras"], al["aviso"]) == ("ayuda, accidente", "pendiente")
    assert (n["palabras"], n["aviso"]) == ("", "pendiente")     # sigue la conversación
    assert e["estado"] == "error"


def test_limpieza_respeta_pendientes(tmp_path):
    a = Almacen(tmp_path)
    for est, av in (("hecho", ""), ("hecho", "pendiente"), ("nuevo", ""), ("hecho", "enviado")):
        i = a.nuevo(1000, f"{est}{av}.wav", 1); (a.audios / f"{est}{av}.wav").touch(); a.cambiar(i, estado=est, aviso=av)
    assert a.limpiar(30) == 2
    assert sorted(p.name for p in a.audios.iterdir()) == ["hechopendiente.wav", "nuevo.wav"]


def test_config_rechaza_y_conserva(config):
    for malo in ({"umbral_db": 5}, {"palabras": " , "}, {"palabras": "*"}, {"clave": "x"}, {"zz": 1}, {"red_local": "no"}, {"silencio_s": "nan"}):
        with pytest.raises(ValueError): config.cambiar(malo)
    config.cambiar({"palabras": "Ayuda, socorro\nfuego, "})
    assert Config(config.carpeta)["palabras"] == ["Ayuda", "socorro", "fuego"]


class LocutorFalso:
    def decir(self, texto, idioma): return pcm(1, -20), FR


def montar(config, tmp_path, reproducir=lambda *a: True):
    a, m, e = Almacen(tmp_path, lambda: config["conversacion_min"]), Modelos(tmp_path), None
    e = Escucha(config, a)
    return App(config, a, m, e, Transcriptor(config, a, m), Avisador(config, a, tmp_path),
               Emisor(config, a, e, LocutorFalso(), reproducir=reproducir))


@pytest.fixture
def web(config, tmp_path):
    from http.server import ThreadingHTTPServer
    from ch9.servidor import Peticion
    s = Servidor.__new__(Servidor)
    s.app = montar(config, tmp_path)
    ThreadingHTTPServer.__init__(s, ("127.0.0.1", 0), Peticion)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield s
    s.shutdown()


def pedir(s, ruta, datos=None, **cab):
    r = urllib.request.Request(f"http://127.0.0.1:{s.server_port}{ruta}", headers=cab,
                               data=None if datos is None else json.dumps(datos).encode())
    try:
        with urllib.request.urlopen(r) as x: return x.status, x.read()
    except urllib.error.HTTPError as e: return e.code, e.read()


def test_web_seguridad(web):
    assert pedir(web, "/")[0] == 200
    e = pedir(web, "/api/estado")[1]
    assert web.app.config["clave"].encode() not in e
    assert pedir(web, "/api/config", {"estacion": "X"})[0] == 403                       # sin cabecera propia
    assert pedir(web, "/api/estado", Host="malo.example")[0] == 403                     # DNS rebinding
    assert pedir(web, "/api/estado?clave=" + web.app.config["clave"], Host="192.168.1.5:8909")[0] == 200
    assert pedir(web, "/api/config", {"umbral_db": 9}, **{"X-CH9": "1"})[0] == 400
    assert pedir(web, "/api/config", {"estacion": "X"}, **{"X-CH9": "1"})[0] == 200
    assert pedir(web, "/api/nada", {}, **{"X-CH9": "1"})[0] == 404


def test_audio_con_rango(web):
    web.app.escucha._guardar((time.time(), pcm(1, -20)), FR)
    n = len(pedir(web, "/api/audio/1")[1])
    assert pedir(web, "/api/audio/1", Range="bytes=0-1") [0] == 206
    assert len(pedir(web, "/api/audio/1", Range="bytes=100-")[1]) == n - 100
    assert pedir(web, "/api/audio/99")[0] == 404


def test_mp3(web, tmp_path):
    web.app.escucha._guardar((time.time(), pcm(2, -20)), FR)
    f = web.app.almacen.uno(1)
    a_mp3(web.app.almacen.ruta(f), tmp_path / "a.mp3")
    assert 2000 < (tmp_path / "a.mp3").stat().st_size < 60000
    x, fr = decodificar(tmp_path / "a.mp3")
    assert abs(len(x) / fr - 2) < .2


def hablar(a, texto, fecha, palabras=(), seg=2):
    i = a.nuevo(fecha, f"{fecha}.wav", seg)
    a.transcrito(a.uno(i), texto, list(palabras), True)
    return i


def test_conversaciones_titulo_y_contexto(tmp_path):
    a, h = Almacen(tmp_path), time.time() - 5000
    hablar(a, "Buenos días", h); hablar(a, "Otra charla", h + 1000)
    hablar(a, "se oye algo", h + 1030); x = hablar(a, "¡Fuego!", h + 1060, ["fuego"]); hablar(a, "en la loma", h + 1090)
    c = a.conversaciones()
    assert [k["titulo"] for k in c] == ["Otra charla", "Buenos días"] and [k["alerta"] for k in c] == [1, 0]
    m = a.mensajes(c[0]["id"])
    assert [k["aviso"] for k in m] == ["pendiente"] * 4 and a.mensajes(c[1]["id"])[0]["aviso"] == ""
    assert [a.es_previo(k) for k in m] == [True, True, False, False]
    assert len(a.conversaciones("DIAS")) == 1 and len(a.conversaciones("", True)) == 1
    a.seguir(c[0]["id"], False); hablar(a, "cambio", h + 1120)
    assert a.mensajes(c[0]["id"])[-1]["aviso"] == ""
    assert "ALERTA: fuego" in next(a.registro.iterdir()).read_text()


def test_base_antigua_se_actualiza(tmp_path):
    import sqlite3
    b = sqlite3.connect(tmp_path / "ch9.db")
    b.execute("CREATE TABLE mensajes(id INTEGER PRIMARY KEY, fecha REAL, audio TEXT, segundos REAL, estado TEXT, intentos INT, "
              "texto TEXT, palabras TEXT, aviso TEXT, aviso_id INT, aviso_intentos INT, aviso_proximo REAL, error TEXT)")
    for f, p in ((1000, ""), (1010, "fuego"), (9000, "")):
        b.execute("INSERT INTO mensajes VALUES (NULL,?,'x',1,'hecho',0,'hola',?,'',NULL,0,0,'')", (f, p))
    b.commit(); b.close()
    assert [(c["mensajes"], c["alerta"]) for c in Almacen(tmp_path).conversaciones()] == [(1, 0), (2, 1)]


def test_emision_pitido_y_silencio_propio(config, tmp_path):
    oido = []

    def rep(x, fr, salida, parar):
        oido.append((x, fr, app.escucha.muda_hasta)); return True
    app = montar(config, tmp_path, rep)
    hablar(app.almacen, "ayuda", time.time(), ["ayuda"])
    app.almacen.respuesta(1, "Marcos", texto="Vamos para allá")
    dicho = []; app.emisor.al_terminar = lambda f, t: dicho.append(t)
    app.emisor.atender(app.almacen.por_emitir())
    x, fr, muda = oido[0]
    esp = np.abs(np.fft.rfft(x[:int(.5 * fr)])); assert abs(esp.argmax() * 2 - 1000) < 4   # pitido de 1 kHz, 0,5 s
    assert np.abs(x[int(.505 * fr):int(.575 * fr)]).max() == 0 and np.abs(x[int(.6 * fr):]).max() > .1
    assert muda == float("inf") and 0 < app.escucha.muda_hasta - time.monotonic() < 2
    f = app.almacen.mensajes(1)[-1]
    assert f["tx"] == "emitido" and f["audio"] and "Emitido" in dicho[0]


def test_no_emite_lo_viejo_ni_pisa_el_canal(config, tmp_path):
    n = []
    app = montar(config, tmp_path, lambda *a: n.append(1) or True); a = app.almacen
    hablar(a, "ayuda", time.time(), ["ayuda"])
    a.respuesta(1, "M", texto="tarde", fecha=time.time() - 3600); app.emisor.atender(a.por_emitir())
    assert a.mensajes(1)[-1]["tx"] == "caducado" and not n
    a.cambiar(2, tx="pendiente", tx_forzar=1); app.emisor.atender(a.por_emitir()); assert len(n) == 1
    a.respuesta(1, "M", texto="espera"); app.escucha.grabando = True; app.escucha.muda_hasta = 0
    h = threading.Thread(target=app.emisor.atender, args=(a.por_emitir(),)); h.start(); time.sleep(.5); assert len(n) == 1
    app.escucha.grabando = False; h.join(5); assert len(n) == 2
    a.respuesta(1, "M", texto="cancela"); app.escucha.grabando = True
    h = threading.Thread(target=app.emisor.atender, args=(a.por_emitir(),)); h.start(); time.sleep(.3); app.emisor.detener(); h.join(5)
    assert a.mensajes(1)[-1]["tx"] == "parado" and len(n) == 2


def test_no_se_graba_a_si_mismo(config, tmp_path):
    a = Almacen(tmp_path); e = Escucha(config, a); e.muda_hasta = float("inf")
    e._sesion(Fuente(pcm(3, -20))); assert not a.conversaciones()


def test_preparar_audio():
    x = np.concatenate([np.zeros(FR * 2, np.int16), pcm(1, -45), np.zeros(FR * 3, np.int16), pcm(1, -45), np.zeros(FR, np.int16)])
    y = preparar(x, FR)
    assert 2.2 < len(y) / FR < 3.0 and np.abs(y[:FR // 10]).max() > .3    # sin silencio inicial y sube el volumen
    with pytest.raises(ValueError): preparar(np.zeros(FR, np.int16), FR)
    z = rng.normal(size=FR * 25).astype(np.float32); t = partir(z, FR, 10)
    assert len(t) >= 3 and max(map(len, t)) <= 10 * FR and (np.concatenate(t) == z).all()
    assert abs(len(cambiar_frecuencia(pcm(1, -20), FR, 48000)) - 48000 * .99) < 600


def test_web_respuestas(web):
    a = web.app.almacen; c = {"X-CH9": "1"}
    hablar(a, "ayuda", time.time(), ["ayuda"])
    assert pedir(web, "/api/responder", {"conv": 1, "texto": "hola"}, **c)[0] == 200
    assert pedir(web, "/api/responder", {"conv": 9, "texto": "hola"}, **c)[0] == 400
    assert pedir(web, "/api/responder", {"conv": 1, "texto": " "}, **c)[0] == 400
    assert pedir(web, "/api/responder", [], **c)[0] == 404
    assert pedir(web, "/api/emitir", {"id": 1}, **c)[0] == 400
    assert len(json.loads(pedir(web, "/api/conversaciones/1")[1])["lista"]) == 2
    assert json.loads(pedir(web, "/api/conversaciones?q=ayud%C3%A1")[1])[0]["alerta"] == 1
    assert pedir(web, "/api/registro")[0] == 200 and pedir(web, "/estilo.css")[0] == 200


def test_borrar_y_reenviar(web):
    a, c = web.app.almacen, {"X-CH9": "1"}
    web.app.escucha._guardar((time.time() - 9000, pcm(1, -20)), FR); a.transcrito(a.uno(1), "uno", [], True)
    hablar(a, "ayuda", time.time(), ["ayuda"]); a.respuesta(2, "M", texto="voy")
    audio = a.ruta(a.uno(1)); assert audio.exists()
    assert pedir(web, "/api/reenviar", {"ids": [1]}, **c)[0] == 400             # sin contacto
    web.app.avisador.destino = "Marcos"
    assert json.loads(pedir(web, "/api/reenviar", {"ids": [1]}, **c)[1])["mensajes"] == 1
    assert json.loads(pedir(web, "/api/reenviar", {"convs": [1, 2]}, **c)[1])["mensajes"] == 1   # 1 y la alerta ya salen
    assert [f["id"] for f in a.avisos_pendientes()] == [2] and a.reenvio_pendiente()["id"] == 1  # la alerta, antes
    assert "📤 Radio" in web.app.avisador.redactar(a.uno(1)) and "Respuesta de M" in web.app.avisador.redactar(a.uno(3))
    a.cambiar(3, tx="emitiendo")
    assert pedir(web, "/api/borrar", {"convs": [1, 2]}, **c)[0] == 400 and len(a.conversaciones()) == 2
    a.cambiar(3, tx="emitido")
    assert pedir(web, "/api/borrar", {"convs": ["1"]}, **c)[0] == 400
    assert pedir(web, "/api/borrar", {"convs": [1, 2]}, **c)[0] == 200
    assert not a.conversaciones() and not audio.exists() and not a.por_emitir()
    a.transcrito({"id": 1, "conv": 1}, "tarde", ["ayuda"], True)                 # borrada a mitad: no falla


def test_cita_tras_reenvio(tmp_path):
    a = Almacen(tmp_path); i = hablar(a, "ayuda", time.time(), ["ayuda"])
    a.aviso_en_cola(i, 50); a.cambiar(i, aviso="enviado"); a.reenviar([i]); a.aviso_en_cola(i, 60)
    assert a.por_aviso(50)["id"] == a.por_aviso(60)["id"] == i and a.por_aviso(70) is None


def subir(s, ruta, datos, **cab):
    r = urllib.request.Request(f"http://127.0.0.1:{s.server_port}{ruta}", headers=cab, data=datos)
    try:
        with urllib.request.urlopen(r) as x: return x.status, x.read()
    except urllib.error.HTTPError as e: return e.code, e.read()


def test_fondo_propio(web):
    jpg = b"\xff\xd8\xff" + b"0" * 200_000; c = {"X-CH9": "1"}
    assert subir(web, "/api/fondo", b"<svg/>", **c)[0] == 400 and subir(web, "/api/fondo", jpg)[0] == 403
    assert subir(web, "/api/fondo", jpg, **c)[0] == 200 and pedir(web, "/api/fondo")[1] == jpg
    assert web.app.config["fondo"] == "imagen"


def test_exportar_e_importar(web, tmp_path):
    import io, zipfile
    from ch9 import paquete
    app, a, c = web.app, web.app.almacen, {"X-CH9": "1"}
    app.escucha._guardar((time.time(), pcm(1, -20)), FR); a.transcrito(a.uno(1), "ayuda ya", ["ayuda"], True)
    a.respuesta(1, "M", texto="voy", ref=77); a.atender(5)
    app.config.cambiar({"palabras": "socorro", "umbral_db": -33}); clave = app.config["clave"]
    n = json.loads(pedir(web, "/api/exportar", {}, **c)[1])["fichero"]
    assert paquete.NOMBRE.fullmatch(n)
    z = pedir(web, "/api/exportar/" + n)[1]
    assert clave.encode() not in b"".join(zipfile.ZipFile(io.BytesIO(z)).read(i) for i in ("ajustes.json", "manifiesto.json"))
    assert pedir(web, "/api/exportar/..%2Fajustes.json")[0] == 404
    # lo que cambia después se sustituye al cargar
    app.config.cambiar({"palabras": "otra"}); a.borrar([1]); a.atender(6)
    for malo in (b"no es zip", z[:len(z) // 2]):
        assert subir(web, "/api/importar/subir", malo, **c)[0] == 400
    for extra in ("../fuera.txt", "audios/../../x.wav", "deltachat/accounts.toml"):
        m = io.BytesIO(z); zipfile.ZipFile(m, "a").writestr(extra, "x")
        with zipfile.ZipFile(m, "a") as q: q.writestr(extra + "2", "x")
        assert subir(web, "/api/importar/subir", m.getvalue(), **c)[0] == 400
    r = json.loads(subir(web, "/api/importar/subir", z, **c)[1]); assert r["audios"] == 1 and not r["identidad"]
    assert pedir(web, "/api/importar", {}, **c)[0] == 200
    assert app.fin.wait(3) and app.reiniciar and pedir(web, "/api/estado")[0] == 503
    a.cerrar(); assert paquete.aplicar(tmp_path) and not paquete.aplicar(tmp_path)
    b, k = Almacen(tmp_path), Config(tmp_path)
    assert k["palabras"] == ["socorro"] and k["umbral_db"] == -33 and k["clave"] == clave
    m = b.mensajes(1); assert [x["texto"] for x in m] == ["ayuda ya", "voy"] and b.ruta(m[0]).exists()
    assert (m[0]["aviso"], m[1]["tx"], m[1]["ref"]) == ("", "caducado", None)     # no repite lo viejo
    assert b.atendidos([5, 6]) == {5, 6} and (tmp_path / "anterior" / "ch9.db").exists()
