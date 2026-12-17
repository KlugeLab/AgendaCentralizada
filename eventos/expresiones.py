"""Expresiones SQL usadas también por las migraciones históricas."""
from django.db import models


class FinTurno(models.Func):
    """Suma una hora a la hora de inicio en los dos motores admitidos."""

    arity = 1
    output_field = models.TimeField()

    def as_sqlite(self, compiler, connection, **extra_context):
        return super().as_sql(
            compiler, connection, template="TIME(%(expressions)s, '+1 hour')", **extra_context
        )

    def as_postgresql(self, compiler, connection, **extra_context):
        return super().as_sql(
            compiler, connection, template="(%(expressions)s + INTERVAL '1 hour')", **extra_context
        )
