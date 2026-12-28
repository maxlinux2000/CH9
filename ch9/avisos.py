"""Delta Chat: envía las alertas a un único contacto y recibe sus respuestas."""
import logging
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

from . import sistema
from .audio import comprimir, decodificar, guardar_wav
from .textos import tr

log = logging.getLogger("ch9.avisos")
CLAVE_DESTINO = "ui.avisos.chat_id"     # viaja dentro de la copia de seguridad
ENTREGADO, FALLIDO = (26, 28), 24       # 26 = aceptado por el servidor, 28 = leído
MES = 30 * 86400
PROPIO = 1                              # identificador de uno mismo en Delta Chat
AYUDA = ("Contesta con texto o con un audio y lo emitiré por radio.\n"
         "/parar: detiene la emisión y deja de enviarte esta conversación\n"
         "/estado: dice si CH9 está a la escucha")
# Las órdenes valen en cualquier idioma, esté como esté la interfaz.
PARAR = {"/parar", "/para", "/stop", "/stopp", "/arret", "/arrêt", "/ferma"}
ESTADO = {"/estado", "/status", "/etat", "/état", "/stato"}


def _binario():
    if sistema.movil:
        return sistema.movil.deltachat
    import deltachat_rpc_server
    nombre = "deltachat-rpc-server" + (".exe" if sys.platform == "win32" else "")
    return str(Path(deltachat_rpc_server.__file__).parent / nombre)


def _opciones():
    return {"creationflags": subprocess.CREATE_NO_WINDOW} if sys.platform == "win32" else {}


class Avisador(threading.Thread):
    def __init__(self, config, almacen, carpeta):
        super().__init__(name="avisos", daemon=True)
        self.config, self.almacen = config, almacen
        self.datos = Path(carpeta) / "deltachat"
        self.temporales = Path(carpeta) / "temporales"
        self.copias = Path(carpeta) / "copias"
        for c in (self.temporales, self.copias):
            c.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.parar = threading.Event()
        self.cerrojo = threading.RLock()
        self.rpc = self.cuenta = None
        self.qr_svg, self._enlace = "", ""
        self.vinculando, self.error = False, ""
        self.destino = ""           # nombre visible del contacto
        self.ultimo_latido, self.ultimo_reenvio = time.time(), 0.0
        self.detener_emision = lambda: None     # los conecta la aplicación
        self.resumen = lambda: "CH9 en marcha."

    # --- Conexión con el núcleo de Delta Chat ---
    def conectar(self):
        from deltachat_rpc_client import DeltaChat, Rpc
        rpc = Rpc(accounts_dir=str(self.datos), rpc_server_path=_binario(), **_opciones())
        rpc.start()
        threading.Thread(target=self._leer_registro, args=(rpc,), daemon=True).start()
        dc = DeltaChat(rpc)
        cuentas = dc.get_all_accounts()
        cuenta = cuentas[0] if cuentas else dc.add_account()
        if cuenta.is_configured():
            cuenta.start_io()
        self.rpc, self.cuenta = rpc, cuenta
        self._leer_destino()
        threading.Thread(target=self._eventos, args=(rpc, cuenta), daemon=True).start()

    @staticmethod
    def _leer_registro(rpc):
        # Si nadie lee stderr, la tubería se llena y el núcleo se bloquea.
        for linea in rpc.process.stderr:
            log.debug("núcleo: %s", linea.decode(errors="replace").rstrip())

    def desconectar(self):
        rpc, self.rpc, self.cuenta = self.rpc, None, None
        if rpc:
            rpc.close()

    def _chat(self):
        id_ = self.cuenta.get_config(CLAVE_DESTINO)
        return self.cuenta.get_chat_by_id(int(id_)) if id_ else None

    def _leer_destino(self):
        chat = self._chat()
        self.destino = chat.get_basic_snapshot().name if chat else ""

    # --- Vínculo ---
    def _crear_cuenta(self):
        servidor = self.config["servidor"]
        self.cuenta.add_transport_from_qr(
            servidor if servidor.upper().startswith("DCACCOUNT:") else f"DCACCOUNT:{servidor}")

    def vincular(self):
        """Crea la cuenta si falta y prepara el QR. Bloquea: llamar en un hilo."""
        with self.cerrojo:
            try:
                self.error, self.vinculando, self.qr_svg = "", True, ""
                if self.cuenta is None:
                    raise RuntimeError(tr("Delta Chat todavía no ha arrancado"))
                if self.destino:
                    raise RuntimeError(tr("Ya hay un destinatario"))
                if not self.cuenta.is_configured():
                    self.cuenta.set_config("bot", "1")
                    self._crear_cuenta()
                    self.cuenta.set_config("delete_device_after", str(MES))
                    self.cuenta.start_io()
                self.cuenta.set_config("displayname", self.config["estacion"])
                self._enlace = self.cuenta.get_qr_code()
                self.qr_svg = self.rpc.create_qr_svg(self.cuenta.id, self._enlace)
            except Exception as e:
                self.vinculando = False
                self.error = tr("No se pudo preparar el QR: {error}", error=e)
                log.error(self.error)

    def _eventos(self, rpc, cuenta):
        """Vacía siempre la cola de eventos: si no, crecería sin límite."""
        while self.rpc is rpc:
            ev = cuenta.wait_for_event()
            if ev.kind == "SecurejoinInviterProgress" and ev.progress == 1000 and self._enlace:
                try:
                    self._vinculado(ev.chat_id)
                except Exception as e:
                    self.error = tr("Fallo al terminar el vínculo: {error}", error=e)
                    log.exception(self.error)
            elif ev.kind == "Error":
                log.warning("Delta Chat: %s", ev.get("msg"))

    def _vinculado(self, chat_id):
        enlace, self._enlace, self.qr_svg = self._enlace, "", ""
        self.cuenta.set_config(CLAVE_DESTINO, str(chat_id))
        self.cuenta.set_config_from_qr(enlace)      # invalida el QR usado
        self._leer_destino()
        self.vinculando = False
        log.info("Vinculado con %s", self.destino)
        self._chat().send_message(
            text=tr("✅ {estacion}: vinculado. Aquí llegarán las alertas del canal {canal}.",
                    estacion=self.config["estacion"], canal=self.config["canal"]) + "\n\n" + tr(AYUDA))

    def desvincular(self):
        with self.cerrojo:
            if self._enlace:
                self.cuenta.set_config_from_qr(self._enlace)
            self._enlace = self.qr_svg = ""
            self.vinculando = False
            if self.cuenta and self.cuenta.get_config(CLAVE_DESTINO):
                self.cuenta.set_config(CLAVE_DESTINO, None)
            self.destino = ""

    # --- Envío ---
    def redactar(self, fila) -> str:
        hora = time.strftime("%H:%M:%S", time.localtime(fila["fecha"]))
        if fila["reenvio"]:
            quien = "Radio" if fila["sentido"] == "rx" else tr("Respuesta de {quien}", quien=fila["origen"])
            alerta = "\n" + tr("Palabras: {palabras}", palabras=fila["palabras"]) if fila["palabras"] else ""
            return (f"📤 {quien} · {time.strftime('%d/%m/%Y', time.localtime(fila['fecha']))} {hora}{alerta}\n\n"
                    + (f"«{fila['texto']}»" if fila["texto"] else tr("(Sin texto: escucha la grabación)")))
        texto = f"«{fila['texto']}»" if fila["texto"] else tr("(No se entiende: escucha la grabación)")
        if fila["palabras"]:
            dia = time.strftime("%d/%m/%Y", time.localtime(fila["fecha"]))
            return (tr("🚨 {estacion}: ALERTA EN CANAL {canal}", estacion=self.config["estacion"],
                       canal=self.config["canal"]) + "\n"
                    + tr("Palabras: {palabras}", palabras=fila["palabras"]) + "\n" +
                    f"{dia} {hora} · {fila['segundos']:.0f} s\n\n{texto}\n\n"
                    + tr("Contesta con texto o audio para responder por radio."))
        return f"{tr('◽ Antes' if self.almacen.es_previo(fila) else '↪️ Sigue')} · {hora}\n{texto}"

    def _enviar(self, fila):
        """Entrega el aviso al núcleo, que lo cifra y reintenta mientras no haya red."""
        texto = self.redactar(fila)
        origen = self.almacen.ruta(fila) if fila["audio"] else None
        adjunto = None
        if origen and origen.exists():
            try:
                adjunto = comprimir(origen, self.temporales)
            except Exception as e:
                log.warning("Sin comprimir (%s): se envía el WAV", e)
                adjunto = origen
        elif fila["sentido"] == "rx" or fila["audio"]:
            texto += "\n\n" + tr("(La grabación ya no está disponible)")
        msg = self._chat().send_message(text=texto, file=str(adjunto) if adjunto else None)
        self.almacen.aviso_en_cola(fila["id"], msg.id)
        if adjunto and adjunto != origen:
            adjunto.unlink(missing_ok=True)

    def _reintentar(self, fila, motivo):
        intentos = fila["aviso_intentos"] + 1
        espera = min(30 * 2 ** min(intentos, 7), 3600)
        log.error("Aviso %s sin enviar (%s). Reintento en %s s", fila["id"], motivo, espera)
        self.almacen.cambiar(fila["id"], aviso="pendiente", aviso_id=None, error=str(motivo),
                             aviso_intentos=intentos, aviso_proximo=time.time() + espera)

    def vuelta(self):
        """Una pasada: confirma lo entregado y envía lo pendiente."""
        with self.cerrojo:
            if self.cuenta is None or not self.destino:
                return
            for fila in self.almacen.avisos_en_cola():
                try:
                    msg = self.cuenta.get_message_by_id(fila["aviso_id"]).get_snapshot()
                except Exception as e:
                    self._reintentar(fila, e)
                    continue
                if msg.state in ENTREGADO:
                    self.almacen.cambiar(fila["id"], aviso="enviado", error="")
                    log.info("Aviso %s aceptado por el servidor", fila["id"])
                elif msg.state == FALLIDO:
                    self._reintentar(fila, msg.get("error") or tr("rechazado por el servidor"))
            avisos = self.almacen.avisos_pendientes()
            # Los reenvíos a mano van de uno en uno y despacio: el servidor limita los
            # mensajes por minuto y una alerta nueva tiene que encontrar sitio.
            if not avisos and time.monotonic() - self.ultimo_reenvio >= 2:
                reenvio = self.almacen.reenvio_pendiente()
                if reenvio:
                    avisos, self.ultimo_reenvio = [reenvio], time.monotonic()
            for fila in avisos:
                try:
                    self._enviar(fila)
                except Exception as e:
                    self._reintentar(fila, e)
            horas = self.config["latido_horas"]
            if horas and time.time() - self.ultimo_latido >= horas * 3600:
                self.ultimo_latido = time.time()
                self._chat().send_message(text=tr("💚 {estacion}: sigo a la escucha.", estacion=self.config["estacion"]))

    # --- Respuestas ---
    def recibir(self):
        """Atiende lo que ha escrito el contacto. Se compara con lo ya atendido, en vez
        de usar «mensajes siguientes», que puede saltarse alguno que llegue desordenado."""
        with self.cerrojo:
            if self.cuenta is None or not self.destino:
                return
            chat = self._chat()
            ids = [m.id for m in chat.get_messages()]
            hechos = self.almacen.atendidos(ids)
            for id_ in (i for i in ids if i not in hechos):
                msg = self.cuenta.get_message_by_id(id_)
                s = msg.get_snapshot()
                if s.from_id != PROPIO and not s.is_info:
                    if s.download_state in ("Available", "InProgress"):
                        continue            # todavía está llegando
                    if time.time() - s.timestamp < 86400:
                        try:
                            self._atender(s)
                        except Exception as e:
                            log.exception("Respuesta %s no válida", id_)
                            self.contestar(id_, tr("❌ No puedo usar ese mensaje: {error}", error=e))
                    msg.mark_seen()
                self.almacen.atender(id_)

    def _atender(self, s):
        texto = (s.text or "").strip()
        if texto.startswith("/"):
            return self._orden(s.id, texto.split()[0].lower(), s)
        audio = s.view_type in ("Voice", "Audio") or (s.file_mime or "").startswith("audio/")
        if not audio and not texto:
            return self.contestar(s.id, tr("Solo puedo emitir texto o audio."))
        conv = self._conversacion(s)
        if conv is None:
            return self.contestar(s.id, tr("No hay ninguna alerta a la que responder, así que no emito nada."))
        comun = dict(ref=s.id, fecha=min(s.timestamp, time.time()), auto=self.config["emitir_auto"])
        if audio:
            datos, frecuencia = decodificar(s.file)
            nombre = f"rx_dc_{s.id}_{int(s.timestamp)}.wav"
            guardar_wav(self.almacen.audios / nombre, datos, frecuencia)
            self.almacen.respuesta(conv, self.destino, audio=nombre, segundos=len(datos) / frecuencia, **comun)
        if texto:
            self.almacen.respuesta(conv, self.destino, texto=texto[:1000], **comun)
        if not self.config["emitir_auto"]:
            self.contestar(s.id, tr("Recibido. Está a la espera de que alguien autorice la emisión en CH9."))

    def _conversacion(self, s):
        """La del aviso citado; si no cita ninguno, la última alerta."""
        cita = s.get("quote")
        if cita and cita.get("message_id"):
            fila = self.almacen.por_aviso(cita["message_id"])
            if fila:
                return fila["conv"]
        ultima = self.almacen.ultima_alerta()
        return ultima["id"] if ultima else None

    def _orden(self, id_, orden, s):
        if orden in PARAR:
            self.detener_emision()
            conv = self._conversacion(s)
            if conv is not None:
                self.almacen.seguir(conv, False)
            return self.contestar(id_, tr("Parado. Te avisaré de nuevo si aparece otra palabra de alerta."))
        self.contestar(id_, self.resumen() if orden in ESTADO else tr(AYUDA))

    def contestar(self, ref, texto):
        """Informa al contacto, citando su mensaje."""
        with self.cerrojo:
            if self.cuenta is None or not self.destino:
                return
            try:
                self._chat().send_message(text=texto, quoted_msg=ref)
            except Exception as e:
                log.error("No se pudo informar al contacto: %s", e)

    def probar(self):
        with self.cerrojo:
            if self.cuenta is None or not self.destino:
                raise ValueError(tr("Primero vincula un destinatario"))
            self._chat().send_message(text=tr("🔧 {estacion}: mensaje de prueba.", estacion=self.config["estacion"]))

    def run(self):
        while not self.parar.is_set():
            try:
                if self.rpc is None:
                    self.conectar()
                    self.error = ""
                elif self.rpc.process.poll() is not None:
                    self.error = tr("Delta Chat se ha cerrado; reiniciando")
                    self.desconectar()
                    continue
                self.vuelta()
                self.recibir()
                self.parar.wait(1)
            except Exception as e:
                self.error = f"Delta Chat: {e}"
                log.error(self.error)
                self.parar.wait(10)

    def cerrar(self):
        self.parar.set()
        self.join(15)
        self.desconectar()

    # --- Copia y recuperación de la identidad ---
    def importar_en(self, carpeta, fichero, frase):
        """Abre la copia en una carpeta aparte: si la frase es mala, aquí no cambia nada."""
        from deltachat_rpc_client import DeltaChat, Rpc
        rpc = Rpc(accounts_dir=str(carpeta), rpc_server_path=_binario(), **_opciones())
        rpc.start()
        threading.Thread(target=self._leer_registro, args=(rpc,), daemon=True).start()
        try:
            DeltaChat(rpc).add_account().import_backup(fichero, frase)
        except Exception as e:
            log.error("Identidad no recuperada: %s", e)
            raise ValueError(tr("No se pudo recuperar la identidad: revisa la frase de protección")) from None
        finally:
            rpc.close()

    def copia(self, frase, carpeta=None):
        carpeta = carpeta or self.copias
        if len(frase or "") < 12:
            raise ValueError(tr("Usa una frase de al menos 12 caracteres"))
        with self.cerrojo:
            if self.cuenta is None or not self.cuenta.is_configured():
                raise ValueError(tr("Todavía no hay cuenta que copiar"))
            antes = set(carpeta.glob("*.tar"))
            self.cuenta.export_backup(carpeta, frase)
            nueva = max(set(carpeta.glob("*.tar")) - antes, key=lambda p: p.stat().st_mtime_ns)
            os.chmod(nueva, 0o600)
            return nueva

    def restaurar(self, fichero, frase):
        if self.cuenta.is_configured():
            raise ValueError(tr("Esta instalación ya tiene cuenta"))
        self.cuenta.import_backup(Path(fichero).expanduser().resolve(), frase)
        self._leer_destino()
        if self.destino:            # lo que ya estaba en la copia no se vuelve a emitir
            self.almacen.atender(*(m.id for m in self._chat().get_messages()))
        self.cuenta.start_io()

    def cambiar_cuenta(self):
        """Cuenta nueva con la misma clave, si el servidor borró la anterior."""
        antiguas = [t["addr"] for t in self.cuenta.list_transports()]
        self._crear_cuenta()
        for direccion in antiguas:
            self.cuenta.delete_transport(direccion)
