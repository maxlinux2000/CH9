<p><a href="README.md"><img src="ch9/web/banderas/es.svg" width="24" height="16" alt=""> Español</a> &nbsp;·&nbsp; <a href="README.en.md"><img src="ch9/web/banderas/en.svg" width="24" height="16" alt=""> English</a> &nbsp;·&nbsp; <a href="README.fr.md"><img src="ch9/web/banderas/fr.svg" width="24" height="16" alt=""> Français</a> &nbsp;·&nbsp; <img src="ch9/web/banderas/de.svg" width="24" height="16" alt=""> <b>Deutsch</b> &nbsp;·&nbsp; <a href="README.it.md"><img src="ch9/web/banderas/it.svg" width="24" height="16" alt=""> Italiano</a></p>

# CH9

Überwacht den CB-Funk-Kanal 9 (Notruf). CH9 nimmt jede Nachricht auf, transkribiert sie offline und schickt,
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

## In Betrieb nehmen

1. Verbinde den Lautsprecher des Funkgeräts mit dem Toneingang und den Tonausgang mit dem Mikrofoneingang
   des Funkgeräts. Schalte am Funkgerät **VOX** ein.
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

Piper, das die Stimme erzeugt, steht unter GPL-3.0; beachte das, wenn du CH9 damit weitergibst. Die Pakete für Windows und macOS
enthalten es, und die Lizenzen aller Komponenten liegen in `licencias`. Stimmen: Spanisch, Deutsch und Portugiesisch CC0; Englisch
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
| `emision.py` | VOX-Piepton, Warten auf den Kanal und Senden |
| `almacen.py` | SQLite-Datenbank, die alles verbindet |
| `paquete.py` | `.zip` exportieren und laden |
| `textos/` | Übersetzungen: eine `.json` pro Sprache |
| `servidor.py`, `web/` | Lokale Webseite |
| `mac.py` | Symbol in der Menüleiste von macOS |
| `empaquetar/` | Erstellt die Pakete für Windows und macOS |

Tests: `pip install -e ".[pruebas]" && pytest`
