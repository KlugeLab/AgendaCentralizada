"""Coordinación de las distintas entradas de escritura de la agenda."""
from django.db import connection

from .models import Reunion


def bloquear_agenda():
    """Serializa la comprobación de disponibilidad y la escritura en una transacción."""
    if not connection.in_atomic_block:
        raise RuntimeError("El bloqueo de agenda requiere una transacción activa.")
    # SQLite ya reservó la escritura con BEGIN IMMEDIATE. En PostgreSQL hay
    # que cubrir también el caso en que todavía no existe una fila que bloquear.
    if connection.vendor == "postgresql":
        tabla = connection.ops.quote_name(Reunion._meta.db_table)
        with connection.cursor() as cursor:
            cursor.execute(f"LOCK TABLE {tabla} IN SHARE ROW EXCLUSIVE MODE")
