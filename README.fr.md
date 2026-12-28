<p><a href="README.md"><img src="ch9/web/banderas/es.svg" width="24" height="16" alt=""> Español</a> &nbsp;·&nbsp; <a href="README.en.md"><img src="ch9/web/banderas/en.svg" width="24" height="16" alt=""> English</a> &nbsp;·&nbsp; <img src="ch9/web/banderas/fr.svg" width="24" height="16" alt=""> <b>Français</b> &nbsp;·&nbsp; <a href="README.de.md"><img src="ch9/web/banderas/de.svg" width="24" height="16" alt=""> Deutsch</a> &nbsp;·&nbsp; <a href="README.it.md"><img src="ch9/web/banderas/it.svg" width="24" height="16" alt=""> Italiano</a></p>

# CH9

Surveille le canal 9 (urgences) de la CB. CH9 enregistre chaque message, le transcrit hors ligne et, s'il
contient **au moins un mot** de votre liste, envoie l'enregistrement et le texte à un contact Delta Chat.
Si le contact répond par texte ou par note vocale, CH9 l'émet à la radio.

> CH9 est une aide pour les personnes à l'écoute, pas un système de secours certifié. Il peut ne pas
> comprendre un message. Il ne remplace ni une personne à l'écoute, ni le 112.

## Installer

| Système | Que prendre |
|---|---|
| Windows 10 et 11 (64 bits) | `CH9-…-Windows-portable.zip` |
| Mac à puce Apple, macOS 14 ou ultérieur | `CH9-…-macOS-Apple-Silicon.dmg` |
| Mac Intel, macOS 13.4 ou ultérieur | `CH9-…-macOS-Intel.dmg` |
| Linux et Raspberry Pi 4 (64 bits) | `./instalar.sh`, depuis le code source. Avec `--servicio`, il démarre avec l'ordinateur |

### Windows

1. Décompressez le `.zip` où vous voulez, même sur une clé USB, et ouvrez `CH9.exe`.
2. Si « Windows a protégé votre ordinateur » s'affiche, cliquez sur *Informations complémentaires* →
   *Exécuter quand même*. Ce message apparaît parce que le programme n'a pas de signature payante.

Rien n'est installé. Tout reste dans le dossier `datos`, à côté de `CH9.exe` : il contient vos clés Delta Chat
non chiffrées, prenez donc soin de cette clé USB. Pour mettre à jour, décompressez la nouvelle version et
déplacez-y votre dossier `datos`, CH9 étant fermé.

### macOS

1. Ouvrez le `.dmg` et glissez CH9 dans *Applications*.
2. Ouvrez-le. macOS le bloque la première fois, car il n'a pas la signature payante d'Apple. Allez dans *Réglages
   Système → Confidentialité et sécurité*, descendez tout en bas et cliquez sur *Ouvrir quand même*.
3. Autorisez le micro. Si aucun son n'arrive, arrêtez CH9 et rouvrez-le.

CH9 apparaît en haut, dans la barre des menus, et non dans le Dock.

## Mettre en marche

1. Reliez le haut-parleur de la radio à l'entrée son, et la sortie son au micro de la radio.
   Activez le **VOX** de la radio.
2. Ouvrez CH9. La page web s'affiche sur <http://localhost:8909/>.
3. Cliquez sur **Télécharger** pour récupérer les modèles vocaux. Internet n'est nécessaire que cette fois-là.
4. Suivez l'**assistant** : il règle le silence, le volume de la radio, le niveau d'émission et le bip.
   Faites-le sur un autre canal que le 9, car il émet.
5. Dans le panneau de contrôle (☰), associez Delta Chat en scannant le code QR avec le téléphone.
6. Dans *Sauvegarde*, cliquez sur **Exporter** et gardez le `.zip` sur un autre disque.

Fermer le navigateur n'arrête pas CH9 : il continue à surveiller. Pour l'arrêter, utilisez le bouton ⏻ de la page
web. Réglez l'ordinateur pour qu'il ne se mette pas en veille.

## Langues

La page web et les alertes existent en espagnol, anglais britannique, français, allemand et italien. La première fois,
la langue du navigateur est utilisée ; changez-la avec les drapeaux du panneau. Si vous ne les avez pas modifiés, la
voix de synthèse et les mots d'alerte changent aussi.

## Comment répondre

| Depuis le téléphone | Ce que fait CH9 |
|---|---|
| Texte | Le lit avec la voix de synthèse de la langue choisie |
| Note vocale | Émet votre voix, avec un volume égalisé et sans longs silences |
| `/arret` | Arrête l'émission et cesse de vous envoyer cette conversation |
| `/etat` | Dit s'il est à l'écoute |

- Si vous citez une alerte, la réponse va à sa conversation. Sinon, à la dernière alerte.
- Avant de parler, il attend que le canal soit libre. Ensuite, il vous confirme l'heure d'émission.
- Une réponse de plus de 15 minutes n'est pas émise automatiquement : elle reste sur la page web avec un bouton.
- La personne associée **peut parler sur votre radio**. Pour autoriser chaque réponse, décochez
  « Émettre les réponses sans demander l'autorisation » dans le panneau.
- Vous êtes responsable de ce qui est émis : respectez la réglementation CB de votre pays.

Après une alerte, les messages précédents de cette conversation et ceux qui suivent sont aussi envoyés,
jusqu'à 5 minutes de silence ou un clic sur « Couper ».

## Conversations

- La corbeille supprime une conversation. Avec les cases, ou « Tout sélectionner », vous pouvez en
  **Supprimer** ou en **Envoyer par e-mail** plusieurs à la fois. Une confirmation est toujours demandée.
- La flèche de chaque message le transfère, avec son audio, au contact Delta Chat. Les transferts partent un par
  un, toutes les 2 secondes, et les nouvelles alertes passent devant.
- Supprimer efface les messages et les enregistrements de CH9, sans retour possible. Ce qui est déjà arrivé
  sur le téléphone et le journal quotidien en texte ne sont pas effacés.
- L'interrupteur du haut change entre thème clair et sombre. Dans le panneau, choisissez le fond :
  les dessins de radio, votre propre image ou un fond uni.

## Sauvegarde

**Exporter** crée `CH9_AAAAMMJJ_HH-MM.zip` avec les messages, les enregistrements, le journal, les réglages et votre
fond. Si vous saisissez une phrase secrète d'au moins 12 caractères, l'identité Delta Chat (ses clés et le contact
associé) est aussi incluse.

- L'identité est chiffrée avec la phrase secrète. **Le reste n'est pas chiffré** : traitez le `.zip` comme privé.
- Sans la phrase secrète, l'identité est irrécupérable. Notez-la ailleurs, pas à côté du `.zip`.

**Restaurer un .zip** remplace ce qui existe et redémarre CH9. Cela permet aussi de passer d'un système à l'autre.
Les données précédentes restent dans le dossier `anterior` jusqu'à la restauration suivante ; il contient des clés,
supprimez-le donc quand vous n'en avez plus besoin. Si la phrase secrète est fausse, rien ne change. La clé d'accès web, le port et
les modèles vocaux ne sont pas copiés.

**N'utilisez pas la même identité sur deux ordinateurs à la fois** : des messages seraient perdus. Fermez CH9 sur l'ancien
avant de la restaurer sur le nouveau, puis vérifiez les volumes et l'entrée son avec l'assistant.

## Mots d'alerte

Majuscules et accents sont ignorés. CH9 cherche des mots entiers : `accident` ne détecte pas
« accidents », mais `accident*` détecte les deux. Les expressions marchent aussi : `panne de courant`.

## Modèles vocaux

| Modèle | RAM | Téléchargement | Quand |
|---|---|---|---|
| Parakeet v3 | environ 900 Mo | 488 Mo | Automatique avec 3 Go de RAM ou plus, ou si la langue n'est pas l'espagnol |
| Zipformer espagnol | environ 300 Mo | 124 Mo | Ordinateurs avec moins de mémoire. Plus d'erreurs avec du bruit |

La voix de synthèse occupe 67 Mo par langue : espagnol, catalan, anglais, français, italien, allemand et
portugais. Parakeet les comprend toutes sauf le catalan ; Zipformer, seulement l'espagnol. Pour un ordinateur sans
internet, copiez le dossier `modelos` d'un autre.

## Sans internet

L'écoute et la transcription fonctionnent hors ligne. Les alertes attendent et partent au retour de la
connexion. Pour alerter **pendant** une coupure d'internet, il faut votre propre serveur Delta Chat
(<https://github.com/chatmail/relay>) sur votre réseau local : saisissez son nom dans *Plus de réglages* avant d'associer.

## Commandes

Sous Windows, tapez `CH9-consola.bat` au lieu de `ch9`.
Sous macOS, `/Applications/CH9.app/Contents/MacOS/CH9`.

```
ch9                          démarre le moniteur
ch9 --red-local si           ouvre la page web aux autres ordinateurs, avec une clé
ch9 dispositivos             liste les entrées son
ch9 probar fichier.wav       transcrit un WAV et dit s'il déclencherait une alerte
ch9 modelo [parakeet|zipformer]
ch9 restaurar copie.tar      récupère l'identité dans une nouvelle installation
ch9 cambiar-cuenta           si le serveur a supprimé le compte
```

Sur le réseau local, la page web n'est pas chiffrée (HTTP) : ne l'utilisez que sur un réseau de confiance.

## Où tout est conservé

Linux `~/.local/share/CH9` · macOS `~/Library/Application Support/CH9` · Windows portable : dossier `datos`

Le dossier `registro` garde un `.txt` par jour avec tout ce qui a été entendu et émis.

Il contient les clés Delta Chat **non chiffrées** et les enregistrements : limitez qui peut le lire.

## Licences

Piper, qui génère la voix, est sous GPL-3.0 ; tenez-en compte si vous distribuez CH9 avec lui. Les paquets Windows et macOS
l'incluent et contiennent la licence de chaque composant dans `licencias`. Voix : espagnol, allemand et portugais CC0 ;
anglais, domaine public ; français CC-BY 4.0 ; catalan CC BY-SA 3.0 ; italien, voir son `MODEL_CARD`. Parakeet v3 est sous
CC-BY-4.0. La licence de Zipformer (Kroko, de Banafo) n'est pas claire et peut exclure l'usage commercial : vérifiez-la avant de le distribuer.

## Code

| Fichier | Rôle |
|---|---|
| `audio.py` | Capture continue, seuil, découpage en messages et formats |
| `modelos.py` | Catalogue et téléchargement des modèles |
| `voz.py` | Voix vers texte et texte vers voix |
| `palabras.py` | Recherche dans la liste de mots |
| `avisos.py` | Delta Chat : association, alertes, réponses et sauvegarde |
| `emision.py` | Bip VOX, attente du canal et émission |
| `almacen.py` | Base SQLite qui relie l'ensemble |
| `paquete.py` | Exporter et restaurer le `.zip` |
| `textos/` | Traductions : un `.json` par langue |
| `servidor.py`, `web/` | Page web locale |
| `mac.py` | Icône dans la barre des menus de macOS |
| `empaquetar/` | Crée les paquets Windows et macOS |

Tests : `pip install -e ".[pruebas]" && pytest`
