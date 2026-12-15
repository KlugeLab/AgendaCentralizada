@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" py -3 -m venv .venv
if errorlevel 1 exit /b 1
set "PY=.venv\Scripts\python.exe"
"%PY%" -m pip install -r requirements.txt || exit /b 1
if not exist ".env" "%PY%" preparar_entorno.py
if errorlevel 1 exit /b 1
"%PY%" manage.py check || exit /b 1
"%PY%" manage.py migrate || exit /b 1
"%PY%" manage.py collectstatic --noinput || exit /b 1
echo Para la primera cuenta ejecuta .venv\Scripts\python.exe manage.py createsuperuser
