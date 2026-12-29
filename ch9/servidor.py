"""Web local. Solo biblioteca estándar: nada más que instalar en la Raspberry."""
import hmac
import json
import logging
import re
import shutil
import threading
import time
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from . import __version__, audio, paquete, sistema
from .modelos import CATALOGO, RECONOCEDORES, VOCES, reconocedor, reconocedores, titulo
from .ptt import puertos
from .textos import IDIOMAS, PALABRAS, cargar, tr

log = logging.getLogger("ch9.web")
WEB = Path(__file__).parent / "web"
FICHEROS = {"/": ("index.html", "text/html; charset=utf-8"), "/estilo.css": ("estilo.css", "text/css; charset=utf-8"),
            "/app.js": ("app.js", "text/javascript; charset=utf-8"), "/fondo-claro.webp": ("fondo-claro.webp", "image/webp"),
            "/fondo-oscuro.webp": ("fondo-oscuro.webp", "image/webp"),
            "/icono.png": ("icono.png", "image/png")}
CSP = "default-src 'self'; img-src 'self' data: blob:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
BANDERA = re.compile(r"/banderas/([a-z]{2})\.svg")
IMAGENES = {b"\xff\xd8\xff": "image/jpeg", b"\x89PNG": "image/png", b"RIFF": "image/webp"}
LOCALES = {"127.0.0.1", "::1", "::ffff:127.0.0.1"}


class Servidor(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False if __import__("sys").platform == "win32" else True

    def __init__(self, app):
        self.app = app
        host = "0.0.0.0" if app.config["red_local"] else "127.0.0.1"
        super().__init__((host, app.config["puerto"]), Peticion)


class Peticion(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def _permitido(self):
        """En este equipo, libre. Desde otro, hace falta la clave."""
        nombre = (self.headers.get("Host") or "").rsplit(":", 1)[0].strip("[]")
        # En un móvil, cualquier otra app puede llamar a este puerto: ahí la clave hace falta siempre.
        if not sistema.movil and self.client_address[0] in LOCALES and nombre in ("localhost", "127.0.0.1", "::1"):
            return True
        galletas = SimpleCookie(self.headers.get("Cookie", ""))
        dada = galletas["ch9"].value if "ch9" in galletas else ""
        dada = dada or parse_qs(urlsplit(self.path).query).get("clave", [""])[0]
        return hmac.compare_digest(dada.encode(), self.server.app.config["clave"].encode())

    def _responder(self, cuerpo, tipo="application/json", estado=200, **cabeceras):
        if not isinstance(cuerpo, bytes):
            cuerpo = json.dumps(cuerpo, ensure_ascii=False).encode()
        self.send_response(estado)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(cuerpo)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        for k, v in {"Cache-Control": "no-store", **cabeceras}.items():
            self.send_header(k.replace("_", "-"), v)
        self.end_headers()
        self.wfile.write(cuerpo)

    def _cerrando(self):
        """Tras un reinicio, las conexiones viejas del navegador no deben seguir aquí."""
        if self.server.app.fin.is_set():
            self.close_connection = True
            self._responder({"error": tr("CH9 se está cerrando")}, estado=503, Connection="close")
            return True
        return False

    def _enviar_fichero(self, ruta):
        with open(ruta, "rb") as f:
            self.send_response(200)
            self.send_header("Content-Type", "application/zip")
            self.send_header("Content-Length", str(ruta.stat().st_size))
            self.send_header("Content-Disposition", f'attachment; filename="{ruta.name}"')
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            shutil.copyfileobj(f, self.wfile, 1 << 18)

    def _subida(self, camino, largo):
        """Ficheros grandes: van al disco sin pasar enteros por la memoria."""
        app = self.server.app
        carpeta = app.config.carpeta / "temporales"
        carpeta.mkdir(exist_ok=True)
        maximo = 15_000_000 if camino == "/api/fondo" else int(shutil.disk_usage(carpeta).free * 0.8)
        if not 0 < largo <= maximo:
            self.close_connection = True
            raise ValueError(tr("El fichero está vacío o es demasiado grande"))
        parte = carpeta / f"subida_{threading.get_ident()}"
        try:
            quedan = largo
            with open(parte, "wb") as f:
                while quedan:
                    trozo = self.rfile.read(min(quedan, 1 << 18))
                    if not trozo:
                        self.close_connection = True
                        raise ValueError(tr("La subida se ha cortado"))
                    f.write(trozo)
                    quedan -= len(trozo)
            if camino == "/api/fondo":
                with open(parte, "rb") as f:
                    if not _tipo_imagen(f.read(12)):
                        raise ValueError(tr("Tiene que ser una imagen JPEG, PNG o WebP"))
                parte.replace(app.config.carpeta / paquete.FONDO)
                app.config.cambiar({"fondo": "imagen"})
                return {"ok": True}
            resumen = paquete.examinar(parte)
            parte.replace(carpeta / "importar.zip")
            return resumen
        finally:
            parte.unlink(missing_ok=True)

    def do_GET(self):
        if self._cerrando():
            return None
        if not self._permitido():
            return self._responder(tr("Falta la clave de acceso").encode(), "text/plain; charset=utf-8", 403)
        app, url = self.server.app, urlsplit(self.path)
        args = parse_qs(url.query)
        if url.path in FICHEROS:
            nombre, tipo = FICHEROS[url.path]
            extra = {"Content_Security_Policy": CSP, "Cache_Control": "no-cache"}
            if "clave" in args:
                extra["Set_Cookie"] = f"ch9={app.config['clave']}; HttpOnly; SameSite=Strict; Max-Age=31536000; Path=/"
            return self._responder((WEB / nombre).read_bytes(), tipo, **extra)
        if m := BANDERA.fullmatch(url.path):
            if m[1] in IDIOMAS:
                return self._responder((WEB / "banderas" / f"{m[1]}.svg").read_bytes(), "image/svg+xml",
                                       Cache_Control="max-age=86400")
        if url.path == "/textos.js":
            lengua = app.config["lengua"]
            cuerpo = "".join(f"const {k}={json.dumps(v, ensure_ascii=False)};" for k, v in (
                ("LENGUA", lengua), ("IDIOMAS", IDIOMAS), ("TEXTOS", cargar(lengua))))
            return self._responder(cuerpo.encode(), "text/javascript; charset=utf-8")
        if url.path == "/api/estado":
            return self._responder(app.estado())
        if url.path == "/api/conversaciones":
            return self._responder(app.almacen.conversaciones(args.get("q", [""])[0], "alertas" in args))
        if m := re.fullmatch(r"/api/conversaciones/(\d+)", url.path):
            conv = app.almacen.conversacion(int(m[1]))
            if not conv:
                return self._responder({"error": tr("Esa conversación no existe")}, estado=404)
            return self._responder({**conv, "lista": app.almacen.mensajes(conv["id"])})
        if m := re.fullmatch(r"/api/exportar/(.+)", url.path):
            ruta = app.config.carpeta / "exportado" / m[1]
            if paquete.NOMBRE.fullmatch(m[1]) and ruta.exists():
                return self._enviar_fichero(ruta)
        if url.path == "/api/fondo" and (app.config.carpeta / paquete.FONDO).exists():
            datos = (app.config.carpeta / paquete.FONDO).read_bytes()
            return self._responder(datos, _tipo_imagen(datos) or "application/octet-stream")
        if url.path == "/api/registro":
            hoy = app.almacen.registro / time.strftime("%Y-%m-%d.txt")
            texto = hoy.read_bytes() if hoy.exists() else (tr("Hoy todavía no hay mensajes.") + "\n").encode()
            return self._responder(texto, "text/plain; charset=utf-8")
        if url.path == "/api/dispositivos":
            try:
                if "buscar" in args:            # al reabrir la entrada, PortAudio vuelve a mirar qué hay
                    app.escucha.reabrir.set()
                    time.sleep(1.5)
                return self._responder({**audio.dispositivos(), "puertos": puertos()})
            except Exception as e:
                return self._responder({"error": str(e)}, estado=500)
        if url.path == "/api/qr.svg" and app.avisador.qr_svg:
            return self._responder(app.avisador.qr_svg.encode(), "image/svg+xml",
                                   Content_Security_Policy="default-src 'none'; style-src 'unsafe-inline'; img-src data:")
        if m := re.fullmatch(r"/api/audio/(\d+)", url.path):
            return self._audio(int(m[1]))
        self._responder({"error": tr("No existe")}, estado=404)

    def _audio(self, id_):
        fila = self.server.app.almacen.uno(id_)
        ruta = self.server.app.almacen.ruta(fila) if fila and fila["audio"] else None
        if not ruta or not ruta.exists():
            return self._responder({"error": tr("La grabación ya no está")}, estado=404)
        datos, extra, estado = ruta.read_bytes(), {"Accept_Ranges": "bytes"}, 200
        # Safari no reproduce audio si el servidor no admite rangos.
        rango = re.fullmatch(r"bytes=(\d+)-(\d*)", self.headers.get("Range", ""))
        if rango and int(rango[1]) < len(datos):
            ini = int(rango[1])
            fin = min(int(rango[2] or len(datos)), len(datos) - 1)
            extra["Content_Range"] = f"bytes {ini}-{fin}/{len(datos)}"
            datos, estado = datos[ini:fin + 1], 206
        self._responder(datos, "audio/wav", estado, **extra)

    def do_POST(self):
        if self._cerrando():
            return None
        largo, camino = int(self.headers.get("Content-Length") or 0), urlsplit(self.path).path
        if camino in ("/api/fondo", "/api/importar/subir"):
            if not self._permitido() or self.headers.get("X-CH9") != "1":
                self.close_connection = True
                return self._responder({"error": tr("No permitido")}, estado=403)
            try:
                return self._responder(self._subida(camino, largo))
            except ValueError as e:
                return self._responder({"error": str(e)}, estado=400)
            except OSError as e:
                self.close_connection = True
                log.error("Subida fallida: %s", e)
                return self._responder({"error": tr("No se pudo guardar: {error}", error=e)}, estado=500)
        if largo > 100_000:
            self.close_connection = True
            return self._responder({"error": tr("Demasiado grande")}, estado=413)
        crudo = self.rfile.read(largo)
        # La cabecera propia impide que otra página abierta en el navegador dé órdenes.
        if not self._permitido() or self.headers.get("X-CH9") != "1":
            return self._responder({"error": tr("No permitido")}, estado=403)
        try:
            datos = json.loads(crudo or b"{}")
            accion = ACCIONES.get(urlsplit(self.path).path)
            if accion is None or not isinstance(datos, dict):
                return self._responder({"error": tr("No existe")}, estado=404)
            self._responder(accion(self.server.app, datos) or {"ok": True})
        except (ValueError, TypeError) as e:
            self._responder({"error": str(e)}, estado=400)
        except Exception as e:
            log.exception("Error en %s", self.path)
            self._responder({"error": str(e)}, estado=500)


def _tipo_imagen(datos):
    for firma, tipo in IMAGENES.items():
        if datos.startswith(firma) and (firma != b"RIFF" or datos[8:12] == b"WEBP"):
            return tipo
    return None


def _fondo(funcion, *args):
    threading.Thread(target=funcion, args=args, daemon=True).start()


def _config(app, datos):
    antes = app.config["dispositivo"], app.modelos.necesarios(app.config)
    completo = not app.modelos.faltan(app.config)
    if datos.get("modelo", "") not in ("", *RECONOCEDORES):
        raise ValueError(tr("Modelo desconocido"))
    if datos.get("idioma", "es") not in VOCES:
        raise ValueError(tr("Idioma desconocido"))
    vieja, nueva = app.config["lengua"] or "es", datos.get("lengua")
    if nueva in IDIOMAS and nueva != vieja:
        # Lo que nadie ha tocado acompaña al idioma; lo elegido a mano se respeta.
        if app.config["idioma"] == vieja:
            datos.setdefault("idioma", nueva)
        if app.config["palabras"] == PALABRAS[vieja]:
            datos.setdefault("palabras", PALABRAS[nueva])
    app.config.cambiar(datos)
    if app.config["dispositivo"] != antes[0]:
        app.escucha.reabrir.set()
    if completo and app.modelos.necesarios(app.config) != antes[1]:
        _descargar(app, datos)


def _descargar(app, _):
    _fondo(app.modelos.descargar, app.modelos.faltan(app.config))


def _responder(app, datos):
    texto = str(datos.get("texto") or "").strip()
    if not texto or len(texto) > 1000:
        raise ValueError(tr("Escribe entre 1 y 1000 caracteres"))
    conv = app.almacen.conversacion(int(datos.get("conv") or 0))
    if not conv:
        raise ValueError(tr("Elige primero una conversación"))
    app.almacen.respuesta(conv["id"], app.config["estacion"], texto=texto)


def _emitir(app, datos):
    """Visto bueno a una respuesta en espera, caducada o fallida."""
    fila = app.almacen.uno(int(datos.get("id") or 0))
    if not fila or fila["tx"] not in ("manual", "caducado", "parado", "error", "emitido"):
        raise ValueError(tr("Esa respuesta no se puede emitir"))
    app.almacen.cambiar(fila["id"], tx="pendiente", tx_forzar=1, error="")


def _probar_emision(app, datos):
    if app.emisor.emitiendo:
        raise ValueError(tr("Ya se está emitiendo"))
    _fondo(app.emisor.probar, datos["tipo"] if datos.get("tipo") in ("ptt", "tono") else "cuenta")


def _altavoz(app, datos):
    """En el móvil el sonido saldría por el cable, hacia la radio: se reproduce aparte, por su altavoz."""
    fila = app.almacen.uno(int(datos.get("id") or 0))
    ruta = app.almacen.ruta(fila) if fila and fila["audio"] else None
    if not sistema.movil or not ruta or not ruta.exists():
        raise ValueError(tr("La grabación ya no está"))
    if app.emisor.emitiendo:
        raise ValueError(tr("Ya se está emitiendo"))
    return {"suena": sistema.movil.altavoz(ruta)}


def _ids(datos, campo):
    ids = datos.get(campo) or []
    if not isinstance(ids, list) or not all(type(i) is int for i in ids):
        raise ValueError(tr("Selección no válida"))
    return ids


def _borrar(app, datos):
    return {"borradas": app.almacen.borrar(_ids(datos, "convs"))}


def _reenviar(app, datos):
    if not app.avisador.destino:
        raise ValueError(tr("Primero vincula un contacto de Delta Chat en el panel de control"))
    return {"mensajes": app.almacen.reenviar(_ids(datos, "ids"), _ids(datos, "convs")),
            "destino": app.avisador.destino}


def _exportar(app, datos):
    with app.paquete:
        return {"fichero": paquete.exportar(app.config, app.almacen, app.avisador, datos.get("frase") or "").name}


def _importar(app, datos):
    subido = app.config.carpeta / "temporales" / "importar.zip"
    if not subido.exists():
        raise ValueError(tr("Elige primero el .zip"))
    with app.paquete:
        identidad = paquete.preparar(subido, app.config, app.avisador, datos.get("frase") or "")
    subido.unlink()
    app.reiniciar = True
    threading.Timer(0.5, app.fin.set).start()       # da tiempo a contestar al navegador
    return {"identidad": identidad}


ACCIONES = {
    "/api/borrar": _borrar,
    "/api/reenviar": _reenviar,
    "/api/exportar": _exportar,
    "/api/importar": _importar,
    "/api/config": _config,
    "/api/calibrar": lambda app, d: app.escucha.calibrar(),
    "/api/modelo": _descargar,
    "/api/responder": _responder,
    "/api/emitir": _emitir,
    "/api/emision": _probar_emision,
    "/api/altavoz": _altavoz,
    "/api/parar": lambda app, d: app.emisor.detener(),
    "/api/seguir": lambda app, d: app.almacen.seguir(int(d["conv"]), bool(d["seguir"])),
    "/api/vincular": lambda app, d: _fondo(app.avisador.vincular),
    "/api/desvincular": lambda app, d: app.avisador.desvincular(),
    "/api/prueba": lambda app, d: app.avisador.probar(),
    "/api/apagar": lambda app, d: app.fin.set(),
}


class App:
    """Une las piezas. Cada una tiene su hilo y se hablan a través del registro en disco."""

    def __init__(self, config, almacen, modelos, escucha, transcriptor, avisador, emisor):
        self.config, self.almacen, self.modelos = config, almacen, modelos
        self.escucha, self.transcriptor = escucha, transcriptor
        self.avisador, self.emisor = avisador, emisor
        self.fin, self.reiniciar = threading.Event(), False
        self.paquete = threading.Lock()
        self.web = False                # ¿atiende ya la web?
        self.arranque = time.time()
        emisor.al_terminar = lambda fila, texto: fila["ref"] and avisador.contestar(fila["ref"], texto)
        avisador.detener_emision = emisor.detener
        avisador.resumen = self.resumen

    def resumen(self):
        n = self.almacen.cuentas()["sin_transcribir"]
        return (tr("✅ A la escucha.") if self.escucha.activa
                else tr("⚠️ Sin sonido: {error}", error=self.escucha.error)) + \
            (" " + tr("Mensajes sin transcribir: {n}.", n=n) if n else "")

    def estado(self):
        ajustes = self.config.todo()
        ajustes.pop("clave")
        e, a, m = self.escucha, self.avisador, self.modelos
        return {
            "version": __version__, "arranque": self.arranque,
            "fondo_propio": (self.config.carpeta / paquete.FONDO).exists(), "ajustes": ajustes,
            "escucha": {"activa": e.activa, "grabando": e.grabando, "nivel": round(e.nivel, 1),
                        "pico": e.pico_db(), "error": e.error},
            "emision": {"activa": self.emisor.emitiendo, "error": self.emisor.error, "peligro": self.emisor.peligro},
            "movil": bool(sistema.movil),
            "cable": sistema.movil.cables() if sistema.movil else None,
            "modelos": {"faltan": [titulo(c) for c in m.faltan(self.config)],
                        "megas": sum(CATALOGO[c]["megas"] for c in m.faltan(self.config)),
                        "bajando": titulo(m.bajando) if m.bajando else "",
                        "progreso": m.progreso, "error": m.error,
                        "listo_oir": m.instalado(reconocedor(self.config)),
                        "listo_hablar": m.instalado(f"voz-{self.config['idioma']}"),
                        "opciones": {k: titulo(k) for k in reconocedores()},
                        "idiomas": {k: x[0] for k, x in VOCES.items()}},
            "avisos": {"destino": a.destino, "vinculando": a.vinculando,
                       "qr": bool(a.qr_svg), "error": a.error, "listo": a.cuenta is not None},
            **self.almacen.cuentas(),
        }

    def arrancar(self):
        shutil.rmtree(self.config.carpeta / "exportado", ignore_errors=True)
        for resto in (self.config.carpeta / "temporales").glob("*"):
            if resto.is_file():
                resto.unlink(missing_ok=True)
        for hilo in (self.escucha, self.transcriptor, self.avisador, self.emisor):
            hilo.start()
        _fondo(self._limpieza)

    def _limpieza(self):
        while not self.fin.is_set():
            self.almacen.limpiar(self.config["dias_audio"])
            self.fin.wait(3600)

    def cerrar(self):
        self.fin.set()
        for hilo in (self.escucha, self.transcriptor, self.emisor):
            hilo.parar.set()
        self.emisor.detener()
        self.escucha.join(5)
        self.emisor.join(10)
        self.transcriptor.join(30)
        self.avisador.cerrar()
