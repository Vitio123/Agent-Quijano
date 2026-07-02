# Agente Quijano

Agente local para **ahorrar tokens** con Claude Code. Todo lo pesado se procesa
en tu PC con Python; a la IA solo llega texto comprimido con
[CAVEMAN](https://github.com/JuliusBrussee/caveman).

## Qué hace

- **Interfaz HTML** tipo claude.ai en `http://localhost:5173`, conectada a la
  terminal de Claude Code (`claude -p`).
- **Cada mensaje = una carpeta** en `mensajes/`. Todo el contexto vive en un
  solo `conversacion.txt` con turnos marcados (`<<<USUARIO>>>` / `<<<IA>>>`).
- **Selector de modelo** (sonnet / opus / haiku), **esfuerzo** (THINK / DEEPLY
  THINK / ULTRATHINK) y **nivel CAVEMAN** (lite / full / ultra).
- **Archivos nunca van a la IA**:
  - PDF / Excel / Word / PowerPoint → Python los convierte a texto (entrada).
  - La IA responde bloques `archivo-quijano` (JSON) → Python crea el
    PDF/Excel/Word/PPT real en tu PC (salida). La IA jamás genera binarios.
- **Imágenes**: Ctrl+V pega capturas → se guardan en `screenshot/` → OCR local
  (RapidOCR) extrae el texto ordenado (tablas con tabulaciones). Solo si el OCR
  falla o no detecta nada se avisa para enviar la imagen a la IA (vía CAVEMAN).
- **Audios**: transcripción local con faster-whisper → solo el texto viaja.
- **CAVEMAN local**: el prompt, el historial y el contexto se comprimen antes
  de salir de tu PC.

## Instalación (en C:\)

Requisitos: Windows, Python 3.10+, Claude Code CLI.

```bat
install.bat
```

Instala todo en `C:\Quijano` (código + entorno virtual) y registra el comando
`/quijano` en Claude Code (`%USERPROFILE%\.claude\commands\quijano.md`).

También se recomienda instalar el plugin CAVEMAN en Claude Code:

```
/plugin install caveman (repo: https://github.com/JuliusBrussee/caveman)
```

## Uso

1. Abre Claude Code en cualquier carpeta de trabajo.
2. Escribe `/quijano` → arranca el servidor y abre la interfaz. Si responde
   "ACTIVO", el agente está corriendo.
3. Botón **+ Nuevo mensaje** → eliges/creas la carpeta del mensaje (si la dejas
   vacía, se nombra sola con la primera línea de tu mensaje).
4. Escribe, pega capturas con **Ctrl+V**, adjunta PDF/Excel/Word/PPT/audio con 📎.
5. Enviar → Python optimiza todo en tu PC → Claude responde → la respuesta y
   los archivos generados quedan en la carpeta del mensaje.

## Estructura por mensaje

```
mensajes/<nombre>/
  conversacion.txt   ← todo el contexto (un solo archivo, turnos marcados)
  screenshot/        ← capturas Ctrl+V + su .ocr.txt
  archivos/          ← adjuntos, sus .conv.txt y archivos creados por la IA
```

## Desinstalar

```bat
C:\Quijano\uninstall.bat
```

Borra `C:\Quijano` y el comando `/quijano`. Tus carpetas `mensajes/` no se tocan.

## Pendiente

- Copias de seguridad automáticas a Google Drive.
