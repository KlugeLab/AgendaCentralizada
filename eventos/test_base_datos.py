"""Pruebas del selector de motor, de las restricciones y del diagnóstico."""
from datetime import time
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from django.core.exceptions import ImproperlyConfigured
from django.core.management import call_command
from django.db import IntegrityError, connection, transaction
from django.test import SimpleTestCase, TestCase

from agenda.base_datos import configurar_base
from .models import Horario


class ConfiguracionTests(SimpleTestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.raiz = Path(tmp.name)
        self.pg = {"DB_NAME": "agenda", "DB_USER": "app", "DB_PASSWORD": "valor de prueba"}

    def configurar(self, entorno, debug=True):
        return configurar_base(self.raiz, entorno, debug=debug)

    def test_sqlite_omite_todas_las_opciones_de_postgresql(self):
        base = self.configurar({"DB_ENGINE": " SQLite ", "DB_PORT": "x", "DB_SSLMODE": "x",
                                "SQLITE_TIMEOUT": "7", "DB_TEST_NAME": "ignorar"})
        self.assertEqual(base["ENGINE"], "django.db.backends.sqlite3")
        self.assertEqual(base["NAME"], self.raiz / "sqlite.db")
        self.assertEqual(base["OPTIONS"], {"timeout": 7, "transaction_mode": "IMMEDIATE"})
        self.assertNotEqual(base["NAME"], base["TEST"]["NAME"])
        self.assertNotIn("PASSWORD", base)

    def test_rutas_absolutas_y_relativas_al_proyecto(self):
        (self.raiz / "datos").mkdir()
        destino = self.raiz / "datos" / "ejemplo.db"
        for ruta in ("datos/ejemplo.db", str(destino)):
            with self.subTest(ruta=ruta):
                base = self.configurar({"DB_ENGINE": "sqlite", "SQLITE_PATH": ruta})
                self.assertEqual(base["NAME"], destino)

    def test_postgresql_omite_sqlite_y_conserva_las_opciones(self):
        base = self.configurar(self.pg | {
            "DB_ENGINE": "postgresql", "SQLITE_TIMEOUT": "x", "DB_PORT": "5433",
            "DB_TEST_NAME": "qa", "DB_SSLMODE": "verify-full", "DB_SSLROOTCERT": "raiz.pem",
        }, debug=False)
        self.assertEqual(base["ENGINE"], "django.db.backends.postgresql")
        self.assertEqual(base["PORT"], "5433")
        self.assertEqual(base["OPTIONS"]["sslmode"], "verify-full")
        self.assertEqual(base["OPTIONS"]["sslrootcert"], "raiz.pem")
        self.assertEqual(base["TEST"]["NAME"], "qa")
        self.assertNotIn("transaction_mode", base["OPTIONS"])

    def test_compatibilidad_de_los_archivos_anteriores(self):
        self.assertEqual(self.configurar(self.pg)["ENGINE"], "django.db.backends.postgresql")
        self.assertEqual(self.configurar({})["NAME"], self.raiz / "sqlite.db")
        with self.assertRaises(ImproperlyConfigured):
            self.configurar({}, debug=False)
        (self.raiz / "sqlite.db").touch()
        self.assertEqual(self.configurar({}, debug=False)["NAME"], self.raiz / "sqlite.db")
        self.assertEqual(self.configurar(self.pg)["ENGINE"], "django.db.backends.postgresql")
        with self.assertRaisesMessage(ImproperlyConfigured, "DB_PASSWORD"):
            self.configurar({"DB_NAME": "agenda", "DB_USER": "app"})

    def test_configuracion_invalida_no_activa_otro_motor(self):
        for opciones, clave in [
            ({"DB_ENGINE": ""}, "DB_ENGINE"),
            ({"DB_ENGINE": "posgresql"}, "DB_ENGINE"),
            ({"DB_ENGINE": "postgresql", "DB_PASSWORD": " "}, "DB_PASSWORD"),
            ({"DB_PORT": "65536"}, "DB_PORT"),
            ({"DB_SSLMODE": "invalido"}, "DB_SSLMODE"),
            ({"DB_TEST_NAME": "agenda"}, "DB_TEST_NAME"),
            ({"DB_ENGINE": "sqlite", "SQLITE_PATH": "agenda-pruebas.sqlite3"}, "pruebas"),
            ({"DB_ENGINE": "sqlite", "SQLITE_PATH": ""}, "SQLITE_PATH"),
            ({"DB_ENGINE": "sqlite", "SQLITE_TIMEOUT": "0"}, "SQLITE_TIMEOUT"),
        ]:
            with self.subTest(clave=clave), self.assertRaisesMessage(ImproperlyConfigured, clave):
                self.configurar(self.pg | opciones)


class MotorActivoTests(TestCase):
    def test_diagnostico_de_la_conexion(self):
        salida = StringIO()
        call_command("comprobar_bd", stdout=salida)
        self.assertIn(connection.vendor, salida.getvalue().lower())
        self.assertIn("Conexión verificada", salida.getvalue())

    def test_la_base_impide_turnos_activos_invalidos_incluso_sin_formulario(self):
        for inicio, fin in [(time(6, 30), time(7, 30)), (time(8), time(10)), (time(23), time(0))]:
            with self.subTest(inicio=inicio), self.assertRaises(IntegrityError), transaction.atomic():
                Horario.objects.create(inicio=inicio, fin=fin, activo=True)
        Horario.objects.create(inicio=time(22), fin=time(23), activo=True)
        Horario.objects.create(inicio=time(8), fin=time(10), activo=False)
