package org.ch9.monitor;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.os.Build;
import android.provider.Settings;
import android.util.Log;

/**
 * El móvil acaba de encenderse. Android no deja usar el micrófono a lo que arranca solo, pero sí abrir la pantalla a quien tiene
 * el permiso «Mostrar sobre otras apps»; con la pantalla a la vista, CH9 empieza a escuchar como siempre. Igual que RadioChat.
 */
public final class Arranque extends BroadcastReceiver {
    @Override
    public void onReceive(Context c, Intent i) {
        if (!Intent.ACTION_BOOT_COMPLETED.equals(i.getAction()) || !CH9.app().arranque()) return;
        Log.i(Puente.LOG, "el móvil se ha encendido");
        Servicio.toca(c);                           // por si no se abre: algunas marcas lo impiden. Se quita al empezar a escuchar
        if (Build.VERSION.SDK_INT < 29 || Settings.canDrawOverlays(c)) c.startActivity(new Intent(c, Principal.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
    }
}
