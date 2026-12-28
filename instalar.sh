#!/usr/bin/env bash
# Instala CH9 en Linux, macOS y Raspberry Pi (64 bits). No toca la red, el DNS ni GRUB.
# Uso: ./instalar.sh [--servicio]     --servicio: arranque automático (Linux con systemd)
set -euo pipefail
cd "$(dirname "$0")"
servicio=no; [ "${1:-}" = "--servicio" ] && servicio=si
if [ "$(id -u)" = 0 ]; then echo "Ejecútalo con tu usuario normal, sin sudo."; exit 1; fi

if [ "$(uname -s)" = Linux ]; then
  if [ "$(getconf LONG_BIT)" != 64 ]; then
    echo "Hace falta un sistema de 64 bits (Raspberry Pi OS 64-bit)."; exit 1; fi
  if command -v apt-get >/dev/null; then
    echo "Instalando dependencias del sistema (pedirá tu contraseña)..."
    sudo apt-get update
    sudo apt-get install -y python3-venv libportaudio2
  else
    echo "Asegúrate de tener instalados: python3 con venv y PortAudio."
  fi
fi

python=""
for p in python3.13 python3.12 python3.11 python3; do
  if command -v "$p" >/dev/null && "$p" -c 'import sys; sys.exit(not (3,11) <= sys.version_info[:2])'; then python=$p; break; fi
done
if [ -z "$python" ]; then echo "Hace falta Python 3.11 o posterior: https://www.python.org/downloads/"; exit 1; fi

destino="$HOME/.local/share/ch9-programa"
"$python" -m venv --clear "$destino"
"$destino/bin/python" -m pip install --upgrade pip
"$destino/bin/python" -m pip install .
mkdir -p "$HOME/.local/bin"
ln -sf "$destino/bin/ch9" "$HOME/.local/bin/ch9"
"$destino/bin/ch9" modelo

if [ "$servicio" = si ]; then
  command -v systemctl >/dev/null || { echo "El arranque automático necesita systemd."; exit 1; }
  mkdir -p "$HOME/.config/systemd/user"
  cat > "$HOME/.config/systemd/user/ch9.service" <<EOF
[Unit]
Description=CH9, monitor del canal 9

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
  echo "CH9 arrancará solo con el equipo. Web: http://localhost:8909/"
else
  echo "Listo. Para arrancar: $HOME/.local/bin/ch9"
fi
