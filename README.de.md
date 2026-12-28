<p><a href="README.md"><img src="ch9/web/banderas/es.svg" width="24" height="16" alt=""> Español</a> &nbsp;·&nbsp; <a href="README.en.md"><img src="ch9/web/banderas/en.svg" width="24" height="16" alt=""> English</a> &nbsp;·&nbsp; <a href="README.fr.md"><img src="ch9/web/banderas/fr.svg" width="24" height="16" alt=""> Français</a> &nbsp;·&nbsp; <img src="ch9/web/banderas/de.svg" width="24" height="16" alt=""> <b>Deutsch</b> &nbsp;·&nbsp; <a href="README.it.md"><img src="ch9/web/banderas/it.svg" width="24" height="16" alt=""> Italiano</a></p>

# CH9

Überwacht einen Notrufkanal: CB-Funk-Kanal 9 vom Computer aus oder PMR-446-Kanal 7 vom Android-Handy aus. CH9 nimmt jede Nachricht auf, transkribiert sie offline und schickt,
wenn **mindestens ein Wort** deiner Liste vorkommt, Aufnahme und Text an einen Delta-Chat-Kontakt. Antwortet
der Kontakt mit Text oder einer Sprachnachricht, sendet CH9 die Antwort über Funk.

> CH9 ist eine Hilfe für Menschen, die mithören, kein zertifiziertes Notrufsystem. Es kann eine Nachricht
> falsch oder gar nicht verstehen. Es ersetzt weder einen Menschen am Funkgerät noch den Notruf 112.

## Installieren

| System | Was du brauchst |
|---|---|
| Windows 10 und 11 (64 Bit) | `CH9-…-Windows-portable.zip` |
| Mac mit Apple-Chip, macOS 14 oder neuer | `CH9-…-macOS-Apple-Silicon.dmg` |
| Mac mit Intel, macOS 13.4 oder neuer | `CH9-…-macOS-Intel.dmg` |
| Linux und Raspberry Pi 4 (64 Bit) | `./instalar.sh` aus dem Quellcode. Mit `--servicio` startet es mit dem Computer |
| Android 7 oder neuer (64 Bit) | `CH9-…-Android.apk` |
| Android mit 32 Bit (manche Handys mit 2 GB, etwa das Samsung A10) | `CH9-…-Android-32bits.apk` |

### Windows

1. Entpacke die `.zip`, wo du möchtest, auch auf einem USB-Stick, und öffne `CH9.exe`.
2. Erscheint „Der Computer wurde durch Windows geschützt“, klicke auf *Weitere Informationen* → *Trotzdem
   ausführen*. Die Meldung kommt, weil das Programm keine kostenpflichtige Signatur hat.

Es wird nichts installiert. Alles bleibt im Ordner `datos` neben `CH9.exe`. Er enthält deine Delta-Chat-Schlüssel
unverschlüsselt, pass also auf den USB-Stick auf. Zum Aktualisieren entpackst du die neue Version und verschiebst
bei geschlossenem CH9 deinen Ordner `datos` hinein.

### macOS

1. Öffne die `.dmg` und ziehe CH9 in den Ordner *Programme*.
2. Öffne es. macOS blockiert es beim ersten Mal, weil es keine kostenpflichtige Apple-Signatur hat. Öffne
   *Systemeinstellungen → Datenschutz & Sicherheit*, scrolle ganz nach unten und klicke auf *Dennoch öffnen*.
3. Erlaube den Zugriff auf das Mikrofon. Kommt kein Ton an, beende CH9 und öffne es erneut.

CH9 erscheint oben in der Menüleiste, nicht im Dock.

### Android

Zum Überwachen von **PMR-446-Kanal 7** mit Handfunkgerät und APRS-Kabel. Gesendet wird hier über das VOX des Funkgeräts: PTT per Kabel gibt es nicht.

1. Installiere die `.apk`. Das Handy fragt nach der Berechtigung, Apps aus dieser Quelle zu installieren.
2. Erlaube das Mikrofon: Darüber kommt der Ton des Funkgeräts. Tippe oben auf **Herunterladen**, um das Sprachmodell über WLAN zu holen: 488 MB (124 bei der 32-Bit-Version, die nur Spanisch versteht).
3. Verbinde Handy und Funkgerät mit dem Kabel. Stelle am Funkgerät VOX auf höchste Empfindlichkeit und schalte Roger-Beep,
   Tastentöne und Zweikanalüberwachung aus. Folge dem Assistenten.
4. Schalte am Handy „Bitte nicht stören“ ein: Jeder Ton würde über Funk gesendet.
5. Schalte im Bedienfeld unter *Dieses Handy* das Akkusparen aus. Lass das Handy am Ladegerät.

Es hört auch bei ausgeschaltetem Bildschirm weiter zu. Texte liest die Stimme des Handys vor: Installiere die deiner Sprache unter
*Dieses Handy → Stimmen des Handys*. „Anhören“ läuft über den Lautsprecher des Handys, nie über das Kabel. Für PMR 446 hat jedes Land
eigene Regeln zum Anschluss von Geräten und zum unbeaufsichtigten Senden: Informiere dich.

## CB-Funkgerät anschließen

27-MHz-Geräte haben meist kein VOX. Geeignet ist jedes Interface mit Audioein- und -ausgang und PTT über einen seriellen USB-Anschluss (EasyDigi
und ähnliche), Hamlib oder, falls das Funkgerät es hat, VOX. Das System stammt aus [RadioChat](https://github.com/maxlinux2000/RadioChat).

| Interface | Funkgerät |
|---|---|
| Computerausgang → Übertrager → **TX-Audio** | Audioeingang der Mikrofonbuchse |
| **RX-Audio** → Übertrager → Computereingang | Zusatz- oder externer Lautsprecherausgang |
| **PTT** (Kollektor des Optokopplers) | PTT-Pin des Mikrofons |
| **GND** der Funkseite (Emitter des Optokopplers) | Masse des Mikrofons |

Die Mikrofonbelegung ist von Gerät zu Gerät verschieden: Sieh im Handbuch nach. Verbinde die Masse des Computers nicht mit der des Funkgeräts.

1. Öffne bei **ausgeschaltetem** Funkgerät den Assistenten und wähle *Serieller Anschluss (USB)*, den Anschluss und die Leitung RTS.
2. Schalte es mit Dummyload ein und klicke auf „Nur PTT testen“: Es muss 1 Sekunde senden **und dann aufhören**. Sendet es nicht,
   versuche DTR. Sendet es weiter, ziehe den USB-Stecker.
3. Mach im Assistenten mit den Lautstärken weiter. Bei PTT per Kabel bleibt der Piepton vorab bei 100 ms.

CH9 lässt PTT auch dann los, wenn der Ton ausfällt. Gelingt das nicht, warnt es in Rot. Beim Einstecken des USB-Kabels oder beim Start des Computers kann das
Funkgerät kurz senden: Schalte es danach ein.

Unter **Linux** erteilt `./instalar.sh` die Berechtigung für den USB-Anschluss; melde dich danach neu an. Erscheint der Anschluss nicht und ist `brltty`
installiert, belegt es CH340-Adapter: `sudo apt remove brltty`.

## In Betrieb nehmen

1. Schließe das Funkgerät an, wie oben beschrieben.
2. Öffne CH9. Die Webseite erscheint unter <http://localhost:8909/>.
3. Klicke auf **Herunterladen**, um die Sprachmodelle zu holen. Nur dieses eine Mal ist Internet nötig.
4. Folge dem **Assistenten**: Er stellt Stille, Lautstärke des Funkgeräts, Sendepegel und Piepton ein.
   Mach das auf einem anderen Kanal als 9, denn dabei wird gesendet.
5. Verknüpfe im Bedienfeld (☰) Delta Chat, indem du den QR-Code mit dem Handy scannst.
6. Klicke unter *Sicherung* auf **Exportieren** und bewahre die `.zip` auf einem anderen Datenträger auf.

Den Browser zu schließen beendet CH9 nicht: Es überwacht weiter. Zum Beenden dient die Taste ⏻ auf der Webseite.
Stelle den Computer so ein, dass er nicht in den Ruhezustand geht.

## Sprachen

Webseite und Alarme gibt es auf Spanisch, britischem Englisch, Französisch, Deutsch und Italienisch. Beim ersten Mal
gilt die Sprache des Browsers; du änderst sie mit den Flaggen im Bedienfeld. Hast du sie nicht selbst angepasst,
wechseln auch die synthetische Stimme und die Alarmwörter.

## So antwortest du

| Vom Handy | Was CH9 tut |
|---|---|
| Text | Liest ihn mit der synthetischen Stimme der gewählten Sprache vor |
| Sprachnachricht | Sendet deine Stimme mit angeglichener Lautstärke und ohne lange Pausen |
| `/stopp` | Beendet die Aussendung und schickt dir dieses Gespräch nicht weiter |
| `/status` | Sagt dir, ob es zuhört |

- Zitierst du einen Alarm, geht die Antwort an dessen Gespräch. Sonst an den letzten Alarm.
- Vor dem Sprechen wartet es, bis der Kanal frei ist. Danach bestätigt es dir die Sendezeit.
- Eine mehr als 15 Minuten alte Antwort wird nicht automatisch gesendet: Sie bleibt mit einer Schaltfläche auf der Webseite.
- Wer verknüpft ist, **kann über dein Funkgerät sprechen**. Um jede Antwort freizugeben, schalte im
  Bedienfeld „Antworten ohne Nachfrage senden“ aus.
- Du bist für das Gesendete verantwortlich: Beachte die CB-Funk-Vorschriften deines Landes.

Nach einem Alarm werden auch die vorherigen und die folgenden Nachrichten dieses Gesprächs geschickt,
bis 5 Minuten Stille herrscht oder du auf „Stumm“ klickst.

## Gespräche

- Der Papierkorb löscht ein Gespräch. Mit den Kästchen oder „Alle auswählen“ kannst du mehrere auf einmal
  **Löschen** oder **Per E-Mail senden**. Es wird immer nachgefragt.
- Der Pfeil an jeder Nachricht leitet sie samt Ton an den Delta-Chat-Kontakt weiter. Weiterleitungen gehen einzeln
  alle 2 Sekunden hinaus, neue Alarme haben Vorrang.
- Löschen entfernt Nachrichten und Aufnahmen endgültig aus CH9. Was schon auf dem Handy ist und das
  tägliche Textprotokoll bleiben erhalten.
- Der Schalter oben wechselt zwischen hellem und dunklem Design. Im Bedienfeld wählst du den Hintergrund:
  die Funk-Zeichnungen, ein eigenes Bild oder einfarbig.

## Sicherung

**Exportieren** erstellt `CH9_JJJJMMTT_HH-MM.zip` mit Nachrichten, Aufnahmen, Protokoll, Einstellungen und deinem
Hintergrund. Gibst du eine Passphrase mit mindestens 12 Zeichen ein, ist auch die Delta-Chat-Identität
enthalten (ihre Schlüssel und der verknüpfte Kontakt).

- Die Identität ist mit der Passphrase verschlüsselt. **Alles andere ist unverschlüsselt**: Behandle die `.zip` vertraulich.
- Ohne die Passphrase ist die Identität verloren. Notiere sie woanders, nicht neben der `.zip`.

**.zip laden** ersetzt das Vorhandene und startet CH9 neu. So kannst du auch von einem System zum anderen wechseln.
Der bisherige Stand bleibt bis zum nächsten Laden im Ordner `anterior`; er enthält Schlüssel, lösche ihn also, wenn du ihn nicht
mehr brauchst. Ist die Passphrase falsch, ändert sich nichts. Zugangsschlüssel der Webseite, Port und Sprachmodelle werden nicht kopiert.

**Verwende dieselbe Identität nicht auf zwei Computern gleichzeitig**: Nachrichten gingen verloren. Schließe CH9 auf dem alten,
bevor du sie auf dem neuen lädst, und prüfe dann mit dem Assistenten Lautstärken und Toneingang.

## Alarmwörter

Groß- und Kleinschreibung sowie Akzente und Umlautpunkte spielen keine Rolle. Gesucht werden ganze Wörter: `unfall` erkennt
„Unfälle“ oder „Unfallstelle“ nicht; `unfall*` erkennt beide. Auch Ausdrücke gehen: `kein strom`.

## Sprachmodelle

| Modell | RAM | Download | Wann |
|---|---|---|---|
| Parakeet v3 | etwa 900 MB | 488 MB | Automatisch ab 3 GB RAM oder wenn die Sprache nicht Spanisch ist |
| Zipformer Spanisch | etwa 300 MB | 124 MB | Computer mit weniger Speicher. Mehr Fehler bei Rauschen |

Die synthetische Stimme braucht 67 MB pro Sprache: Spanisch, Katalanisch, Englisch, Französisch, Italienisch, Deutsch und
Portugiesisch. Parakeet versteht alle außer Katalanisch; Zipformer nur Spanisch. Für einen Computer ohne Internet
kopierst du den Ordner `modelos` von einem anderen.

## Ohne Internet

Mithören und Transkribieren funktionieren offline. Alarme warten und gehen hinaus, sobald die Verbindung wieder da
ist. Um **während** eines Internetausfalls zu alarmieren, brauchst du einen eigenen Delta-Chat-Server
(<https://github.com/chatmail/relay>) im lokalen Netz: Trage seinen Namen vor dem Verknüpfen unter *Weitere Einstellungen* ein.

## Befehle

Unter Windows gibst du `CH9-consola.bat` statt `ch9` ein.
Unter macOS `/Applications/CH9.app/Contents/MacOS/CH9`.

```
ch9                          startet den Monitor
ch9 --red-local si           öffnet die Webseite für andere Computer, mit Schlüssel
ch9 dispositivos             listet die Toneingänge auf
ch9 probar aufnahme.wav      transkribiert eine WAV und sagt, ob sie Alarm auslösen würde
ch9 modelo [parakeet|zipformer]
ch9 restaurar sicherung.tar  stellt die Identität in einer neuen Installation wieder her
ch9 cambiar-cuenta           falls der Server das Konto gelöscht hat
```

Im lokalen Netz ist die Webseite nicht verschlüsselt (HTTP): Nutze sie nur in einem vertrauenswürdigen Netz.

## Wo alles gespeichert wird

Linux `~/.local/share/CH9` · macOS `~/Library/Application Support/CH9` · Windows portabel: Ordner `datos`

Der Ordner `registro` enthält pro Tag eine `.txt` mit allem Gehörten und Gesendeten.

Dort liegen die Delta-Chat-Schlüssel **unverschlüsselt** und die Aufnahmen: Beschränke, wer sie lesen kann.

## Lizenzen

CH9 ist freie Software unter der Lizenz [GPL-3.0](LICENSE): Du darfst es benutzen, ändern und weitergeben. Gibst du es weiter, musst du auch
den Quellcode unter derselben Lizenz bereitstellen. Es gibt keine Gewährleistung.

Piper, das die Stimme erzeugt, steht ebenfalls unter GPL-3.0. Die Pakete für Windows und macOS
enthalten es, und die Lizenzen aller Komponenten liegen in `licencias`. PTT, USB-Berechtigung und Android-Audio stammen aus RadioChat (GPL-3.0). Stimmen: Spanisch, Deutsch und Portugiesisch CC0; Englisch
gemeinfrei; Französisch CC-BY 4.0; Katalanisch CC BY-SA 3.0; Italienisch siehe `MODEL_CARD`. Parakeet v3 steht unter CC-BY-4.0.
Die Lizenz von Zipformer (Kroko, von Banafo) ist unklar und schließt kommerzielle Nutzung möglicherweise aus: Prüfe sie vor der Weitergabe.

## Code

| Datei | Aufgabe |
|---|---|
| `audio.py` | Laufende Aufnahme, Schwelle, Aufteilung in Nachrichten und Formate |
| `modelos.py` | Verzeichnis und Download der Modelle |
| `voz.py` | Sprache zu Text und Text zu Sprache |
| `palabras.py` | Suche in der Wortliste |
| `avisos.py` | Delta Chat: Verknüpfung, Alarme, Antworten und Sicherung |
| `emision.py` | Piepton vorab, Warten auf den Kanal und Senden |
| `ptt.py` | PTT über seriellen Anschluss oder Hamlib |
| `android.py`, `android/` | Die Android-App |
| `almacen.py` | SQLite-Datenbank, die alles verbindet |
| `paquete.py` | `.zip` exportieren und laden |
| `textos/` | Übersetzungen: eine `.json` pro Sprache |
| `servidor.py`, `web/` | Lokale Webseite |
| `mac.py` | Symbol in der Menüleiste von macOS |
| `empaquetar/` | Erstellt die Pakete für Windows und macOS |

Tests: `pip install -e ".[pruebas]" && pytest`
