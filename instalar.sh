#!/usr/bin/env bash
# Instala CH9 en Linux, macOS y Raspberry Pi (64 bits). No toca la red, el DNS ni GRUB.
# Uso: ./instalar.sh [--servicio]     --servicio: arranque automático (Linux con systemd)
set -euo pipefail
cd "$(dirname "$0")"
# Mensajes: español, inglés, francés, alemán e italiano, según el idioma del sistema.
idioma="${LC_ALL:-${LC_MESSAGES:-${LANG:-es}}}"
di() { case "$idioma" in en*) echo "$2";; fr*) echo "$3";; de*) echo "$4";; it*) echo "$5";; *) echo "$1";; esac; }
servicio=no; [ "${1:-}" = "--servicio" ] && servicio=si
if [ "$(id -u)" = 0 ]; then di "Ejecútalo con tu usuario normal, sin sudo." "Run it as your normal user, without sudo." \
  "Lancez-le avec votre utilisateur normal, sans sudo." "Starte es als normaler Benutzer, ohne sudo." \
  "Eseguilo con il tuo utente normale, senza sudo."; exit 1; fi

if [ "$(uname -s)" = Linux ]; then
  if [ "$(getconf LONG_BIT)" != 64 ]; then
    di "Hace falta un sistema de 64 bits (Raspberry Pi OS 64-bit)." "A 64-bit system is needed (Raspberry Pi OS 64-bit)." \
      "Il faut un système 64 bits (Raspberry Pi OS 64-bit)." "Ein 64-Bit-System ist nötig (Raspberry Pi OS 64-bit)." \
      "Serve un sistema a 64 bit (Raspberry Pi OS 64-bit)."; exit 1; fi
  if command -v apt-get >/dev/null; then
    di "Instalando dependencias del sistema (pedirá tu contraseña)..." "Installing system dependencies (it will ask for your password)..." \
      "Installation des dépendances du système (mot de passe demandé)..." "Systempakete werden installiert (Passwort erforderlich)..." \
      "Installazione delle dipendenze di sistema (chiederà la password)..."
    sudo apt-get update
    sudo apt-get install -y python3-venv libportaudio2
  else
    di "Asegúrate de tener instalados: python3 con venv y PortAudio." "Make sure these are installed: python3 with venv, and PortAudio." \
      "Vérifiez que sont installés : python3 avec venv et PortAudio." "Stelle sicher, dass python3 mit venv und PortAudio installiert sind." \
      "Assicurati di avere installati: python3 con venv e PortAudio."
  fi
fi

python=""
for p in python3.13 python3.12 python3.11 python3; do
  if command -v "$p" >/dev/null && "$p" -c 'import sys; sys.exit(not (3,11) <= sys.version_info[:2])'; then python=$p; break; fi
done
if [ -z "$python" ]; then di "Hace falta Python 3.11 o posterior: https://www.python.org/downloads/" "Python 3.11 or later is needed: https://www.python.org/downloads/" \
  "Il faut Python 3.11 ou ultérieur : https://www.python.org/downloads/" "Python 3.11 oder neuer ist nötig: https://www.python.org/downloads/" \
  "Serve Python 3.11 o successivo: https://www.python.org/downloads/"; exit 1; fi

destino="$HOME/.local/share/ch9-programa"
"$python" -m venv --clear "$destino"
"$destino/bin/python" -m pip install --upgrade pip
"$destino/bin/python" -m pip install .
mkdir -p "$HOME/.local/bin"
ln -sf "$destino/bin/ch9" "$HOME/.local/bin/ch9"
"$destino/bin/ch9" modelo

if [ "$(uname)" = Linux ]; then bash permisos-usb.sh || true; fi     # para el PTT por puerto serie USB

if [ "$servicio" = si ]; then
  command -v systemctl >/dev/null || { di "El arranque automático necesita systemd." "Automatic start needs systemd." \
    "Le démarrage automatique nécessite systemd." "Der automatische Start benötigt systemd." "L'avvio automatico richiede systemd."; exit 1; }
  mkdir -p "$HOME/.config/systemd/user"
  cat > "$HOME/.config/systemd/user/ch9.service" <<EOF
[Unit]
Description=CH9, monitor de emergencias por radio

[Service]
ExecStart=$destino/bin/ch9 --sin-navegador
Restart=on-failure
RestartSec=5

[Install]
WantedBy=default.target
EOF
  systemctl --user daemon-reload
  systemctl --user enable ch9.service
  systemctl --user restart ch9.service
  sudo loginctl enable-linger "$USER"     # para que arranque sin iniciar sesión
  di "CH9 arrancará solo con el equipo. Web: http://localhost:8909/" "CH9 will start with the computer. Web page: http://localhost:8909/" \
    "CH9 démarrera avec l'ordinateur. Page web : http://localhost:8909/" "CH9 startet mit dem Computer. Webseite: http://localhost:8909/" \
    "CH9 partirà insieme al computer. Pagina web: http://localhost:8909/"
else
  di "Listo. Para arrancar: $HOME/.local/bin/ch9" "Done. To start: $HOME/.local/bin/ch9" "Terminé. Pour démarrer : $HOME/.local/bin/ch9" \
    "Fertig. Zum Starten: $HOME/.local/bin/ch9" "Pronto. Per avviare: $HOME/.local/bin/ch9"
fi
if [ "$(uname)" = Linux ]; then bash permisos-usb.sh --sesion || true; fi   # se repite aquí, para que no se pierda entre el texto
