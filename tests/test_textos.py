"""Ningún texto puede quedarse sin traducir, ni perder un dato por el camino."""
import ast, html.parser, re
from pathlib import Path
import pytest
from ch9.modelos import RECONOCEDORES
from ch9.textos import IDIOMAS, PALABRAS, cargar

CH9 = Path(__file__).parent.parent / "ch9"
IGUALES = {"CH9", "OK", "CH9 · Canal 9", "0/1000"}


def del_codigo():
    textos = {m["titulo"] for m in RECONOCEDORES.values()}
    for f in CH9.glob("*.py"):
        for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "tr":
                a = n.args[0]
                for c in ([a] if isinstance(a, ast.Constant) else [a.body, a.orelse] if isinstance(a, ast.IfExp) else []):
                    textos.add(c.value)
            if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "AYUDA":
                textos.add(n.value.value)
    return textos


def de_la_web():
    js = (CH9 / "web/app.js").read_text(encoding="utf-8")
    textos = {x for m in re.finditer(r"\bL\((?:[^'()]*\?)?'((?:[^'\\]|\\.)*)'(?::'((?:[^'\\]|\\.)*)')?", js) for x in m.groups() if x}

    class Html(html.parser.HTMLParser):
        def handle_starttag(self, _, atributos):
            textos.update(v for k, v in atributos if k in ("aria-label", "title", "placeholder", "alt") and v)
        def handle_data(self, d):
            if re.search(r"\w", d): textos.add(d.strip())
    Html().feed((CH9 / "web/index.html").read_text(encoding="utf-8"))
    return textos


@pytest.mark.parametrize("idioma", [i for i in IDIOMAS if i != "es"])
def test_traduccion_completa(idioma):
    originales, t = (del_codigo() | de_la_web()) - IGUALES, cargar(idioma)
    assert originales - set(t) == set()
    assert set(t) - originales == set()
    for es, otro in t.items():
        assert sorted(re.findall(r"\{\w+\}", es)) == sorted(re.findall(r"\{\w+\}", otro)), es
    assert (CH9 / "web/banderas" / f"{idioma}.svg").exists() and PALABRAS[idioma]


def test_idioma_respeta_lo_elegido(tmp_path):
    from ch9.config import Config
    from ch9.modelos import Modelos
    from ch9.servidor import _config
    from ch9.textos import tr
    app = type("App", (), {})()
    app.config, app.modelos = Config(tmp_path), Modelos(tmp_path)
    _config(app, {"lengua": "de"})
    assert tr("Guardar") == "Speichern" and app.config["idioma"] == "de" and app.config["palabras"] == PALABRAS["de"]
    _config(app, {"palabras": "seenot", "idioma": "fr"}); _config(app, {"lengua": "en"})
    assert app.config["palabras"] == ["seenot"] and app.config["idioma"] == "fr"
    _config(app, {"lengua": "es"})
    assert tr("Guardar") == "Guardar"
    (tmp_path / "ajustes.json").write_text('{"estacion": "X"}')     # de la 0.3: seguía en español
    assert Config(tmp_path)["lengua"] == "es"
