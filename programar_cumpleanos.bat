@echo off
setlocal
cd /d "%~dp0"
powershell.exe -NoProfile -File "%~dp0programar_cumpleanos.ps1"
if errorlevel 1 (
 echo No se registro la tarea. Consulta la alternativa del Programador de tareas en README.md.
 exit /b 1
)
