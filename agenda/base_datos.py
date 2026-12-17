"""Selecciona una sola conexión, sin abrirla ni cambiar de motor ante errores."""
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured


def configurar_base(base_dir, entorno, *, debug):
    def requerido(clave):
        valor = entorno.get(clave, "")
        if not valor.strip():
            raise ImproperlyConfigured(f"Falta la variable de entorno {clave}.")
        return valor

    def entero(clave, defecto, minimo=0, maximo=None):
        try:
            valor = int(entorno.get(clave, defecto))
        except ValueError as exc:
            raise ImproperlyConfigured(f"{clave} debe ser un entero.") from exc
        if valor < minimo or (maximo is not None and valor > maximo):
            raise ImproperlyConfigured(f"{clave} está fuera del rango permitido.")
        return valor

    # Antes de DB_ENGINE, la v4 incluía las claves DB_* y la v7 local solo
    # configuraba Django. Una configuración incompleta de PostgreSQL debe fallar.
    if "DB_ENGINE" in entorno:
        motor = requerido("DB_ENGINE").strip().lower()
    elif any(clave.startswith("DB_") for clave in entorno):
        motor = "postgresql"
    elif debug or (base_dir / "sqlite.db").is_file():
        motor = "sqlite"
    else:
        raise ImproperlyConfigured("Define DB_ENGINE=sqlite o DB_ENGINE=postgresql.")

    if motor == "sqlite":
        nombre = entorno.get("SQLITE_PATH", "sqlite.db").strip()
        if not nombre or nombre == ":memory:":
            raise ImproperlyConfigured("SQLITE_PATH debe indicar un archivo persistente.")
        ruta = (base_dir / Path(nombre).expanduser()).resolve()
        pruebas = (base_dir / "agenda-pruebas.sqlite3").resolve()
        if ruta == pruebas or (ruta.exists() and pruebas.exists() and ruta.samefile(pruebas)):
            raise ImproperlyConfigured("La base SQLite coincide con la reservada para pruebas.")
        if ruta.is_dir() or not ruta.parent.is_dir():
            raise ImproperlyConfigured("Revisa el archivo y la carpeta de SQLITE_PATH.")
        return {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": ruta,
            # Reservar la escritura antes de consultar la disponibilidad de la cita.
            "OPTIONS": {"transaction_mode": "IMMEDIATE", "timeout": entero("SQLITE_TIMEOUT", 20, 1)},
            # Las pruebas concurrentes requieren un archivo compartido entre hilos.
            "TEST": {"NAME": pruebas},
        }

    if motor != "postgresql":
        raise ImproperlyConfigured("DB_ENGINE debe ser sqlite o postgresql.")
    modo = entorno.get("DB_SSLMODE", "prefer")
    if modo not in {"disable", "allow", "prefer", "require", "verify-ca", "verify-full"}:
        raise ImproperlyConfigured("DB_SSLMODE no es un modo SSL válido de PostgreSQL.")
    opciones = {"sslmode": modo, "connect_timeout": entero("DB_CONNECT_TIMEOUT", 5, 1)}
    if entorno.get("DB_SSLROOTCERT"):
        opciones["sslrootcert"] = entorno["DB_SSLROOTCERT"]

    conexion = {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": requerido("DB_NAME"),
        "USER": requerido("DB_USER"),
        "PASSWORD": requerido("DB_PASSWORD"),
        "HOST": entorno.get("DB_HOST", "127.0.0.1"),
        "PORT": str(entero("DB_PORT", 5432, 1, 65535)),
        "CONN_MAX_AGE": entero("DB_CONN_MAX_AGE", 0 if debug else 60),
        "CONN_HEALTH_CHECKS": True,
        "OPTIONS": opciones,
    }
    if entorno.get("DB_TEST_NAME"):
        if entorno["DB_TEST_NAME"] == conexion["NAME"]:
            raise ImproperlyConfigured("DB_TEST_NAME debe ser distinto de DB_NAME.")
        conexion["TEST"] = {"NAME": entorno["DB_TEST_NAME"]}
    return conexion
