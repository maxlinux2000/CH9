package org.ch9.monitor;

import android.app.Application;
import android.content.SharedPreferences;

/** Los pocos ajustes de la propia app. Los demás son los de CH9 y se cambian en su web. */
public final class CH9 extends Application {
    private static CH9 app;
    static CH9 app() { return app; }

    @Override public void onCreate() { super.onCreate(); app = this; }

    private SharedPreferences p() { return getSharedPreferences("app", MODE_PRIVATE); }
    boolean arranque() { return p().getBoolean("arranque", false); }
    void arranque(boolean si) { p().edit().putBoolean("arranque", si).apply(); }
}
