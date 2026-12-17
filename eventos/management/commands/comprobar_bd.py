"""Muestra el destino efectivo sin revelar la contraseña ni modificar registros."""
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, connection


class Command(BaseCommand):
    help = "Confirma el motor y la conexión a la base elegida en el entorno."

    def handle(self, *args, **options):
        config = connection.settings_dict
        if connection.vendor == "sqlite":
            ruta = Path(config["NAME"])
            self.stdout.write(f"SQLite · {ruta}")
            if not ruta.is_file():
                raise CommandError("El archivo no existe. Revisa SQLITE_PATH antes de ejecutar migrate.")
        else:
            self.stdout.write(f"PostgreSQL · {config['HOST']}:{config['PORT']} / {config['NAME']}")
        try:
            with connection.cursor() as cursor:
                # Obliga a leer el esquema en SQLite y a autenticar la sesión en PostgreSQL.
                cursor.execute("SELECT count(*) FROM sqlite_master" if connection.vendor == "sqlite"
                               else "SELECT 1")
                cursor.fetchone()
        except DatabaseError as exc:
            ayuda = ("Revisa SQLITE_PATH y los permisos del archivo." if connection.vendor == "sqlite"
                     else "Revisa el servicio, DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD y SSL.")
            raise CommandError(f"No se pudo abrir la base. {ayuda}") from exc
        self.stdout.write(self.style.SUCCESS("Conexión verificada."))
