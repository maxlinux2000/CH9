#!/usr/bin/env bash
# Arranca CH9, comprueba que la web y Delta Chat responden, y lo apaga.
# Uso: prueba.sh <programa> [argumentos]
set -euo pipefail
export CH9_DATOS="${RUNNER_TEMP:-/tmp}/ch9-prueba"
rm -rf "$CH9_DATOS"
"$@" --sin-navegador & pid=$!
estado=""
for _ in $(seq 60); do
  sleep 2
  estado=$(curl -sf --noproxy localhost http://localhost:8909/api/estado || true)
  case "$estado" in *'"listo": true'*) break;; esac
done
echo "$estado"
cat "$CH9_DATOS/ch9.log" || true
case "$estado" in *'"listo": true'*) ;; *) echo "CH9 no ha arrancado bien"; kill "$pid" || true; exit 1;; esac
curl -sf --noproxy localhost -X POST -H 'X-CH9: 1' -d '{}' http://localhost:8909/api/apagar
wait "$pid"
echo; echo "Arranque y apagado correctos"
