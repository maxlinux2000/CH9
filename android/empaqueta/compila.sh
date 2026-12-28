#!/bin/bash
# Hace el APK en android/salida. Necesita un JDK 17 o posterior, el SDK de Android (ANDROID_HOME) y Python 3.13 (3.11 para armeabi-v7a).
# Se firma con FIRMA (archivo) y FIRMA_CLAVE. Sin ellas crea una firma de pruebas: sirve para instalarlo, pero una
# versión firmada con otra no se instala encima. Para tener la tuya: bash android/empaqueta/crea_firma.sh
# Uso: compila.sh [arm64-v8a | armeabi-v7a | x86_64]
set -e
cd "$(dirname "$0")/.."
abi="${1:-arm64-v8a}"
bash empaqueta/prepara.sh "$abi"
version="$(sed -n 's/^__version__ = "\(.*\)"/\1/p' ../ch9/__init__.py)"
sufijo=""
if [ -z "$FIRMA" ]; then
    export FIRMA="$PWD/construye/pruebas.jks" FIRMA_CLAVE=ch9pruebas
    [ -f "$FIRMA" ] || keytool -genkeypair -keystore "$FIRMA" -storepass "$FIRMA_CLAVE" -keypass "$FIRMA_CLAVE" -alias ch9 \
        -keyalg RSA -keysize 3072 -validity 10000 -dname "CN=CH9 pruebas" 2>/dev/null
    sufijo="-pruebas"
fi
case $abi in arm64-v8a) ;; armeabi-v7a) sufijo="-32bits$sufijo";; *) sufijo="$sufijo-$abi";; esac
sh ./gradlew --no-daemon --console=plain -Pabi="$abi" assembleRelease
mkdir -p salida
cp app/build/outputs/apk/release/app-release.apk "salida/CH9-$version-Android$sufijo.apk"
ls -la salida
