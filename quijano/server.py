# -*- coding: utf-8 -*-
"""Agente Quijano — servidor local que conecta la interfaz HTML con Claude Code.

Flujo por mensaje:
1. Usuario elige/crea carpeta del mensaje y escribe texto (Ctrl+V pega capturas).
2. Python convierte adjuntos (PDF/Excel/Word/PPT -> texto), OCR a capturas,
   Whisper a audios. Nada binario llega a la IA.
3. Texto pasa por CAVEMAN (compresion local) y se lanza `claude -p`.
4. Respuesta se guarda en conversacion.txt (un solo archivo, turnos marcados)
   y los bloques archivo-quijano se convierten en archivos reales con Python.
"""
import base64
import datetime
import json
import re
import sys
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory

sys.path.insert(0, str(Path(__file__).parent))
import caveman
import claude_runner
import converters

RAIZ = Path.cwd()  # carpeta donde se inicio /quijano
DIR_MENSAJES = RAIZ / "mensajes"
app = Flask(__name__, static_folder=str(Path(__file__).parent / "static"))


def _carpeta(nombre: str) -> Path:
    p = (DIR_MENSAJES / nombre).resolve()
    if DIR_MENSAJES.resolve() not in p.parents and p != DIR_MENSAJES.resolve():
        raise ValueError("carpeta fuera de mensajes/")
    return p


def _ahora() -> str:
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M")


def _agregar_turno(carpeta: Path, rol: str, texto: str):
    conv = carpeta / "conversacion.txt"
    with open(conv, "a", encoding="utf-8") as f:
        f.write(f"\n<<<{rol} {_ahora()}>>>\n{texto}\n")


def _leer_conversacion(carpeta: Path) -> list:
    conv = carpeta / "conversacion.txt"
    if not conv.exists():
        return []
    crudo = conv.read_text(encoding="utf-8")
    turnos = []
    for m in re.finditer(r"<<<(USUARIO|IA) ([^>]*)>>>\n(.*?)(?=\n<<<|\Z)", crudo, re.DOTALL):
        turnos.append({"rol": m.group(1), "fecha": m.group(2), "texto": m.group(3).strip()})
    return turnos


@app.get("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.get("/api/estado")
def estado():
    return jsonify({"activo": True, "raiz": str(RAIZ)})


@app.get("/api/carpetas")
def carpetas():
    DIR_MENSAJES.mkdir(exist_ok=True)
    lista = sorted(
        [d.name for d in DIR_MENSAJES.iterdir() if d.is_dir()],
        key=lambda n: (DIR_MENSAJES / n).stat().st_mtime, reverse=True,
    )
    return jsonify(lista)


@app.post("/api/carpetas")
def crear_carpeta():
    nombre = re.sub(r"[^\w\- ]", "", request.json.get("nombre", "")).strip() or f"mensaje-{_ahora().replace(':', '')}"
    c = _carpeta(nombre)
    c.mkdir(parents=True, exist_ok=True)
    (c / "screenshot").mkdir(exist_ok=True)
    (c / "archivos").mkdir(exist_ok=True)
    return jsonify({"carpeta": nombre})


@app.get("/api/conversacion")
def conversacion():
    return jsonify(_leer_conversacion(_carpeta(request.args["carpeta"])))


@app.post("/api/screenshot")
def screenshot():
    d = request.json
    c = _carpeta(d["carpeta"]) / "screenshot"
    c.mkdir(parents=True, exist_ok=True)
    nombre = f"captura-{datetime.datetime.now().strftime('%Y%m%d-%H%M%S')}.png"
    (c / nombre).write_bytes(base64.b64decode(d["imagen"].split(",")[-1]))
    return jsonify({"archivo": nombre})


@app.post("/api/adjunto")
def adjunto():
    f = request.files["archivo"]
    c = _carpeta(request.form["carpeta"]) / "archivos"
    c.mkdir(parents=True, exist_ok=True)
    destino = c / f.filename
    f.save(str(destino))
    return jsonify({"archivo": f.filename})


@app.post("/api/mensaje")
def mensaje():
    d = request.json
    carpeta = _carpeta(d["carpeta"])
    texto = d.get("texto", "")
    modelo = d.get("modelo", "sonnet")
    esfuerzo = d.get("esfuerzo", "THINK")
    nivel = d.get("caveman", "full")

    contexto_extra = []

    # 1) OCR a capturas nuevas (sin .txt hermano)
    dir_ss = carpeta / "screenshot"
    if dir_ss.exists():
        for img in dir_ss.glob("*.png"):
            marca = img.with_suffix(".ocr.txt")
            if marca.exists():
                continue
            try:
                import ocr
                t = ocr.imagen_a_texto(img)
            except Exception as e:
                t = ""
                contexto_extra.append(f"[OCR fallo en {img.name}: {e} — revisar imagen manualmente]")
            if t:
                marca.write_text(t, encoding="utf-8")
                contexto_extra.append(f"[captura {img.name} via OCR]\n{t}")
            else:
                marca.write_text("", encoding="utf-8")
                contexto_extra.append(f"[captura {img.name}: OCR sin texto; imagen en {img}]")

    # 2) Convertir adjuntos nuevos (documentos y audio)
    dir_arch = carpeta / "archivos"
    if dir_arch.exists():
        for arch in dir_arch.iterdir():
            if arch.suffix.lower() in (".txt",) and arch.name.endswith(".conv.txt"):
                continue
            marca = arch.with_name(arch.name + ".conv.txt")
            if marca.exists() or not arch.is_file():
                continue
            if arch.suffix.lower() in (".mp3", ".wav", ".m4a", ".ogg", ".webm"):
                try:
                    import audio
                    t = audio.audio_a_texto(arch)
                except Exception as e:
                    t = f"[error transcribiendo {arch.name}: {e}]"
            elif arch.suffix.lower() in converters.EXTENSIONES:
                t = converters.archivo_a_texto(arch)
            else:
                continue
            marca.write_text(t, encoding="utf-8")
            contexto_extra.append(t)

    # 3) Guardar turno del usuario (original, sin comprimir, para el historial)
    _agregar_turno(carpeta, "USUARIO", texto)

    # 4) Armar prompt: historial + contexto convertido + mensaje, todo por CAVEMAN
    historial = _leer_conversacion(carpeta)[:-1]
    partes = []
    if historial:
        h = "\n".join(f"{t['rol']}: {t['texto']}" for t in historial[-20:])
        partes.append(f"HISTORIAL:\n{caveman.compress(h, 'ultra')}")
    if contexto_extra:
        partes.append("CONTEXTO DE ARCHIVOS:\n" + caveman.compress("\n\n".join(contexto_extra), nivel))
    partes.append(f"INSTRUCCION DE ESTILO: {caveman.instruction(nivel)}")
    partes.append(converters.PROTOCOLO_SALIDA)
    partes.append("MENSAJE:\n" + caveman.compress(texto, nivel))
    prompt = "\n\n".join(partes)

    # 5) Ejecutar Claude Code
    respuesta = claude_runner.ejecutar(prompt, modelo=modelo, esfuerzo=esfuerzo, cwd=str(RAIZ))

    # 6) Crear archivos que la IA pidio via bloques archivo-quijano
    respuesta_limpia, creados = converters.procesar_respuesta(respuesta, carpeta)

    _agregar_turno(carpeta, "IA", respuesta_limpia)

    # 7) Si la carpeta tiene nombre generico, pedir nombre corto a la IA seria otro
    #    viaje: se deriva localmente de la primera linea del mensaje.
    nuevo_nombre = None
    if d.get("carpeta", "").startswith("mensaje-"):
        base = re.sub(r"[^\w\- ]", "", texto.strip().split("\n")[0])[:40].strip()
        if base:
            destino = _carpeta(base)
            if not destino.exists():
                carpeta.rename(destino)
                nuevo_nombre = base

    return jsonify({
        "respuesta": respuesta_limpia,
        "archivos_creados": creados,
        "carpeta": nuevo_nombre or d["carpeta"],
    })


if __name__ == "__main__":
    DIR_MENSAJES.mkdir(exist_ok=True)
    print(f"Agente Quijano activo — carpeta: {RAIZ}")
    print("Abrir http://localhost:5173")
    app.run(host="127.0.0.1", port=5173, debug=False)
