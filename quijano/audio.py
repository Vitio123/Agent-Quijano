# -*- coding: utf-8 -*-
"""Transcripcion local de audio con faster-whisper. El audio nunca va a la IA:
solo el texto transcrito (que luego pasa por CAVEMAN)."""
from pathlib import Path

_modelo = None


def _obtener_modelo():
    global _modelo
    if _modelo is None:
        from faster_whisper import WhisperModel
        # "small" balancea velocidad/precision en CPU; cambiar a "medium" si hace falta
        _modelo = WhisperModel("small", device="cpu", compute_type="int8")
    return _modelo


def audio_a_texto(ruta: Path) -> str:
    modelo = _obtener_modelo()
    segmentos, info = modelo.transcribe(str(ruta), language=None, vad_filter=True)
    texto = " ".join(s.text.strip() for s in segmentos)
    return f"[audio {ruta.name}, idioma {info.language}]\n{texto}"
