"""Búsqueda de palabras de alerta en una transcripción."""
import re
import unicodedata


def normalizar(texto: str) -> str:
    """Minúsculas, sin tildes ni signos: '¡Auxílio!' -> 'auxilio'."""
    plano = unicodedata.normalize("NFD", texto.lower())
    plano = "".join(c for c in plano if not unicodedata.combining(c))
    return " ".join(re.findall(r"\w+", plano))


def buscar(texto: str, lista) -> list[str]:
    """Devuelve las entradas de la lista que aparecen como palabra completa.

    'accident*' vale para accidente, accidentes, accidentado...
    También se admiten frases: 'corte de luz'.
    """
    frase = normalizar(texto)
    halladas = []
    for entrada in lista:
        clave = normalizar(entrada)
        if not clave:
            continue
        fin = r"\w*" if entrada.strip().endswith("*") else ""
        if re.search(rf"\b{re.escape(clave)}{fin}\b", frase):
            halladas.append(entrada)
    return halladas
