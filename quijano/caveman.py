# -*- coding: utf-8 -*-
"""Compresor CAVEMAN local: reduce tokens del mensaje antes de enviarlo a la IA.

Niveles: lite, full, ultra. Compatible con el estilo del plugin
https://github.com/JuliusBrussee/caveman (compresion en el lado del prompt).
"""
import re

# Palabras de relleno en espanol e ingles que se eliminan en full/ultra
FILLER = {
    "es": [
        r"\bb[áa]sicamente\b", r"\brealmente\b", r"\bsimplemente\b", r"\bjustamente\b",
        r"\bpor favor\b", r"\bme gustaría que\b", r"\bquisiera que\b",
        r"\bes decir\b", r"\bo sea\b", r"\ben realidad\b", r"\bde verdad\b",
        r"\bla verdad es que\b", r"\bcomo te decía\b", r"\bbueno,?\s*",
    ],
    "en": [
        r"\bbasically\b", r"\breally\b", r"\bsimply\b", r"\bjust\b",
        r"\bplease\b", r"\bI would like you to\b", r"\bactually\b",
        r"\bof course\b", r"\bcertainly\b",
    ],
}

# Articulos que se eliminan solo en ultra (full los conserva para claridad en espanol)
ARTICLES_ULTRA = [
    r"\bel\b", r"\bla\b", r"\blos\b", r"\blas\b", r"\bun\b", r"\buna\b",
    r"\bunos\b", r"\bunas\b", r"\bthe\b", r"\ba\b", r"\ban\b",
]

CAVEMAN_INSTRUCTION = {
    "lite": (
        "Responde conciso, sin relleno ni cortesias, frases completas. "
        "Manten toda la sustancia tecnica."
    ),
    "full": (
        "Responde estilo caveman: sin articulos innecesarios, fragmentos OK, "
        "sinonimos cortos, cero relleno. Toda la sustancia tecnica se mantiene. "
        "Codigo y terminos tecnicos exactos."
    ),
    "ultra": (
        "Responde estilo caveman ultra: maxima compresion, abreviaturas de prosa "
        "(config, req, fn), flechas para causalidad (X -> Y), una palabra si basta. "
        "Nunca abreviar simbolos de codigo, nombres de API ni errores exactos."
    ),
}


def _strip_patterns(text: str, patterns: list) -> str:
    for p in patterns:
        text = re.sub(p, "", text, flags=re.IGNORECASE)
    return text


def compress(text: str, level: str = "full") -> str:
    """Comprime texto preservando bloques de codigo intactos."""
    if level not in ("lite", "full", "ultra"):
        level = "full"
    # Proteger bloques de codigo
    blocks = []
    def _save(m):
        blocks.append(m.group(0))
        return f"\x00BLOQUE{len(blocks)-1}\x00"
    text = re.sub(r"```.*?```", _save, text, flags=re.DOTALL)
    text = re.sub(r"`[^`\n]+`", _save, text)

    if level in ("full", "ultra"):
        text = _strip_patterns(text, FILLER["es"] + FILLER["en"])
    if level == "ultra":
        text = _strip_patterns(text, ARTICLES_ULTRA)

    # Limpiar espacios sobrantes
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r" +([,.;:])", r"\1", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    # Restaurar codigo
    for i, b in enumerate(blocks):
        text = text.replace(f"\x00BLOQUE{i}\x00", b)
    return text.strip()


def instruction(level: str) -> str:
    return CAVEMAN_INSTRUCTION.get(level, CAVEMAN_INSTRUCTION["full"])
