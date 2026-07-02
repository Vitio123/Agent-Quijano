---
description: Activa el Agente Quijano (servidor local + interfaz HTML) en la carpeta actual
allowed-tools: Bash(*), PowerShell(*)
---

Activa el Agente Quijano en la carpeta actual:

1. Ejecuta en segundo plano: `C:\Quijano\venv\Scripts\python.exe C:\Quijano\quijano\server.py` con el directorio de trabajo actual (la carpeta donde se abrió Claude Code).
2. Abre el navegador en http://localhost:5173 (comando `start http://localhost:5173`).
3. Confirma al usuario: "Agente Quijano ACTIVO en <carpeta>". Si el puerto 5173 ya está en uso, informa que ya estaba activo.
