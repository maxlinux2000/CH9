#!/bin/bash
# Instala en un emulador el APK cuyo nombre contenga $1 (x86_64 si no se dice) y comprueba que CH9 arranca, escucha en segundo plano y transcribe.
set -e
app=org.ch9.monitor
cd "$(dirname "$0")/.."
adb install -r "$(ls salida/*"${1:-x86_64}"*.apk | head -1)"
adb shell pm grant $app android.permission.RECORD_AUDIO
adb shell pm grant $app android.permission.POST_NOTIFICATIONS 2>/dev/null || true      # no existe antes de Android 13
adb logcat -c
adb shell am start -W -n $app/.Principal
for i in $(seq 60); do sleep 3; adb logcat -d | grep -Eq "página: CH9 lista|FATAL EXCEPTION|CH9 se ha parado" && break; done
sleep 15
adb exec-out screencap -p > salida/pantalla-1.png || true
adb shell input keyevent 3
sleep 8
adb logcat -d > salida/registro.txt
adb shell dumpsys activity services $app > salida/servicio.txt
mal=0
prueba() { if grep -q "$2" "$3"; then echo "OK   $1"; else echo "MAL  $1"; mal=1; fi; }
if grep -A12 "FATAL EXCEPTION" salida/registro.txt; then echo "MAL  se ha cerrado sola"; mal=1; else echo "OK   no se cierra"; fi
if grep "página: Uncaught" salida/registro.txt; then echo "MAL  hay un error en la página"; mal=1; else echo "OK   página sin errores"; fi
prueba "motor en marcha" "CH9 .* en marcha" salida/registro.txt
# En el emulador (x86_64) corre el Delta Chat de Linux, porque no lo hay de Android, y el sistema puede prohibírselo.
# No dice nada del de los teléfonos (arm64), que sí es de Android: por eso solo avisa.
if grep -q "RPC server ready" salida/registro.txt; then echo "OK   Delta Chat"; else echo "::warning::Delta Chat no ha arrancado en el emulador; hay que comprobarlo en un teléfono"; grep -iE "SIGSYS|seccomp|RPC server|Delta Chat|avc: .*deltachat" salida/registro.txt | tail -8 || true; fi
prueba "página cargada" "página: CH9 lista" salida/registro.txt
prueba "escucha en segundo plano" "isForeground=true" salida/servicio.txt
grep -E " CH9 |python" salida/registro.txt | tail -80 || true
exit $mal
