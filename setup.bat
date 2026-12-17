@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    where py >nul 2>&1
    if errorlevel 1 (
        python -m venv .venv
    ) else (
        py -3 -m venv .venv
    )
)
if not exist ".venv\Scripts\python.exe" exit /b 1
set "PY=.venv\Scripts\python.exe"
"%PY%" -m pip install -r requirements.txt || exit /b 1
if not exist ".env" (
    if "%~1"=="" (
        "%PY%" preparar_entorno.py || exit /b 1
    ) else (
        "%PY%" preparar_entorno.py --motor "%~1" || exit /b 1
    )
) else (
    echo Se conserva el archivo .env existente. El motor se elige en .env.
)
"%PY%" manage.py check || exit /b 1
"%PY%" manage.py migrate --noinput || exit /b 1
"%PY%" manage.py comprobar_bd || exit /b 1
"%PY%" manage.py collectstatic --noinput || exit /b 1
"%PY%" manage.py shell -c "from django.contrib.auth.models import User; import sys; sys.exit(0 if User.objects.filter(is_active=True,is_superuser=True).exists() else 1)" || "%PY%" manage.py createsuperuser || exit /b 1
echo Agenda lista. Ejecuta run.bat.
