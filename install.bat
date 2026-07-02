@echo off
REM Instalador Agente Quijano -> C:\Quijano
setlocal
echo === Instalando Agente Quijano en C:\Quijano ===

xcopy /E /I /Y "%~dp0quijano" "C:\Quijano\quijano" >nul
copy /Y "%~dp0requirements.txt" "C:\Quijano\" >nul
copy /Y "%~dp0uninstall.bat" "C:\Quijano\" >nul

echo Creando entorno virtual Python...
python -m venv "C:\Quijano\venv"
if errorlevel 1 ( echo ERROR: Python no encontrado. Instala Python 3.10+ y reintenta. & exit /b 1 )

echo Instalando dependencias (puede tardar varios minutos)...
"C:\Quijano\venv\Scripts\pip" install -q -r "C:\Quijano\requirements.txt"

echo Instalando comando /quijano en Claude Code...
if not exist "%USERPROFILE%\.claude\commands" mkdir "%USERPROFILE%\.claude\commands"
copy /Y "%~dp0comandos\quijano.md" "%USERPROFILE%\.claude\commands\quijano.md" >nul

echo.
echo === Listo ===
echo Uso: abre Claude Code en cualquier carpeta y escribe /quijano
echo El servidor arranca en http://localhost:5173
echo Desinstalar: ejecutar C:\Quijano\uninstall.bat
endlocal
