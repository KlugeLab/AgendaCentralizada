"""Genera un .env de desarrollo y deja intacta la configuración ya existente."""
import argparse
import getpass
import os
import secrets
from pathlib import Path

root = Path(__file__).resolve().parent


def crear(motor="sqlite"):
    archivo = root / ".env"
    if archivo.exists():
        raise SystemExit("El archivo .env ya existe. No se modificó.")
    if motor not in {"sqlite", "postgresql"}:
        raise SystemExit("El motor debe ser sqlite o postgresql.")
    valores = {"DEBUG": "1", "SECRET_KEY": secrets.token_urlsafe(64), "DB_ENGINE": motor}
    if motor == "postgresql":
        clave = getpass.getpass("Contraseña del rol PostgreSQL agenda_app_local: ")
        if not clave.strip() or clave != getpass.getpass("Confirma la contraseña: "):
            raise SystemExit("Contraseña vacía o diferente. No se creó .env.")
        # python-dotenv interpreta \\ y \' dentro de comillas simples.
        valores["DB_PASSWORD"] = "'" + clave.replace("\\", "\\\\").replace("'", "\\'") + "'"

    lineas = (root / ".env.example").read_text(encoding="utf-8").splitlines()
    for i, linea in enumerate(lineas):
        nombre, separador, _ = linea.partition("=")
        if separador and nombre in valores:
            lineas[i] = nombre + "=" + valores[nombre]
    with os.fdopen(os.open(archivo, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600),
                   "w", encoding="utf-8") as f:
        f.write("\n".join(lineas) + "\n")
    print(f".env creado para desarrollo con {motor}. Revisa la conexión en 127.0.0.1.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--motor", choices=("sqlite", "postgresql"), default="sqlite")
    crear(parser.parse_args().motor)
