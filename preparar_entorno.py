"""Inicializa el archivo de desarrollo sin exponer los secretos por consola."""
import getpass
import os
import secrets
from pathlib import Path

from dotenv import set_key

root = Path(__file__).resolve().parent


def crear():
    archivo = root / ".env"
    if archivo.exists():
        raise SystemExit("El archivo .env ya existe. No se modificó.")
    clave = getpass.getpass("Contraseña nueva del rol PostgreSQL agenda_app_local: ")
    if not clave or clave != getpass.getpass("Confirma la contraseña de PostgreSQL: "):
        raise SystemExit("Contraseña vacía o diferente. No se creó .env.")
    contenido = (root / ".env.example").read_text(encoding="utf-8")
    with os.fdopen(os.open(archivo, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600),
                   "w", encoding="utf-8") as f:
        f.write(contenido.replace("DEBUG=0", "DEBUG=1"))
    set_key(archivo, "SECRET_KEY", secrets.token_urlsafe(64))
    # python-dotenv permite comillas simples y barras invertidas escapadas.
    set_key(archivo, "DB_PASSWORD", clave)
    print("Archivo .env creado para desarrollo en 127.0.0.1. Revisa los datos de la conexión.")


if __name__ == "__main__":
    crear()
