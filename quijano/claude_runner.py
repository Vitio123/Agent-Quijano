# -*- coding: utf-8 -*-
"""Ejecuta Claude Code CLI en modo no interactivo (claude -p)."""
import subprocess

ESFUERZOS = {
    "THINK": "think",
    "DEEPLY THINK": "think hard",
    "ULTRATHINK": "ultrathink",
}

MODELOS = ["sonnet", "opus", "haiku"]


def ejecutar(prompt: str, modelo: str = "sonnet", esfuerzo: str = "THINK",
             cwd: str = None, timeout: int = 600) -> str:
    palabra = ESFUERZOS.get(esfuerzo, "think")
    prompt_final = f"{palabra}. {prompt}"
    cmd = ["claude", "-p", prompt_final, "--model", modelo, "--output-format", "text"]
    try:
        res = subprocess.run(
            cmd, capture_output=True, text=True, encoding="utf-8",
            errors="replace", cwd=cwd, timeout=timeout, shell=True,
        )
        if res.returncode != 0:
            return f"[error de claude CLI]\n{res.stderr.strip()}"
        return res.stdout.strip()
    except FileNotFoundError:
        return "[error: comando 'claude' no encontrado. Instala Claude Code CLI.]"
    except subprocess.TimeoutExpired:
        return "[error: claude tardo demasiado (timeout)]"
