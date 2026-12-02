@echo off
REM Instala Anthropos en Windows (sin permisos de administrador ni Python previo).
REM Doble clic sobre este archivo.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0instalar_windows.ps1" %*
pause
