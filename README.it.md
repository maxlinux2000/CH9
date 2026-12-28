<p><a href="README.md"><img src="ch9/web/banderas/es.svg" width="24" height="16" alt=""> Español</a> &nbsp;·&nbsp; <a href="README.en.md"><img src="ch9/web/banderas/en.svg" width="24" height="16" alt=""> English</a> &nbsp;·&nbsp; <a href="README.fr.md"><img src="ch9/web/banderas/fr.svg" width="24" height="16" alt=""> Français</a> &nbsp;·&nbsp; <a href="README.de.md"><img src="ch9/web/banderas/de.svg" width="24" height="16" alt=""> Deutsch</a> &nbsp;·&nbsp; <img src="ch9/web/banderas/it.svg" width="24" height="16" alt=""> <b>Italiano</b></p>

# CH9

Sorveglia un canale di emergenza: il 9 della banda cittadina, da un computer, o il 7 del PMR 446, da un telefono Android. Registra ogni messaggio, lo trascrive senza connessione
e, se contiene **almeno una parola** del tuo elenco, invia la registrazione e il testo a un contatto di Delta Chat.
Se il contatto risponde con un testo o una nota vocale, CH9 lo trasmette via radio.

> CH9 è un aiuto per chi ascolta, non un sistema di soccorso certificato. Può non capire un
> messaggio. Non sostituisce una persona in ascolto né il 112.

## Installare

| Sistema | Cosa usare |
|---|---|
| Windows 10 e 11 (64 bit) | `CH9-…-Windows-portable.zip` |
| Mac con chip Apple, macOS 14 o successivo | `CH9-…-macOS-Apple-Silicon.dmg` |
| Mac con Intel, macOS 13.4 o successivo | `CH9-…-macOS-Intel.dmg` |
| Linux e Raspberry Pi 4 (64 bit) | `./instalar.sh`, dal codice sorgente. Con `--servicio` parte insieme al computer |
| Android 7 o successivo (64 bit) | `CH9-…-Android.apk` |
| Android a 32 bit (alcuni telefoni da 2 GB, come il Samsung A10) | `CH9-…-Android-32bits.apk` |

### Windows

1. Estrai il `.zip` dove vuoi, anche su una chiavetta USB, e apri `CH9.exe`.
2. Se appare «PC protetto da Windows», premi *Ulteriori informazioni* → *Esegui comunque*. Compare
   perché il programma non ha una firma a pagamento.

Non installa nulla. Tutto resta nella cartella `datos`, accanto a `CH9.exe`: contiene le tue chiavi di Delta Chat
non cifrate, quindi abbi cura di quella chiavetta. Per aggiornare, estrai la nuova versione e sposta lì la tua
cartella `datos`, con CH9 chiuso.

### macOS

1. Apri il `.dmg` e trascina CH9 in *Applicazioni*.
2. Aprilo. La prima volta macOS lo blocca perché non ha la firma a pagamento di Apple. Vai in *Impostazioni di
   Sistema → Privacy e sicurezza*, scorri fino in fondo e premi *Apri comunque*.
3. Consenti l'uso del microfono. Se non arriva suono, spegni CH9 e riaprilo.

CH9 appare in alto, nella barra dei menu, non nel Dock.

### Android

Per sorvegliare il **canale 7 del PMR 446** con una ricetrasmittente e un cavo APRS. Qui si trasmette con il VOX della ricetrasmittente: non c'è PTT via cavo.

1. Installa il `.apk`. Il telefono chiederà il permesso di installare app da quella provenienza.
2. Consenti il microfono: da lì entra il suono della ricetrasmittente. Premi **Scarica**, in alto, per ottenere il modello vocale con il Wi-Fi: 488 MB (124 nella versione a 32 bit, che capisce solo lo spagnolo).
3. Unisci il telefono e la ricetrasmittente con il cavo. Su quest'ultima metti il VOX alla sensibilità massima e togli il roger beep,
   il suono dei tasti e il doppio ascolto. Segui la guida.
4. Attiva «Non disturbare» sul telefono: qualsiasi suono uscirebbe via radio.
5. Nel pannello, in *Questo telefono*, disattiva il risparmio batteria. Lascia il telefono in carica.

Continua ad ascoltare a schermo spento. I testi li legge la voce del telefono: installa quella della tua lingua in
*Questo telefono → Voci del telefono*. Il pulsante «Ascolta» suona dall'altoparlante del telefono, mai dal cavo. Per il PMR 446 ogni Paese ha
le sue norme sul collegamento di apparecchi e sulla trasmissione non presidiata: consultale.

## Collegare la radio CB

Le radio a 27 MHz di solito non hanno il VOX. Va bene qualsiasi interfaccia con audio in ingresso e in uscita e PTT su porta seriale USB (EasyDigi
e simili), oppure Hamlib o, se la radio lo ha, il VOX. Il sistema è quello di [RadioChat](https://github.com/maxlinux2000/RadioChat).

| Interfaccia | Radio |
|---|---|
| Uscita del computer → trasformatore → **audio TX** | Ingresso audio del connettore del microfono |
| **Audio RX** → trasformatore → ingresso del computer | Uscita ausiliaria o altoparlante esterno |
| **PTT** (collettore dell'optoisolatore) | Piedino PTT del microfono |
| **GND** lato radio (emettitore dell'optoisolatore) | Massa del microfono |

I piedini del microfono cambiano da una radio all'altra: guarda il manuale. Non unire la massa del computer a quella della radio.

1. A radio **spenta**, apri la guida e scegli *Porta seriale (USB)*, la porta e la linea RTS.
2. Accendila con un carico fittizio e premi «Prova solo il PTT»: deve trasmettere 1 secondo **e tornare in ricezione**. Se non trasmette,
   prova DTR. Se resta in trasmissione, scollega l'USB.
3. Prosegui la guida con i volumi. Con il PTT via cavo, il bip iniziale resta a 100 ms.

CH9 rilascia il PTT anche se il suono si blocca. Se non ci riesce, avvisa in rosso. Quando colleghi l'USB o accendi il computer, la radio può
trasmettere per un istante: accendila dopo.

Su **Linux**, `./instalar.sh` dà il permesso di usare la porta USB; poi esci dalla sessione e rientra. Se la porta non appare e hai `brltty`,
questo si appropria degli adattatori CH340: `sudo apt remove brltty`.

## Mettere in funzione

1. Collega la radio, come spiegato sopra.
2. Apri CH9. La pagina web appare su <http://localhost:8909/>.
3. Premi **Scarica** per ottenere i modelli vocali. Internet serve solo questa volta.
4. Segui la **guida**: regola silenzio, volume della radio, livello di trasmissione e bip.
   Fallo su un canale diverso dal 9, perché trasmette.
5. Nel pannello di controllo (☰), collega Delta Chat scansionando il codice QR con il telefono.
6. In *Copia di sicurezza*, premi **Esporta** e conserva il `.zip` su un altro disco.

Chiudere il browser non spegne CH9: continua a sorvegliare. Per spegnerlo, usa il pulsante ⏻ della pagina web.
Imposta il computer in modo che non vada in sospensione.

## Lingue

La pagina web e gli avvisi sono in spagnolo, inglese britannico, francese, tedesco e italiano. La prima volta si usa
la lingua del browser; si cambia con le bandiere del pannello. Se non le hai modificate, cambiano anche la voce
sintetica e le parole di allerta.

## Come rispondere

| Dal telefono | Cosa fa CH9 |
|---|---|
| Testo | Lo legge con la voce sintetica della lingua scelta |
| Nota vocale | Trasmette la tua voce, con il volume uniformato e senza lunghi silenzi |
| `/ferma` | Ferma la trasmissione e smette di inviarti quella conversazione |
| `/stato` | Dice se è in ascolto |

- Se citi un avviso, la risposta va alla sua conversazione. Altrimenti, all'ultima allerta.
- Prima di parlare aspetta che il canale sia libero. Poi ti conferma l'ora di trasmissione.
- Una risposta di oltre 15 minuti fa non viene trasmessa da sola: resta nella pagina web con un pulsante.
- Chi è collegato **può parlare dalla tua radio**. Per autorizzare ogni risposta, disattiva
  «Trasmetti le risposte senza chiedere il permesso» nel pannello.
- Sei responsabile di ciò che viene trasmesso: rispetta le norme CB del tuo Paese.

Dopo un'allerta vengono inviati anche i messaggi precedenti di quella conversazione e quelli che seguono,
finché non ci sono 5 minuti di silenzio o premi «Silenzia».

## Conversazioni

- Il cestino elimina una conversazione. Con le caselle, o con «Seleziona tutte», puoi scegliere **Elimina**
  o **Invia per e-mail** per più conversazioni insieme. Chiede sempre conferma.
- La freccia di ogni messaggio lo inoltra, con il suo audio, al contatto di Delta Chat. Gli inoltri partono uno alla
  volta, ogni 2 secondi, e le nuove allerte passano davanti.
- Eliminare cancella messaggi e registrazioni da CH9 e non si può annullare. Non cancella ciò che è già
  arrivato al telefono né il registro giornaliero di testo.
- L'interruttore in alto passa dal tema chiaro a quello scuro. Nel pannello puoi scegliere lo sfondo:
  i disegni di radio, una tua immagine o tinta unita.

## Copia di sicurezza

**Esporta** crea `CH9_AAAAMMGG_HH-MM.zip` con messaggi, registrazioni, registro, impostazioni e il tuo sfondo. Se
scrivi una frase segreta di almeno 12 caratteri, include anche l'identità di Delta Chat (le sue chiavi e il
contatto collegato).

- L'identità è cifrata con la frase. **Il resto non è cifrato**: tratta il `.zip` come privato.
- Senza la frase l'identità non si può recuperare. Annotala altrove, non accanto al `.zip`.

**Carica un .zip** sostituisce ciò che c'è e riavvia CH9. Serve anche per passare da un sistema all'altro.
I dati precedenti restano nella cartella `anterior` fino al caricamento successivo; contiene chiavi, quindi eliminala quando non ti
serve più. Se la frase è sbagliata, non cambia nulla. La chiave della pagina web, la porta e i modelli vocali non vengono copiati.

**Non usare la stessa identità su due computer contemporaneamente**: si perderebbero messaggi. Chiudi CH9 su quello vecchio prima
di caricarla su quello nuovo, poi controlla con la guida i volumi e l'ingresso audio.

## Parole di allerta

Non distingue maiuscole né accenti. Cerca parole intere: `incidente` non rileva
«incidenti», ma `incident*` rileva entrambe. Valgono anche le frasi: `senza corrente`.

## Modelli vocali

| Modello | RAM | Download | Quando |
|---|---|---|---|
| Parakeet v3 | circa 900 MB | 488 MB | Automatico con 3 GB di RAM o più, o se la lingua non è lo spagnolo |
| Zipformer spagnolo | circa 300 MB | 124 MB | Computer con meno memoria. Più errori con il rumore |

La voce sintetica occupa 67 MB per lingua: spagnolo, catalano, inglese, francese, italiano, tedesco e
portoghese. Parakeet le capisce tutte tranne il catalano; Zipformer, solo lo spagnolo. Per un computer senza
internet, copia la cartella `modelos` da un altro.

## Senza internet

L'ascolto e la trascrizione funzionano senza rete. Gli avvisi restano in coda e partono quando torna la
connessione. Per avvisare **durante** un'interruzione di internet serve un tuo server Delta Chat
(<https://github.com/chatmail/relay>) nella rete locale: scrivi il suo nome in *Altre impostazioni* prima di collegare.

## Comandi

Su Windows, scrivi `CH9-consola.bat` al posto di `ch9`.
Su macOS, `/Applications/CH9.app/Contents/MacOS/CH9`.

```
ch9                          avvia il monitor
ch9 --red-local si           apre la pagina web ad altri computer, con chiave
ch9 dispositivos             elenca gli ingressi audio
ch9 probar registrazione.wav trascrive un WAV e dice se darebbe l'allerta
ch9 modelo [parakeet|zipformer]
ch9 restaurar copia.tar      recupera l'identità in una nuova installazione
ch9 cambiar-cuenta           se il server ha eliminato l'account
```

Nella rete locale la pagina web non è cifrata (HTTP): usala solo in una rete di fiducia.

## Dove si conserva tutto

Linux `~/.local/share/CH9` · macOS `~/Library/Application Support/CH9` · Windows portatile: cartella `datos`

La cartella `registro` conserva un `.txt` al giorno con tutto ciò che è stato sentito e trasmesso.

Contiene le chiavi di Delta Chat **non cifrate** e le registrazioni: limita chi può leggerla.

## Licenze

CH9 è software libero con licenza [GPL-3.0](LICENSE): puoi usarlo, modificarlo e condividerlo, ma se lo distribuisci devi fornire anche
il codice sorgente, con la stessa licenza. È offerto senza garanzia.

Piper, che genera la voce, è anch'esso GPL-3.0. I pacchetti per Windows e macOS
lo includono e portano le licenze di ogni componente in `licencias`. Il PTT, il permesso USB e l'audio di Android vengono da RadioChat (GPL-3.0). Voci: spagnolo, tedesco e portoghese CC0; inglese, pubblico
dominio; francese CC-BY 4.0; catalano CC BY-SA 3.0; italiano, consulta il suo `MODEL_CARD`. Parakeet v3 è CC-BY-4.0. La licenza di
Zipformer (Kroko, di Banafo) non è chiara e può escludere l'uso commerciale: verificala prima di distribuirlo.

## Codice

| File | Funzione |
|---|---|
| `audio.py` | Cattura continua, soglia, divisione in messaggi e formati |
| `modelos.py` | Catalogo e download dei modelli |
| `voz.py` | Da voce a testo e da testo a voce |
| `palabras.py` | Ricerca nell'elenco di parole |
| `avisos.py` | Delta Chat: collegamento, avvisi, risposte e copia |
| `emision.py` | Bip iniziale, attesa del canale e trasmissione |
| `ptt.py` | PTT su porta seriale o Hamlib |
| `android.py`, `android/` | La app Android |
| `almacen.py` | Archivio SQLite che unisce le parti |
| `paquete.py` | Esportare e caricare il `.zip` |
| `textos/` | Traduzioni: un `.json` per lingua |
| `servidor.py`, `web/` | Pagina web locale |
| `mac.py` | Icona nella barra dei menu di macOS |
| `empaquetar/` | Crea i pacchetti per Windows e macOS |

Test: `pip install -e ".[pruebas]" && pytest`
