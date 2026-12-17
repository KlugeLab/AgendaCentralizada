"""Copia el programa sin tomar cuentas, configuración, expedientes ni bases de datos."""

import shutil
from pathlib import Path


def crear():
    raiz = Path(__file__).resolve().parent
    destino = raiz.parent / "AgendaCentralizada_Limpia"
    if destino.exists():
        raise SystemExit(
            "Ya existe AgendaCentralizada_Limpia. No se sustituyó ningún archivo."
        )
    destino.mkdir(mode=0o700)
    for carpeta in ["agenda", "eventos", "templates", "frontend", "static", "docs"]:
        shutil.copytree(
            raiz / carpeta,
            destino / carpeta,
            ignore=shutil.ignore_patterns(
                "__pycache__", "node_modules", "*.pyc", "*.sqlite*", "*.db", "*.db-*", ".env", ".env.*", "*.dump"
            ),
        )
    for archivo in (
        "manage.py",
        "preparar_entorno.py",
        ".env.example",
        ".gitignore",
        ".gitattributes",
        "crear_base.sql",
        "crear_limpia.py",
        "requirements.txt",
        "requirements-production.txt",
        "README.md",
        "PERMISOS.md",
        "setup.bat",
        "run.bat",
        "programar_cumpleanos.bat",
        "programar_cumpleanos.ps1",
    ):
        shutil.copy2(raiz / archivo, destino / archivo)
    print(f"Proyecto independiente sin datos de prueba creado en {destino}.")
    print(
        "Abre esa carpeta y ejecuta setup.bat. Te pedirá crear el primer administrador."
    )


if __name__ == "__main__":
    crear()
