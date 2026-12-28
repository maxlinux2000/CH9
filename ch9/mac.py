"""CH9.app en macOS: icono en la barra de menús. Sin él no habría forma visible de saber
que está en marcha, ni de volver a abrir la web haciendo doble clic en la aplicación."""
import logging
import threading

from . import cli
from .textos import tr

log = logging.getLogger("ch9.mac")


def ejecutar(monitor, config):
    """'monitor' trabaja en otro hilo: macOS reserva el principal para la aplicación."""
    try:
        from AppKit import NSApplication, NSMenu, NSObject, NSStatusBar
        from PyObjCTools import AppHelper
    except ImportError as e:
        log.warning("Sin icono en la barra de menús: %s", e)
        return monitor()

    class CH9Delegado(NSObject):
        def applicationDidFinishLaunching_(self, _aviso):
            self.saliendo, self.codigo = False, 0
            self.barra = NSStatusBar.systemStatusBar().statusItemWithLength_(-1.0)     # ancho variable
            self.barra.button().setTitle_("CH9")
            menu = NSMenu.alloc().init()
            for texto, accion in ((tr("Abrir CH9"), "abrir:"), (tr("Apagar CH9"), "terminate:")):
                menu.addItemWithTitle_action_keyEquivalent_(texto, accion, "")
            self.barra.setMenu_(menu)
            self.hilo = threading.Thread(target=self.trabajar, name="ch9")
            self.hilo.start()

        def trabajar(self):
            try:
                self.codigo = monitor()
            except Exception:
                log.exception("CH9 se ha parado")
                self.codigo = 1
            AppHelper.callAfter(self.acabado)

        def acabado(self):
            self.hilo.join()
            app = NSApplication.sharedApplication()
            if self.saliendo:
                app.replyToApplicationShouldTerminate_(True)
            else:
                app.terminate_(None)

        def abrir_(self, _quien):
            cli.abrir_web(f"http://localhost:{config['puerto']}/")

        def applicationShouldHandleReopen_hasVisibleWindows_(self, _app, _hay):
            self.abrir_(None)
            return False

        def applicationShouldTerminate_(self, _app):
            if not self.hilo.is_alive() or not cli.en_marcha:
                return 1                    # NSTerminateNow
            self.saliendo = True            # primero se guarda lo que se esté grabando
            cli.en_marcha.fin.set()
            return 2                        # NSTerminateLater

    app = NSApplication.sharedApplication()
    app.setActivationPolicy_(1)             # accesorio: sin icono en el Dock
    delegado = CH9Delegado.alloc().init()
    app.setDelegate_(delegado)
    app.run()
    return delegado.codigo
