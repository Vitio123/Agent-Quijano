# -*- coding: utf-8 -*-
"""Conversores locales: la IA nunca ve ni genera archivos binarios.

Entrada (PC -> IA): PDF/Excel/Word/PPT -> texto plano.
Salida (IA -> PC): la IA responde bloques JSON y Python crea el archivo.

Protocolo de salida — la IA emite bloques asi:
```archivo-quijano
{"tipo": "excel", "nombre": "reporte.xlsx", "hojas": {"Hoja1": [["A1","B1"],["A2","B2"]]}}
```
Tipos: excel, word (parrafos), pdf (parrafos), pptx (diapositivas).
"""
import json
import re
from pathlib import Path


# ---------- ENTRADA: archivo -> texto ----------

def pdf_a_texto(ruta: Path) -> str:
    import pdfplumber
    partes = []
    with pdfplumber.open(str(ruta)) as pdf:
        for i, pagina in enumerate(pdf.pages, 1):
            texto = pagina.extract_text() or ""
            partes.append(f"[pagina {i}]\n{texto}")
            for tabla in pagina.extract_tables() or []:
                filas = ["\t".join(str(c or "") for c in fila) for fila in tabla]
                partes.append("[tabla]\n" + "\n".join(filas))
    return "\n\n".join(partes)


def excel_a_texto(ruta: Path) -> str:
    import openpyxl
    wb = openpyxl.load_workbook(str(ruta), data_only=True)
    partes = []
    for hoja in wb.worksheets:
        filas = []
        for fila in hoja.iter_rows(values_only=True):
            if any(c is not None for c in fila):
                filas.append("\t".join("" if c is None else str(c) for c in fila))
        partes.append(f"[hoja: {hoja.title}]\n" + "\n".join(filas))
    return "\n\n".join(partes)


def word_a_texto(ruta: Path) -> str:
    import docx
    doc = docx.Document(str(ruta))
    partes = [p.text for p in doc.paragraphs if p.text.strip()]
    for tabla in doc.tables:
        filas = ["\t".join(celda.text for celda in fila.cells) for fila in tabla.rows]
        partes.append("[tabla]\n" + "\n".join(filas))
    return "\n".join(partes)


def pptx_a_texto(ruta: Path) -> str:
    from pptx import Presentation
    pres = Presentation(str(ruta))
    partes = []
    for i, diapo in enumerate(pres.slides, 1):
        textos = [sh.text for sh in diapo.shapes if sh.has_text_frame and sh.text.strip()]
        partes.append(f"[diapositiva {i}]\n" + "\n".join(textos))
    return "\n\n".join(partes)


EXTENSIONES = {
    ".pdf": pdf_a_texto,
    ".xlsx": excel_a_texto, ".xlsm": excel_a_texto,
    ".docx": word_a_texto,
    ".pptx": pptx_a_texto,
    ".txt": lambda r: r.read_text(encoding="utf-8", errors="replace"),
    ".csv": lambda r: r.read_text(encoding="utf-8", errors="replace"),
    ".md": lambda r: r.read_text(encoding="utf-8", errors="replace"),
}


def archivo_a_texto(ruta: Path) -> str:
    fn = EXTENSIONES.get(ruta.suffix.lower())
    if not fn:
        return f"[archivo no soportado: {ruta.name}]"
    try:
        return f"=== {ruta.name} ===\n{fn(ruta)}"
    except Exception as e:
        return f"[error convirtiendo {ruta.name}: {e}]"


# ---------- SALIDA: bloques de la IA -> archivo ----------

def _crear_excel(spec: dict, destino: Path):
    import openpyxl
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    for nombre, filas in spec.get("hojas", {}).items():
        ws = wb.create_sheet(title=nombre[:31])
        for fila in filas:
            ws.append(fila)
    wb.save(str(destino))


def _crear_word(spec: dict, destino: Path):
    import docx
    doc = docx.Document()
    for p in spec.get("parrafos", []):
        if isinstance(p, dict) and p.get("titulo"):
            doc.add_heading(p["titulo"], level=p.get("nivel", 1))
        else:
            doc.add_paragraph(p if isinstance(p, str) else p.get("texto", ""))
    doc.save(str(destino))


def _crear_pdf(spec: dict, destino: Path):
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
    doc = SimpleDocTemplate(str(destino), pagesize=letter)
    estilos = getSampleStyleSheet()
    flujo = []
    for p in spec.get("parrafos", []):
        texto = p if isinstance(p, str) else p.get("texto", "")
        estilo = "Title" if isinstance(p, dict) and p.get("titulo") else "Normal"
        if estilo == "Title":
            texto = p["titulo"]
        flujo.append(Paragraph(texto, estilos[estilo]))
        flujo.append(Spacer(1, 8))
    doc.build(flujo)


def _crear_pptx(spec: dict, destino: Path):
    from pptx import Presentation
    pres = Presentation()
    layout = pres.slide_layouts[1]
    for d in spec.get("diapositivas", []):
        diapo = pres.slides.add_slide(layout)
        diapo.shapes.title.text = d.get("titulo", "")
        cuerpo = diapo.placeholders[1].text_frame
        for linea in d.get("puntos", []):
            cuerpo.add_paragraph().text = linea
    pres.save(str(destino))


CREADORES = {"excel": _crear_excel, "word": _crear_word, "pdf": _crear_pdf, "pptx": _crear_pptx}


def procesar_respuesta(respuesta: str, carpeta: Path) -> tuple:
    """Extrae bloques archivo-quijano de la respuesta y crea los archivos.
    Devuelve (respuesta_limpia, lista_de_archivos_creados)."""
    creados = []
    def _crear(m):
        try:
            spec = json.loads(m.group(1))
            nombre = spec.get("nombre", "salida.txt")
            destino = carpeta / "archivos" / nombre
            destino.parent.mkdir(parents=True, exist_ok=True)
            fn = CREADORES.get(spec.get("tipo"))
            if fn:
                fn(spec, destino)
                creados.append(str(destino))
                return f"[archivo creado: {destino}]"
            return "[tipo de archivo desconocido]"
        except Exception as e:
            return f"[error creando archivo: {e}]"
    limpia = re.sub(r"```archivo-quijano\s*(.*?)```", _crear, respuesta, flags=re.DOTALL)
    return limpia, creados


PROTOCOLO_SALIDA = (
    "REGLA DE ARCHIVOS: nunca generes archivos binarios ni base64. Si el usuario "
    "necesita PDF/Excel/Word/PowerPoint, responde un bloque:\n"
    "```archivo-quijano\n"
    '{"tipo": "excel|word|pdf|pptx", "nombre": "salida.ext", ...}\n'
    "```\n"
    'excel: {"hojas": {"Hoja1": [[fila1],[fila2]]}} | word/pdf: {"parrafos": ["texto", '
    '{"titulo": "T", "nivel": 1}]} | pptx: {"diapositivas": [{"titulo": "T", "puntos": ["a"]}]}. '
    "Python local crea el archivo."
)
