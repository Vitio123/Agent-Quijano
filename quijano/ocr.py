# -*- coding: utf-8 -*-
"""OCR local con RapidOCR. Agrupa texto por lineas y detecta columnas para tablas.
Si el OCR falla o no detecta nada, el servidor manda la imagen a la IA (via CAVEMAN).
"""
from pathlib import Path

_motor = None


def _obtener_motor():
    global _motor
    if _motor is None:
        from rapidocr_onnxruntime import RapidOCR
        _motor = RapidOCR()
    return _motor


def imagen_a_texto(ruta: Path) -> str:
    """Devuelve texto ordenado por lineas. Cadena vacia si no detecta nada.
    Lanza excepcion si el motor falla (el servidor decide el fallback a IA)."""
    motor = _obtener_motor()
    resultado, _ = motor(str(ruta))
    if not resultado:
        return ""
    # resultado: [ [caja, texto, confianza], ... ]  caja = 4 puntos [x,y]
    items = []
    for caja, texto, _conf in resultado:
        ys = [p[1] for p in caja]
        xs = [p[0] for p in caja]
        items.append((sum(ys) / 4, min(xs), texto))
    items.sort(key=lambda t: (t[0], t[1]))

    # Agrupar en lineas por cercania vertical
    lineas = []
    actual = []
    y_prev = None
    for y, x, texto in items:
        if y_prev is not None and abs(y - y_prev) > 14:
            lineas.append(actual)
            actual = []
        actual.append((x, texto))
        y_prev = y
    if actual:
        lineas.append(actual)

    salida = []
    for linea in lineas:
        linea.sort(key=lambda t: t[0])
        # Varias celdas separadas horizontalmente -> unir con tab (tabla)
        sep = "\t" if len(linea) > 2 else " "
        salida.append(sep.join(t[1] for t in linea))
    return "\n".join(salida)
