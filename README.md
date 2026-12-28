<p><img src="ch9/web/banderas/es.svg" width="24" height="16" alt=""> <b>Español</b> &nbsp;·&nbsp; <a href="README.en.md"><img src="ch9/web/banderas/en.svg" width="24" height="16" alt=""> English</a> &nbsp;·&nbsp; <a href="README.fr.md"><img src="ch9/web/banderas/fr.svg" width="24" height="16" alt=""> Français</a> &nbsp;·&nbsp; <a href="README.de.md"><img src="ch9/web/banderas/de.svg" width="24" height="16" alt=""> Deutsch</a> &nbsp;·&nbsp; <a href="README.it.md"><img src="ch9/web/banderas/it.svg" width="24" height="16" alt=""> Italiano</a></p>

# CH9

Vigila un canal de emergencias: el 9 de la banda ciudadana, desde un ordenador, o el 7 de PMR 446, desde un móvil Android. Graba cada mensaje, lo transcribe
sin conexión y, si contiene **al menos una palabra** de tu lista, envía la grabación y el
texto a un contacto de Delta Chat. Si el contacto contesta con texto o con una nota de voz,
CH9 lo emite por la radio.

> CH9 es una ayuda para quien escucha, no un sistema de socorro certificado. Puede no
> entender un mensaje. No sustituye a una persona a la escucha ni al 112.

## Instalar

| Sistema | Qué usar |
|---|---|
| Windows 10 y 11 (64 bits) | `CH9-…-Windows-portable.zip` |
| Mac con chip de Apple, macOS 14 o posterior | `CH9-…-macOS-Apple-Silicon.dmg` |
| Mac con Intel, macOS 13.4 o posterior | `CH9-…-macOS-Intel.dmg` |
| Linux y Raspberry Pi 4 (64 bits) | `./instalar.sh`, desde el código. Con `--servicio` arranca con el equipo |
| Android 7 o posterior (64 bits) | `CH9-…-Android.apk` |
| Android de 32 bits (algunos con 2 GB, como el Samsung A10) | `CH9-…-Android-32bits.apk` |

### Windows

1. Descomprime el `.zip` donde quieras, también en un USB, y abre `CH9.exe`.
2. Si aparece «Windows protegió su PC», pulsa *Más información* → *Ejecutar de todas formas*. Sale
   porque el programa no lleva una firma de pago.

No instala nada. Todo queda en la carpeta `datos`, junto a `CH9.exe`: contiene tus claves de Delta
Chat sin cifrar, así que cuida ese USB. Para actualizar, descomprime la versión nueva y mueve a
ella tu carpeta `datos`, con CH9 cerrado.

### macOS

1. Abre el `.dmg` y arrastra CH9 a *Aplicaciones*.
2. Ábrelo. macOS lo bloquea la primera vez, porque no lleva la firma de pago de Apple. Ve a *Ajustes del
   Sistema → Privacidad y seguridad*, baja hasta el final y pulsa *Abrir igualmente*.
3. Acepta el permiso del micrófono. Si no llega sonido, apaga CH9 y vuelve a abrirlo.

CH9 aparece arriba, en la barra de menús, no en el Dock.

### Android

Para vigilar el **canal 7 de PMR 446** con un walkie y un cable APRS. Aquí se transmite con el VOX del walkie: no hay PTT por cable.

1. Instala el `.apk`. El móvil pedirá permiso para instalar apps de esa procedencia.
2. Acepta el micrófono: es por donde entra el sonido del walkie. Pulsa **Descargar**, arriba, para bajar el modelo de voz con wifi: son 488 MB (124 en el de 32 bits, que solo entiende español).
3. Une el móvil y el walkie con el cable. En el walkie, pon el VOX en la sensibilidad más alta y quita el roger beep, el
   pitido de las teclas y la doble escucha. Sigue el asistente.
4. Activa «No molestar» en el móvil: cualquier sonido saldría por la radio.
5. En el panel, en *Este móvil*, quita el ahorro de batería. Deja el móvil enchufado.

Sigue escuchando con la pantalla apagada. La voz que lee los textos es la del propio móvil: instala la de tu idioma en
*Este móvil → Voces del móvil*. El botón «Escuchar» suena por el altavoz del móvil, nunca por el cable. En PMR 446 cada país tiene sus
normas sobre conectar equipos y transmitir sin nadie delante: consúltalas.

## Conectar la emisora de CB

Las emisoras de 27 MHz no suelen tener VOX. Sirve cualquier interfaz con audio de entrada y salida y PTT por puerto serie USB
(EasyDigi y parecidas), Hamlib o, si la radio lo tiene, VOX. El sistema es el de [RadioChat](https://github.com/maxlinux2000/RadioChat).

| Interfaz | Emisora |
|---|---|
| Salida del ordenador → transformador → **audio TX** | Entrada de audio del conector de micro |
| **Audio RX** → transformador → entrada del ordenador | Salida auxiliar o de altavoz externo |
| **PTT** (colector del optoacoplador) | Patilla PTT del micro |
| **GND** del lado radio (emisor del optoacoplador) | Masa del micro |

Las patillas del micro cambian de una emisora a otra: mira su manual. No unas la masa del ordenador con la de la radio.

1. Con la emisora **apagada**, abre el asistente y elige *Puerto serie (USB)*, el puerto y la línea RTS.
2. Enciéndela con carga artificial y pulsa «Probar solo el PTT»: tiene que transmitir 1 segundo **y volver**. Si no transmite,
   prueba DTR. Si se queda transmitiendo, desenchufa el USB.
3. Sigue el asistente con los volúmenes. Con PTT por cable, el pitido previo se queda en 100 ms.

CH9 suelta el PTT aunque falle el sonido. Si no puede, avisa en rojo. Al enchufar el USB o encender el ordenador, la radio puede
transmitir un instante: enciéndela después.

En **Linux**, `./instalar.sh` da permiso para usar el puerto USB; después reinicia la sesión. Si el puerto no aparece y tienes `brltty`,
se queda con los adaptadores CH340: `sudo apt remove brltty`.

## Poner en marcha

1. Conecta la radio, como se explica arriba.
2. Abre CH9. La web aparece en <http://localhost:8909/>.
3. Pulsa **Descargar** para bajar los modelos de voz. Solo hace falta internet esta vez.
4. Sigue el **asistente**: ajusta silencio, volumen de la radio, nivel de transmisión y pitido.
   Hazlo en un canal que no sea el 9, porque transmite.
5. En el panel de control (☰), vincula Delta Chat escaneando el QR con el móvil.
6. En *Copia de seguridad*, pulsa **Exportar** y guarda el `.zip` en otro disco.

Cerrar el navegador no apaga CH9: sigue vigilando. Para apagarlo, usa el botón ⏻ de la web. Configura
el ordenador para que no entre en suspensión.

## Idiomas

La web y los avisos están en español, inglés británico, francés, alemán e italiano. La primera vez se usa
el idioma del navegador; se cambia con las banderas del panel. Si no los has tocado, también cambian la voz
sintética y las palabras de alerta.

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

**Cargar un .zip** sustituye lo que haya y reinicia CH9. Sirve también para pasar de un sistema a otro.
Lo que había queda en la carpeta `anterior` hasta la siguiente carga; contiene claves, así que bórrala cuando
no la necesites. Si la frase está mal, no cambia nada. La clave de la web, el puerto y los modelos de voz no se copian.

**No uses la misma identidad en dos equipos a la vez**: se perderían mensajes. Cierra CH9 en el viejo antes
de cargarla en el nuevo, y revisa en el asistente los volúmenes y la entrada de sonido.

## Palabras de alerta

No distingue mayúsculas ni tildes. Busca palabras completas: `accidente` no detecta
«accidentes», pero `accident*` detecta ambas. También valen frases: `corte de luz`.

## Modelos de voz

| Modelo | RAM | Descarga | Cuándo |
|---|---|---|---|
| Parakeet v3 | unos 900 MB | 488 MB | Automático con 3 GB de RAM o más, o si el idioma no es español |
| Zipformer español | unos 300 MB | 124 MB | Equipos con menos memoria. Falla más con ruido |

La voz sintética ocupa 67 MB por idioma: español, catalán, inglés, francés, italiano, alemán y
portugués. Parakeet entiende todos menos el catalán; Zipformer, solo español. Para un equipo sin internet, copia
la carpeta `modelos` de otro.

## Sin internet

La escucha y la transcripción funcionan sin red. Los avisos quedan en cola y salen al
volver la conexión. Para avisar **durante** un corte de internet necesitas un servidor de
Delta Chat propio (<https://github.com/chatmail/relay>) en tu red local: escribe su
nombre en *Más ajustes* antes de vincular.

## Órdenes

En Windows, escribe `CH9-consola.bat` en lugar de `ch9`.
En macOS, `/Applications/CH9.app/Contents/MacOS/CH9`.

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

Linux `~/.local/share/CH9` · macOS `~/Library/Application Support/CH9` · Windows portable: carpeta `datos`

La carpeta `registro` guarda un `.txt` por día con todo lo oído y emitido.

Contiene las claves de Delta Chat **sin cifrar** y las grabaciones: limita quién puede leerla.

## Licencias

CH9 es software libre con licencia [GPL-3.0](LICENSE): puedes usarlo, cambiarlo y compartirlo, pero si lo distribuyes tienes que dar
también el código, con la misma licencia. Se ofrece sin garantía.

Piper, que genera la voz, también es GPL-3.0. Los paquetes de Windows y macOS
lo incluyen, y traen las licencias de cada componente en `licencias`. El PTT, el permiso USB y el audio de Android vienen de RadioChat (GPL-3.0). Voces: español, alemán y portugués CC0; inglés,
dominio público; francés CC-BY 4.0; catalán CC BY-SA 3.0; italiano, consulta su `MODEL_CARD`. Parakeet v3 es CC-BY-4.0.
La de Zipformer (Kroko, de Banafo) no está clara y puede excluir el uso comercial: compruébala antes de distribuirlo.

## Código

| Fichero | Función |
|---|---|
| `audio.py` | Captura continua, umbral, corte en mensajes y formatos |
| `modelos.py` | Catálogo y descarga de modelos |
| `voz.py` | Voz a texto y texto a voz |
| `palabras.py` | Búsqueda en la lista |
| `avisos.py` | Delta Chat: vínculo, avisos, respuestas y copia |
| `emision.py` | Pitido previo, espera de canal y emisión |
| `ptt.py` | PTT por puerto serie o Hamlib |
| `android.py`, `android/` | La app de Android |
| `almacen.py` | Registro SQLite que une las piezas |
| `paquete.py` | Exportar y cargar el `.zip` |
| `textos/` | Traducciones: un `.json` por idioma |
| `servidor.py`, `web/` | Web local |
| `mac.py` | Icono en la barra de menús de macOS |
| `empaquetar/` | Crea los paquetes de Windows y macOS |

Pruebas: `pip install -e ".[pruebas]" && pytest`
