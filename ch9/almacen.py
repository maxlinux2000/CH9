"""Registro en disco. Todo mensaje se guarda antes de procesarlo, así que un
corte de luz o un fallo de red no pierde ni la grabación ni el aviso."""
import sqlite3
import threading
import time
from pathlib import Path

from .palabras import normalizar
from .textos import tr

CONTEXTO = 5            # mensajes anteriores a la alerta que también se envían
TITULO = 60
COLUMNAS = {
    "fecha": "REAL NOT NULL", "audio": "TEXT NOT NULL", "segundos": "REAL NOT NULL",
    "estado": "TEXT NOT NULL DEFAULT 'nuevo'",      # nuevo | hecho | error
    "intentos": "INTEGER NOT NULL DEFAULT 0",
    "texto": "TEXT NOT NULL DEFAULT ''",
    "palabras": "TEXT NOT NULL DEFAULT ''",
    "aviso": "TEXT NOT NULL DEFAULT ''",            # '' | pendiente | en_cola | enviado
    "aviso_id": "INTEGER",                          # mensaje de Delta Chat
    "aviso_intentos": "INTEGER NOT NULL DEFAULT 0",
    "aviso_proximo": "REAL NOT NULL DEFAULT 0",
    "error": "TEXT NOT NULL DEFAULT ''",
    "conv": "INTEGER",
    "sentido": "TEXT NOT NULL DEFAULT 'rx'",        # rx = de la radio, tx = respuesta
    "tx": "TEXT NOT NULL DEFAULT ''",   # pendiente | manual | emitiendo | emitido | caducado | parado | error
    "tx_forzar": "INTEGER NOT NULL DEFAULT 0",
    "tx_fecha": "REAL",
    "origen": "TEXT NOT NULL DEFAULT ''",           # quién responde
    "ref": "INTEGER",                               # su mensaje en Delta Chat
    "reenvio": "INTEGER NOT NULL DEFAULT 0",        # 1 = enviado a mano desde la web
}
ESQUEMA = f"""
CREATE TABLE IF NOT EXISTS mensajes (id INTEGER PRIMARY KEY, {', '.join(f'{c} {t}' for c, t in COLUMNAS.items())});
CREATE TABLE IF NOT EXISTS conversaciones (
  id INTEGER PRIMARY KEY, inicio REAL NOT NULL, ultimo REAL NOT NULL,
  alerta INTEGER NOT NULL DEFAULT 0, seguir INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS enviados (id INTEGER PRIMARY KEY, mensaje INTEGER NOT NULL);  -- para las citas
CREATE TABLE IF NOT EXISTS recibidos (id INTEGER PRIMARY KEY);   -- mensajes de Delta Chat ya atendidos
"""
INDICES = """
CREATE INDEX IF NOT EXISTS por_estado ON mensajes(estado);
CREATE INDEX IF NOT EXISTS por_aviso ON mensajes(aviso);
CREATE INDEX IF NOT EXISTS por_tx ON mensajes(tx);
CREATE INDEX IF NOT EXISTS por_conv ON mensajes(conv);
"""


class Almacen:
    def __init__(self, carpeta: Path, separacion_min=lambda: 5):
        self.audios = Path(carpeta) / "audios"
        self.registro = Path(carpeta) / "registro"
        for c in (self.audios, self.registro):
            c.mkdir(parents=True, exist_ok=True)
        self.separacion_min = separacion_min
        self._cerrojo = threading.RLock()
        self._bd = sqlite3.connect(Path(carpeta) / "ch9.db", check_same_thread=False)
        self._bd.row_factory = sqlite3.Row
        self._bd.create_function("plano", 1, lambda t: normalizar(t or ""), deterministic=True)
        self._bd.executescript(ESQUEMA)
        self._bd.execute("PRAGMA synchronous=FULL")
        self._actualizar()
        self._bd.executescript(INDICES)
        # Lo que se estaba emitiendo al apagarse vuelve a la cola; si es viejo, caducará.
        self._ejecutar("UPDATE mensajes SET tx='pendiente' WHERE tx='emitiendo'")

    def _actualizar(self):
        """Adapta una base de la versión 0.1, que no tenía conversaciones."""
        hay = {f["name"] for f in self._leer("PRAGMA table_info(mensajes)")}
        for columna, tipo in COLUMNAS.items():
            if columna not in hay:
                self._ejecutar(f"ALTER TABLE mensajes ADD COLUMN {columna} {tipo}")
        with self._cerrojo, self._bd:
            for f in self._leer("SELECT * FROM mensajes WHERE conv IS NULL ORDER BY fecha"):
                conv = self._conversacion(f["fecha"], f["segundos"])
                self._bd.execute("UPDATE mensajes SET conv=? WHERE id=?", (conv, f["id"]))
                if f["palabras"]:
                    self._bd.execute("UPDATE conversaciones SET alerta=1 WHERE id=?", (conv,))

    def _ejecutar(self, sql, *args):
        with self._cerrojo, self._bd:
            return self._bd.execute(sql, args)

    def _leer(self, sql, *args):
        with self._cerrojo:
            return [dict(f) for f in self._bd.execute(sql, args)]

    # --- Entrada ---
    def _conversacion(self, fecha, segundos):
        """La que siga viva en ese momento, o una nueva."""
        ultima = self._leer("SELECT * FROM conversaciones ORDER BY ultimo DESC LIMIT 1")
        fin = fecha + segundos
        if ultima and fecha - ultima[0]["ultimo"] <= self.separacion_min() * 60:
            self._bd.execute("UPDATE conversaciones SET ultimo=MAX(ultimo,?) WHERE id=?", (fin, ultima[0]["id"]))
            return ultima[0]["id"]
        return self._bd.execute("INSERT INTO conversaciones(inicio, ultimo) VALUES (?,?)", (fecha, fin)).lastrowid

    def nuevo(self, fecha, audio, segundos) -> int:
        with self._cerrojo, self._bd:
            conv = self._conversacion(fecha, segundos)
            return self._bd.execute("INSERT INTO mensajes(fecha, audio, segundos, conv) VALUES (?,?,?,?)",
                                    (fecha, audio, segundos, conv)).lastrowid

    def transcrito(self, fila, texto, halladas, seguir):
        """Guarda texto, alerta y avisos a la vez: no puede quedar una alerta sin aviso."""
        with self._cerrojo, self._bd:
            if not self.uno(fila["id"]):
                return                      # se ha borrado mientras se transcribía
            aviso = ""
            conv = self._leer("SELECT * FROM conversaciones WHERE id=?", fila["conv"])[0]
            if halladas:
                aviso = "pendiente"
                self._bd.execute("UPDATE conversaciones SET alerta=1, seguir=? WHERE id=?", (int(seguir), conv["id"]))
                if not conv["seguir"]:
                    self._bd.execute("""UPDATE mensajes SET aviso='pendiente' WHERE id IN (
                        SELECT id FROM mensajes WHERE conv=? AND id<? AND sentido='rx' AND aviso='' AND texto<>''
                        ORDER BY id DESC LIMIT ?)""", (conv["id"], fila["id"], CONTEXTO))
            elif fila["sentido"] == "rx" and conv["seguir"] and (texto or fila["segundos"] >= 3):
                aviso = "pendiente"
            self._bd.execute("UPDATE mensajes SET estado='hecho', texto=?, error='', palabras=?, aviso=? WHERE id=?",
                             (texto, ", ".join(halladas), aviso, fila["id"]))
        self.anotar(fila["fecha"], "RADIO" if fila["sentido"] == "rx" else tr("RESPUESTA ({quien})", quien=fila["origen"]),
                    (tr("[ALERTA: {palabras}] ", palabras=", ".join(halladas)) if halladas else "") + (texto or tr("(sin voz reconocible)")))

    def respuesta(self, conv, origen, texto="", audio="", segundos=0.0, ref=None, fecha=None, auto=True):
        """Guarda una respuesta para emitir. Cada mensaje de Delta Chat entra una sola vez."""
        with self._cerrojo, self._bd:
            ahora = time.time()
            if not self.conversacion(conv):
                raise ValueError(tr("Esa conversación ya no existe"))
            self._bd.execute("UPDATE conversaciones SET ultimo=MAX(ultimo,?) WHERE id=?", (ahora, conv))
            id_ = self._bd.execute(
                "INSERT INTO mensajes(fecha, audio, segundos, conv, sentido, origen, texto, ref, tx, estado) "
                "VALUES (?,?,?,?,'tx',?,?,?,?,?)",
                (fecha or ahora, audio, segundos, conv, origen, texto, ref,
                 "pendiente" if auto else "manual", "nuevo" if audio else "hecho")).lastrowid
        if texto:
            self.anotar(ahora, tr("RESPUESTA ({quien})", quien=origen), texto)
        return id_

    def anotar(self, fecha, quien, texto):
        """Registro diario en texto plano, legible sin CH9."""
        momento = time.localtime(fecha)
        with self._cerrojo, open(self.registro / time.strftime("%Y-%m-%d.txt", momento), "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%H:%M:%S', momento)}  {quien}: {' '.join(texto.split())}\n")

    # --- Consulta y cambios ---
    def cambiar(self, id_, **campos):
        asignar = ", ".join(f"{c}=?" for c in campos)
        self._ejecutar(f"UPDATE mensajes SET {asignar} WHERE id=?", *campos.values(), id_)

    def uno(self, id_):
        filas = self._leer("SELECT * FROM mensajes WHERE id=?", id_)
        return filas[0] if filas else None

    def _primero(self, sql, *args):
        filas = self._leer(sql + " LIMIT 1", *args)
        return filas[0] if filas else None

    def sin_transcribir(self):
        # Primero la radio: una alerta no espera a que se transcriba una respuesta.
        return self._primero("SELECT * FROM mensajes WHERE estado='nuevo' ORDER BY sentido, id")

    def por_emitir(self):
        return self._primero("SELECT * FROM mensajes WHERE tx='pendiente' ORDER BY id")

    def avisos_pendientes(self):
        return self._leer("SELECT * FROM mensajes WHERE aviso='pendiente' AND reenvio=0 AND aviso_proximo<=? "
                          "ORDER BY id LIMIT 20", time.time())

    def reenvio_pendiente(self):
        return self._primero("SELECT * FROM mensajes WHERE aviso='pendiente' AND reenvio=1 AND aviso_proximo<=? "
                             "ORDER BY id", time.time())

    def avisos_en_cola(self):
        return self._leer("SELECT * FROM mensajes WHERE aviso='en_cola' ORDER BY id")

    def es_previo(self, fila) -> bool:
        """Cierto si es el contexto anterior a la alerta."""
        return not self._leer("SELECT 1 FROM mensajes WHERE conv=? AND id<=? AND palabras<>'' LIMIT 1",
                              fila["conv"], fila["id"])

    def por_aviso(self, aviso_id):
        return self._primero("SELECT * FROM mensajes WHERE aviso_id=? OR id=(SELECT mensaje FROM enviados WHERE id=?)",
                             aviso_id, aviso_id)

    def aviso_en_cola(self, id_, aviso_id):
        with self._cerrojo, self._bd:
            self._bd.execute("INSERT OR REPLACE INTO enviados VALUES (?,?)", (aviso_id, id_))
            self._bd.execute("UPDATE mensajes SET aviso='en_cola', aviso_id=?, error='' WHERE id=?", (aviso_id, id_))

    def ultima_alerta(self):
        return self._primero("SELECT * FROM conversaciones WHERE alerta=1 ORDER BY ultimo DESC")

    def seguir(self, conv, si):
        self._ejecutar("UPDATE conversaciones SET seguir=? WHERE id=?", int(si), conv)

    def conversacion(self, id_):
        return self._primero("SELECT * FROM conversaciones WHERE id=?", id_)

    def conversaciones(self, buscado="", solo_alertas=False, cuantas=200):
        filtro, args = ["1=1"], []
        if solo_alertas:
            filtro.append("c.alerta=1")
        if normalizar(buscado):
            filtro.append("EXISTS (SELECT 1 FROM mensajes m WHERE m.conv=c.id AND instr(plano(m.texto), ?))")
            args.append(normalizar(buscado))
        filas = self._leer(f"""SELECT c.*,
            (SELECT COUNT(*) FROM mensajes m WHERE m.conv=c.id) AS mensajes,
            (SELECT texto FROM mensajes m WHERE m.conv=c.id AND texto<>'' ORDER BY id LIMIT 1) AS titulo,
            (SELECT (CASE sentido WHEN 'tx' THEN '↪ ' ELSE '' END) || texto FROM mensajes m
              WHERE m.conv=c.id AND texto<>'' ORDER BY id DESC LIMIT 1) AS final,
            (SELECT GROUP_CONCAT(palabras, ', ') FROM mensajes m WHERE m.conv=c.id AND palabras<>'') AS palabras
            FROM conversaciones c WHERE {' AND '.join(filtro)} ORDER BY c.ultimo DESC LIMIT ?""", *args, cuantas)
        for f in filas:
            titulo = f["titulo"] or tr("(sin voz reconocible)")
            f["titulo"] = titulo if len(titulo) <= TITULO else titulo[:TITULO].rsplit(" ", 1)[0] + "…"
            f["palabras"] = ", ".join(dict.fromkeys((f["palabras"] or "").split(", "))) if f["palabras"] else ""
        return filas

    def mensajes(self, conv):
        return self._leer("SELECT * FROM mensajes WHERE conv=? ORDER BY id", conv)

    def cuentas(self):
        return self._leer("""SELECT
            COALESCE(SUM(estado='nuevo'),0) AS sin_transcribir,
            COALESCE(SUM(aviso IN ('pendiente','en_cola')),0) AS avisos_por_enviar,
            COALESCE(SUM(tx='pendiente'),0) AS por_emitir
            FROM mensajes""")[0]

    # --- Mensajes de Delta Chat ya atendidos ---
    def atendidos(self, ids):
        with self._cerrojo:
            return {i for i in ids if self._bd.execute("SELECT 1 FROM recibidos WHERE id=?", (i,)).fetchone()}

    def atender(self, *ids):
        with self._cerrojo, self._bd:
            self._bd.executemany("INSERT OR IGNORE INTO recibidos VALUES (?)", [(i,) for i in ids])

    # --- Acciones desde la web ---
    def reenviar(self, ids=(), convs=()):
        """Pone mensajes en la cola del correo. Devuelve cuántos."""
        with self._cerrojo, self._bd:
            n = 0
            for campo, valores in (("id", ids), ("conv", convs)):
                for v in valores:
                    # Lo que ya está saliendo no se duplica.
                    n += self._bd.execute(f"""UPDATE mensajes SET aviso='pendiente', reenvio=1, aviso_intentos=0,
                        aviso_proximo=0 WHERE {campo}=? AND estado<>'nuevo'
                        AND aviso NOT IN ('pendiente','en_cola')""", (v,)).rowcount
            return n

    def borrar(self, convs):
        """Elimina conversaciones enteras con sus grabaciones."""
        with self._cerrojo:
            audios = []
            with self._bd:
                for c in convs:
                    if self._leer("SELECT 1 FROM mensajes WHERE conv=? AND tx='emitiendo'", c):
                        raise ValueError(tr("Una de las conversaciones se está emitiendo. Detén la emisión o espera"))
                for c in convs:
                    audios += [f for f in self._leer("SELECT * FROM mensajes WHERE conv=? AND audio<>''", c)]
                    self._bd.execute("DELETE FROM enviados WHERE mensaje IN (SELECT id FROM mensajes WHERE conv=?)", (c,))
                    self._bd.execute("DELETE FROM mensajes WHERE conv=?", (c,))
                    self._bd.execute("DELETE FROM conversaciones WHERE id=?", (c,))
            for f in audios:
                try:
                    self.ruta(f).unlink(missing_ok=True)
                except OSError:
                    pass                        # Windows no deja borrar lo que está sonando
        return len(convs)

    # --- Exportar e importar ---
    def copiar_base(self, destino):
        copia = sqlite3.connect(destino)
        with self._cerrojo:
            self._bd.backup(copia)
        copia.close()

    def tras_importar(self, base_actual):
        """Deja la base traída lista para usarse, sin repetir avisos ni emisiones viejas.
        base_actual: la de este equipo, si se conserva su identidad de Delta Chat."""
        if self._leer("PRAGMA integrity_check")[0]["integrity_check"] != "ok":
            raise sqlite3.DatabaseError("dañada")
        with self._cerrojo, self._bd:
            self._bd.execute("UPDATE mensajes SET aviso='', error='' WHERE aviso IN ('pendiente','en_cola')")
            self._bd.execute("UPDATE mensajes SET tx='caducado' WHERE tx IN ('pendiente','emitiendo')")
            self._bd.execute("UPDATE conversaciones SET seguir=0")
            if base_actual:
                # Los números de mensaje del .zip son de otra cuenta: aquí no significan nada.
                self._bd.execute("UPDATE mensajes SET aviso_id=NULL, ref=NULL")
                self._bd.execute("DELETE FROM enviados")
                self._bd.execute("DELETE FROM recibidos")
                propia = sqlite3.connect(base_actual)
                self._bd.executemany("INSERT INTO recibidos VALUES (?)", propia.execute("SELECT id FROM recibidos").fetchall())
                propia.close()

    # --- Mantenimiento ---
    def ruta(self, fila) -> Path:
        return self.audios / Path(fila["audio"].replace("\\", "/")).name     # nunca fuera de la carpeta

    def limpiar(self, dias):
        """Borra grabaciones viejas ya resueltas. El texto se conserva."""
        filas = self._leer("SELECT * FROM mensajes WHERE fecha<? AND audio<>'' AND estado<>'nuevo' "
                           "AND aviso NOT IN ('pendiente','en_cola') AND tx NOT IN ('pendiente','emitiendo')",
                           time.time() - dias * 86400)
        for fila in filas:
            self.ruta(fila).unlink(missing_ok=True)
            self.cambiar(fila["id"], audio="")
        return len(filas)

    def cerrar(self):
        with self._cerrojo:
            self._bd.close()
