"""El icono de macOS, con un AppKit de mentira: salir por la web y salir por el menú."""
import queue, sys, threading, types
from types import SimpleNamespace as S
import pytest
from ch9 import cli, mac


@pytest.mark.parametrize("desde_menu", [False, True])
def test_salida_ordenada(monkeypatch, desde_menu):
    cola, fin, hechos = queue.Queue(), threading.Event(), []

    class App:
        def setActivationPolicy_(self, _): pass
        def setDelegate_(self, d): self.d = d
        def terminate_(self, _):
            r = self.d.applicationShouldTerminate_(self); hechos.append(r)
            if r == 1: self.seguir = False
        def replyToApplicationShouldTerminate_(self, si): self.seguir = not si
        def run(self):
            self.seguir = True
            self.d.applicationDidFinishLaunching_(None)
            (lambda: self.terminate_(None))() if desde_menu else fin.set()
            while self.seguir: cola.get(timeout=5)()
    app = App()
    cualquiera = lambda *a: S(button=lambda: S(setTitle_=print), setMenu_=print, init=lambda: S(addItemWithTitle_action_keyEquivalent_=print),
                              statusItemWithLength_=cualquiera)
    NSObject = type("NSObject", (), {"alloc": classmethod(lambda c: c()), "init": lambda s: s})
    monkeypatch.setitem(sys.modules, "AppKit", S(NSApplication=S(sharedApplication=lambda: app), NSObject=NSObject,
                        NSMenu=S(alloc=cualquiera), NSStatusBar=S(systemStatusBar=cualquiera)))
    m = types.ModuleType("PyObjCTools"); m.AppHelper = S(callAfter=cola.put)
    monkeypatch.setitem(sys.modules, "PyObjCTools", m)
    monkeypatch.setattr(cli, "en_marcha", S(fin=fin))
    assert mac.ejecutar(lambda: fin.wait(5) and 0, {"puerto": 1}) == 0
    assert hechos == ([2] if desde_menu else [1])
