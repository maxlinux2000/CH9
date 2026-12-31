"""Lo que el navegador haría en silencio y aquí no se vería."""
import re
from pathlib import Path

WEB = Path(__file__).resolve().parent.parent / "ch9/web/index.html"


def test_guardar_no_se_bloquea_en_silencio():
    """Calibrar deja el umbral en -52,3: con la validación del navegador, y el campo plegado, «Guardar» no hacía nada."""
    web = WEB.read_text(encoding="utf-8")
    assert "novalidate" in re.search(r'<form id="vista-panel"[^>]*>', web)[0]
    assert 'step="0.1"' in re.search(r'<input id="umbral_db"[^>]*>', web)[0]
