@echo off
REM Desinstalador Agente Quijano
echo === Desinstalando Agente Quijano ===
del /Q "%USERPROFILE%\.claude\commands\quijano.md" 2>nul
cd /d C:\
rmdir /S /Q "C:\Quijano"
echo Listo. Agente Quijano eliminado (las carpetas mensajes/ de tus proyectos NO se tocan).
pause
