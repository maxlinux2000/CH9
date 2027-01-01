#!/bin/bash
# Reúne en android/construye lo que no está en el repositorio: el motor de CH9, sherpa-onnx y el núcleo de Delta Chat.
# Uso: prepara.sh [arquitecturas separadas por comas; si no se dice, arm64-v8a,armeabi-v7a]
set -e
cd "$(dirname "$0")/.."
abis="${1:-arm64-v8a,armeabi-v7a}"; d=construye
baja() {   # dirección, huella, destino
    [ -f "$3" ] && echo "$2  $3" | sha256sum -c --status && return
    curl -fL --retry 3 -o "$3" "$1"; echo "$2  $3" | sha256sum -c
}
mkdir -p $d; rm -rf $d/python $d/jni; mkdir -p $d/python
cp -r ../ch9 $d/python/; cp ../LICENSE $d/python/ch9/; rm -f $d/python/ch9/mac.py; find $d/python -name __pycache__ -prune -exec rm -rf {} +
baja https://github.com/k2-fsa/sherpa-onnx/releases/download/v2.0.4/sherpa-onnx-2.0.4.aar \
     1a0408dd0b315e20c2f7a340476c56e5581e923f44e0dc38e9f7750640905efc $d/sherpa-onnx.aar
# Para x86_64 (solo el emulador) no hay versión de Android: vale la de Linux, que no depende de ninguna biblioteca.
for abi in ${abis//,/ }; do
mkdir -p "$d/jni/$abi"
case $abi in arm64-v8a) p=android_21_arm64_v8a;; armeabi-v7a) p=android_21_armeabi_v7a;; x86_64) p=musllinux_1_1_x86_64;; *) echo "abi desconocida: $abi"; exit 1;; esac
rm -rf $d/dc; python3 -m pip download -q --no-deps --only-binary=:all: --platform $p --python-version 3.13 -d $d/dc deltachat-rpc-server==2.73.0
python3 - "$d" "$abi" <<'P'
import glob, sys, zipfile
d, abi = sys.argv[1:]
with zipfile.ZipFile(glob.glob(f"{d}/dc/*.whl")[0]) as z, open(f"{d}/jni/{abi}/libdeltachat-rpc-server.so", "wb") as f:
    f.write(z.read("deltachat_rpc_server/deltachat-rpc-server"))
P
done
ls -la $d $d/jni/*
