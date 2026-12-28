"""Textos en cinco idiomas. El español es el original y hace de clave; si falta una
traducción, se ve en español."""
import json
from pathlib import Path

IDIOMAS = {"es": "Español", "en": "English", "fr": "Français", "de": "Deutsch", "it": "Italiano"}
# Lista de alerta inicial de cada idioma.
PALABRAS = {
    "es": ["ayuda", "fuego", "accidente", "emergencia", "simulacro"],
    "en": ["help", "fire", "accident", "emergency", "drill"],
    "fr": ["aide", "secours", "feu", "incendie", "accident", "urgence", "exercice"],
    "de": ["hilfe", "feuer", "unfall", "notfall", "notruf", "übung"],
    "it": ["aiuto", "fuoco", "incendio", "incidente", "emergenza", "esercitazione"],
}
_carpeta, _textos = Path(__file__).parent, {}


def cargar(idioma) -> dict:
    fichero = _carpeta / f"{idioma}.json"
    return json.loads(fichero.read_text(encoding="utf-8")) if idioma in IDIOMAS and fichero.exists() else {}


def usar(idioma):
    global _textos
    _textos = cargar(idioma)


def tr(texto, **datos):
    texto = _textos.get(texto, texto)
    return texto.format(**datos) if datos else texto
