<p><a href="README.md"><img src="ch9/web/banderas/es.svg" width="24" height="16" alt=""> Español</a> &nbsp;·&nbsp; <img src="ch9/web/banderas/en.svg" width="24" height="16" alt=""> <b>English</b> &nbsp;·&nbsp; <a href="README.fr.md"><img src="ch9/web/banderas/fr.svg" width="24" height="16" alt=""> Français</a> &nbsp;·&nbsp; <a href="README.de.md"><img src="ch9/web/banderas/de.svg" width="24" height="16" alt=""> Deutsch</a> &nbsp;·&nbsp; <a href="README.it.md"><img src="ch9/web/banderas/it.svg" width="24" height="16" alt=""> Italiano</a></p>

# CH9

Monitors an emergency channel: CB channel 9, from a computer, or PMR 446 channel 7, from an Android phone. It records every message, transcribes it offline and, if it
contains **at least one word** from your list, sends the recording and the text to a Delta Chat contact.
If the contact replies with text or a voice note, CH9 transmits it over the radio.

> CH9 is an aid for people who listen, not a certified distress system. It may fail to understand
> a message. It does not replace a person on watch or calling 999 or 112.

## Installation

| System | What to use |
|---|---|
| Windows 10 and 11 (64-bit) | `CH9-…-Windows-portable.zip` |
| Mac with Apple chip, macOS 14 or later | `CH9-…-macOS-Apple-Silicon.dmg` |
| Mac with Intel, macOS 13.4 or later | `CH9-…-macOS-Intel.dmg` |
| Linux and Raspberry Pi 4 (64-bit) | `./instalar.sh`, from the source code. With `--servicio` it starts with the computer |
| Android 7 or later (64-bit) | `CH9-…-Android.apk` |
| 32-bit Android (some 2 GB phones, such as the Samsung A10) | `CH9-…-Android-32bits.apk` |

### Windows

1. Unzip the file wherever you like, a USB stick included, and open `CH9.exe`.
2. If “Windows protected your PC” appears, click *More info* → *Run anyway*. It appears because
   the program does not carry a paid signature.

Nothing is installed. Everything stays in the `datos` folder next to `CH9.exe`. It contains your Delta Chat
keys unencrypted, so look after that USB stick. To update, unzip the new version and move your `datos`
folder into it, with CH9 closed.

### macOS

1. Open the `.dmg` and drag CH9 to *Applications*.
2. Open it. macOS blocks it the first time because it does not carry Apple's paid signature. Go to *System
   Settings → Privacy & Security*, scroll to the bottom and click *Open Anyway*.
3. Allow microphone access. If no sound arrives, shut down CH9 and open it again.

CH9 appears at the top, in the menu bar, not in the Dock.

### Android

For monitoring **PMR 446 channel 7** with a handheld and an APRS cable. Here transmission relies on the handheld's VOX: there is no wired PTT.

1. Install the `.apk`. The phone will ask for permission to install apps from that source.
2. Allow the microphone: the sound from the handheld comes in through it. Press **Download**, at the top, to get the speech model over Wi-Fi: 488 MB (124 in the 32-bit version, which only understands Spanish).
3. Connect the phone and the handheld with the cable. On the handheld, set VOX to its highest sensitivity and turn off the roger beep,
   key tones and dual watch. Follow the wizard.
4. Turn on “Do Not Disturb” on the phone: any sound would go out over the radio.
5. In the control panel, under *This phone*, turn off battery saving. Leave the phone plugged in.

It keeps listening with the screen off. Texts are read by the phone's own voice: install the one for your language under
*This phone → Phone voices*. The “Listen” button plays through the phone's speaker, never through the cable. For PMR 446, each country has
its own rules on connecting equipment and on unattended transmission: check them.

## Connecting the CB radio

27 MHz radios do not usually have VOX. Any interface with audio in and out and PTT over a USB serial port will do (EasyDigi and similar),
as will Hamlib or, if the radio has it, VOX. The system comes from [RadioChat](https://github.com/maxlinux2000/RadioChat).

| Interface | Radio |
|---|---|
| Computer output → transformer → **TX audio** | Audio input on the microphone connector |
| **RX audio** → transformer → computer input | Auxiliary or external speaker output |
| **PTT** (optocoupler collector) | PTT pin on the microphone |
| **GND** on the radio side (optocoupler emitter) | Microphone ground |

Microphone pins differ from one radio to another: check its manual. Do not join the computer's ground to the radio's.

1. With the radio **off**, open the wizard and choose *Serial port (USB)*, the port and the RTS line.
2. Switch it on with a dummy load and press “Test PTT only”: it must transmit for 1 second **and go back**. If it does not transmit,
   try DTR. If it stays transmitting, unplug the USB.
3. Carry on with the volumes in the wizard. With wired PTT, the lead-in beep stays at 100 ms.

CH9 releases the PTT even if the sound fails. If it cannot, it warns you in red. When you plug in the USB or start the computer, the radio may
transmit for an instant: switch it on afterwards.

On **Linux**, `./instalar.sh` grants permission to use the USB port; then log out and back in. If the port does not appear and you have `brltty`,
it grabs CH340 adapters: `sudo apt remove brltty`.

## Getting started

1. Connect the radio, as explained above.
2. Open CH9. The web page appears at <http://localhost:8909/>.
3. Press **Download** to fetch the speech models. The internet is needed only this once.
4. Follow the **setup wizard**: it sets the silence level, radio volume, transmit level and beep.
   Do this on a channel other than 9, because it transmits.
5. In the control panel (☰), link Delta Chat by scanning the QR code with your phone.
6. Under *Backup*, press **Export** and keep the `.zip` on another disk.

Closing the browser does not shut CH9 down: it keeps monitoring. To shut it down, use the ⏻ button on the web
page. Set the computer so that it does not go to sleep.

## Languages

The web page and the alerts are available in Spanish, British English, French, German and Italian. The first time,
the browser's language is used; change it with the flags in the control panel. If you have not altered them, the
synthetic voice and the alert words change too.

## How to reply

| From the phone | What CH9 does |
|---|---|
| Text | Reads it with the synthetic voice in the chosen language |
| Voice note | Transmits your voice, with levelled volume and no long silences |
| `/stop` | Stops the transmission and stops sending you that conversation |
| `/status` | Tells you whether it is listening |

- If you quote an alert, the reply goes to its conversation. Otherwise, to the latest alert.
- It waits for the channel to be clear before speaking. Afterwards it confirms the time of transmission.
- A reply more than 15 minutes old is not transmitted automatically: it stays on the web page with a button.
- Whoever is linked **can speak over your radio**. To approve each reply, turn off
  “Transmit replies without asking for permission” in the control panel.
- You are responsible for what is transmitted: follow the CB radio rules of your country.

After an alert, the earlier messages of that conversation and any that follow are also sent, until there
are 5 minutes of silence or you press “Mute”.

## Conversations

- The bin deletes a conversation. With the tick boxes, or “Select all”, you can **Delete** or
  **Send by email** several at once. It always asks for confirmation.
- The arrow on each message forwards it, with its audio, to the Delta Chat contact. Forwards go out
  one at a time, every 2 seconds, and new alerts go first.
- Deleting removes messages and recordings from CH9 and cannot be undone. It does not remove what has
  already reached the phone, nor the daily text log.
- The switch at the top changes between light and dark themes. In the control panel you can choose the
  background: the radio drawings, an image of yours or plain.

## Backup

**Export** creates `CH9_YYYYMMDD_HH-MM.zip` with messages, recordings, log, settings and your background. If
you enter a passphrase of at least 12 characters, it also includes the Delta Chat identity (its keys
and the linked contact).

- The identity is encrypted with the passphrase. **Everything else is unencrypted**: treat the `.zip` as private.
- Without the passphrase the identity cannot be recovered. Write it down somewhere else, not next to the `.zip`.

**Restore from .zip** replaces whatever is there and restarts CH9. It also lets you move from one system to another.
The previous data stays in the `anterior` folder until the next restore; it contains keys, so delete it when you no
longer need it. If the passphrase is wrong, nothing changes. The web access key, the port and the speech models are not copied.

**Do not use the same identity on two computers at once**: messages would be lost. Close CH9 on the old one before
restoring it on the new one, then check the volumes and the sound input with the wizard.

## Alert words

Capitals and accents make no difference. It looks for whole words: `accident` does not match
“accidents”, but `accident*` matches both. Phrases work too: `power cut`.

## Speech models

| Model | RAM | Download | When |
|---|---|---|---|
| Parakeet v3 | about 900 MB | 488 MB | Automatic with 3 GB of RAM or more, or if the language is not Spanish |
| Zipformer Spanish | about 300 MB | 124 MB | Computers with less memory. More errors with noise |

The synthetic voice takes 67 MB per language: Spanish, Catalan, English, French, Italian, German and
Portuguese. Parakeet understands all of them except Catalan; Zipformer, only Spanish. For a computer without
internet, copy the `modelos` folder from another one.

## Without internet

Listening and transcription work offline. Alerts are queued and go out when the connection returns. To send
alerts **during** an internet outage you need your own Delta Chat server
(<https://github.com/chatmail/relay>) on your local network: enter its name under *More settings* before linking.

## Commands

On Windows, type `CH9-consola.bat` instead of `ch9`.
On macOS, `/Applications/CH9.app/Contents/MacOS/CH9`.

```
ch9                          start the monitor
ch9 --red-local si           open the web page to other computers, with a key
ch9 dispositivos             list the sound inputs
ch9 probar recording.wav     transcribe a WAV and say whether it would raise an alert
ch9 modelo [parakeet|zipformer]
ch9 restaurar backup.tar     recover the identity in a new installation
ch9 cambiar-cuenta           if the server deleted the account
```

On the local network the web page is not encrypted (HTTP): use it only on a network you trust.

## Where everything is kept

Linux `~/.local/share/CH9` · macOS `~/Library/Application Support/CH9` · Windows portable: `datos` folder

The `registro` folder keeps one `.txt` per day with everything heard and transmitted.

It contains the Delta Chat keys **unencrypted** and the recordings: limit who can read it.

## Licences

CH9 is free software under the [GPL-3.0](LICENSE) licence: you may use, change and share it, but if you distribute it you must also provide
the source code, under the same licence. It comes with no warranty.

Piper, which generates the voice, is also GPL-3.0. The Windows and macOS
packages include it, and carry each component's licence in `licencias`. The PTT, the USB permission and the Android audio come from RadioChat (GPL-3.0). Voices: Spanish, German and Portuguese CC0;
English, public domain; French CC-BY 4.0; Catalan CC BY-SA 3.0; Italian, see its `MODEL_CARD`. Parakeet v3 is
CC-BY-4.0. The licence of Zipformer (Kroko, by Banafo) is unclear and may rule out commercial use: check it before distributing.

## Code

| File | Purpose |
|---|---|
| `audio.py` | Continuous capture, threshold, splitting into messages and formats |
| `modelos.py` | Model catalogue and download |
| `voz.py` | Speech to text and text to speech |
| `palabras.py` | Word list search |
| `avisos.py` | Delta Chat: linking, alerts, replies and backup |
| `emision.py` | Lead-in beep, waiting for the channel and transmission |
| `ptt.py` | PTT over serial port or Hamlib |
| `android.py`, `android/` | The Android app |
| `almacen.py` | SQLite store that ties everything together |
| `paquete.py` | Export and restore the `.zip` |
| `textos/` | Translations: one `.json` per language |
| `servidor.py`, `web/` | Local web page |
| `mac.py` | macOS menu bar icon |
| `empaquetar/` | Builds the Windows and macOS packages |

Tests: `pip install -e ".[pruebas]" && pytest`
