# CH9

Vigila el canal 9 (emergencias) de la banda ciudadana. Graba cada mensaje, lo transcribe
sin conexión y, si contiene **al menos una palabra** de tu lista, envía la grabación y el
texto a un contacto de Delta Chat. Si el contacto contesta con texto o con una nota de voz,
CH9 lo emite por la radio.

> CH9 es una ayuda para quien escucha, no un sistema de socorro certificado. Puede no
> entender un mensaje. No sustituye a una persona a la escucha ni al 112.

## Instalar

Hace falta Python 3.11 o posterior y un sistema de 64 bits.

| Sistema | Qué hacer |
|---|---|
| Windows | Doble clic en `instalar.bat` |
| macOS, Linux | `./instalar.sh` |
| Raspberry Pi 4 (64 bits) | `./instalar.sh --servicio` para que arranque con el equipo |

En macOS, acepta el permiso de micrófono la primera vez. En un Mac con procesador Intel usa
Python 3.11, 3.12 o 3.13: la voz sintética no tiene versión para los posteriores.

Si ya tenías una versión anterior, instala encima: se conservan el contacto, los ajustes y los mensajes.

## Poner en marcha

1. Conecta el altavoz de la radio a la entrada de sonido, y la salida de sonido al micrófono
   de la radio. Activa el **VOX** de la radio.
2. Abre CH9. La web aparece en <http://localhost:8909/>.
3. Pulsa **Descargar** para bajar los modelos, si faltan.
4. Sigue el **asistente**: ajusta silencio, volumen de la radio, nivel de transmisión y pitido.
   Hazlo en un canal que no sea el 9, porque transmite.
5. En el panel de control (☰), vincula Delta Chat escaneando el QR con el móvil.
6. En *Copia de seguridad*, pulsa **Exportar** y guarda el `.zip` en otro disco.

## Cómo se responde

| Desde el móvil | Qué hace CH9 |
|---|---|
| Texto | Lo lee con la voz sintética del idioma elegido |
| Nota de voz | Emite tu voz, con el volumen igualado y sin silencios largos |
| `/parar` | Detiene la emisión y deja de enviarte esa conversación |
| `/estado` | Dice si está a la escucha |

- Si citas un aviso, la respuesta va a su conversación. Si no, a la última alerta.
- Antes de hablar espera a que el canal quede libre. Después te confirma la hora de emisión.
- Una respuesta de hace más de 15 minutos no se emite sola: queda en la web con un botón.
- Quien está vinculado **puede hablar por tu radio**. Para dar permiso a cada respuesta, quita
  «Emitir las respuestas sin pedir permiso» en el panel.
- Eres responsable de lo que se emite: respeta las normas de la banda ciudadana de tu país.

Tras una alerta se envían también los mensajes anteriores de esa conversación y los que sigan,
hasta que haya 5 minutos de silencio o pulses «Silenciar».

## Conversaciones

- La papelera borra una conversación. Con las casillas, o con «Seleccionar todas», puedes
  **Borrar** o **Enviar por correo** varias a la vez. Siempre pide confirmación.
- La flecha de cada mensaje lo reenvía, con su audio, al contacto de Delta Chat. Los reenvíos salen
  de uno en uno, cada 2 segundos, y las alertas nuevas pasan delante.
- Borrar elimina mensajes y grabaciones de CH9, y no se puede deshacer. No borra lo que ya llegó
  al móvil ni el registro diario en texto.
- El interruptor de arriba cambia entre tema claro y oscuro. En el panel puedes elegir el fondo:
  los dibujos de radio, una imagen tuya o liso.

## Copia de seguridad

**Exportar** crea `CH9_AAAAMMDD_HH-MM.zip` con mensajes, audios, registro, ajustes y tu fondo. Si
escribes una frase de al menos 12 caracteres, incluye también la identidad de Delta Chat (sus
claves y el contacto vinculado).

- La identidad va cifrada con la frase. **Lo demás va sin cifrar**: guarda el `.zip` como algo privado.
- Sin la frase no se puede recuperar la identidad. Apúntala en otro sitio, no junto al `.zip`.

**Cargar un .zip** sustituye lo que haya y reinicia CH9. Lo que había queda en la carpeta
`anterior` hasta la siguiente carga; contiene claves, así que bórrala cuando no la necesites. Si la frase está
mal, no cambia nada. La clave de la web y el puerto son de cada equipo y no se copian. Los modelos
de voz tampoco: se descargan de nuevo.

**No uses la misma identidad en dos equipos a la vez**: se perderían mensajes. Cierra CH9 en el viejo antes
de cargarla en el nuevo, y revisa en el asistente los volúmenes y la entrada de sonido.

## Palabras de alerta

No distingue mayúsculas ni tildes. Busca palabras completas: `accidente` no detecta
«accidentes», pero `accident*` detecta ambas. También valen frases: `corte de luz`.

## Modelos de voz

| Modelo | RAM | Descarga | Cuándo |
|---|---|---|---|
| Parakeet v3 | unos 900 MB | 488 MB | Automático con 3 GB de RAM o más |
| Zipformer español | unos 300 MB | 124 MB | Equipos con menos memoria. Falla más con ruido |

La voz sintética ocupa 67 MB por idioma: español, catalán, inglés, francés, italiano, alemán y
portugués. Parakeet entiende todos menos el catalán; Zipformer, solo español.

Licencias: Piper, que genera la voz, es GPL-3.0; si distribuyes CH9 con él, tenlo en cuenta.
Voces: español, alemán y portugués CC0; inglés, dominio público; francés CC-BY 4.0; catalán
CC BY-SA 3.0; italiano, consulta su `MODEL_CARD`. Parakeet v3 es CC-BY-4.0. La de Zipformer (Kroko, de Banafo) no está clara
y puede excluir el uso comercial: compruébala antes de distribuirlo.

## Sin internet

La escucha y la transcripción funcionan sin red. Los avisos quedan en cola y salen al
volver la conexión. Para avisar **durante** un corte de internet necesitas un servidor de
Delta Chat propio (<https://github.com/chatmail/relay>) en tu red local: escribe su
nombre en *Más ajustes* antes de vincular.

## Órdenes

```
ch9                          arranca el monitor
ch9 --red-local si           abre la web a otros equipos, con clave
ch9 dispositivos             lista las entradas de sonido
ch9 probar grabacion.wav     transcribe un WAV y dice si daría alerta
ch9 modelo [parakeet|zipformer]
ch9 restaurar copia.tar      recupera la identidad en una instalación nueva
ch9 cambiar-cuenta           si el servidor borró la cuenta
```

La web en red local no va cifrada (HTTP): úsala solo en una red de confianza.

## Dónde se guarda todo

Linux `~/.local/share/CH9` · macOS `~/Library/Application Support/CH9` · Windows `%LOCALAPPDATA%\CH9`

La carpeta `registro` guarda un `.txt` por día con todo lo oído y emitido.

Contiene las claves de Delta Chat **sin cifrar** y las grabaciones: limita quién puede leerla.
En la copia `.tar`, las claves van cifradas con tu frase, pero los audios enviados no.

## Código

| Fichero | Función |
|---|---|
| `audio.py` | Captura continua, umbral, corte en mensajes y formatos |
| `modelos.py` | Catálogo y descarga de modelos |
| `voz.py` | Voz a texto y texto a voz |
| `palabras.py` | Búsqueda en la lista |
| `avisos.py` | Delta Chat: vínculo, avisos, respuestas y copia |
| `emision.py` | Pitido VOX, espera de canal y emisión |
| `almacen.py` | Registro SQLite que une las piezas |
| `paquete.py` | Exportar y cargar el `.zip` |
| `servidor.py`, `web/` | Web local |

Pruebas: `pip install -e ".[pruebas]" && pytest`
