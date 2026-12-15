@echo off
cd /d "%~dp0"
if not exist "..\venv\Scripts\activate.bat" (
    echo Ejecuta setup.bat primero.
    exit /b 1
)
call "..\venv\Scripts\activate.bat" || exit /b 1
python manage.py check || exit /b 1
python manage.py runserver 127.0.0.1:8000