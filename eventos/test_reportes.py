"""La vista clásica y el panel deben usar la misma fecha y los mismos estados."""
from datetime import datetime, time, timezone as utc
from django.contrib.auth.models import User
from django.test import TestCase, override_settings

from .models import Equipo, Reunion


@override_settings(SECURE_SSL_REDIRECT=False)
class ReporteTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_superuser(username="qa.informe", password=None)
        cls.usuario = User.objects.create_user(username="qa.operador", password=None)
        cls.a = Equipo.objects.create(nombre="Norte")
        cls.b = Equipo.objects.create(nombre="Sur", activo=False)
        for dia, hora, distrito, p, estado, cancelada in [
            (8, 1, cls.a, 7, "realizada", False),  # en Mérida sigue siendo el 7
            (8, 1, cls.b, 11, "pendiente", False),
            (9, 1, cls.b, 200, "confirmada", True),
            (10, 1, cls.a, 4, "no_asistio", False),
            (11, 1, cls.a, 15, "confirmada", False),
        ]:
            Reunion.objects.create(
                equipo=distrito, personas=p, estado=estado, cancelada=cancelada,
                fecha_hora=datetime(2026, 12, dia, hora, tzinfo=utc.utc), hora_fin=time(20),
                nombre="Dato privado", direccion="Domicilio de prueba", telefono="0000000000",
                registrado_por=cls.admin,
            )

    def setUp(self):
        self.client.force_login(self.admin)
        self.rango = {"desde": "2026-12-07", "hasta": "2026-12-09"}

    def test_dias_de_merida_y_actividades_simultaneas(self):
        resp = self.client.get("/reporte/", self.rango)
        self.assertContains(resp, 'id="cifras-graficas"')
        self.assertNotContains(resp, "Dato privado")
        self.assertNotContains(resp, "Domicilio de prueba")
        self.assertEqual(resp.context["total"], {"equipos": 2, "reuniones": 3, "personas": 22})
        self.assertEqual(resp.context["graficas"]["diario"], {
            "2026-12-07": {"n": 2, "p": 18, "r": 1},
            "2026-12-09": {"n": 1, "p": 4, "r": 0},
        })
        datos = self.client.get("/api/agenda?reporte=1").json()["meetings"]
        self.assertEqual([m["fecha"] for m in datos if m["estado"]=="realizada"], ["2026-12-07"])

    def test_filtro_distrito_inactivo_y_csv(self):
        params = {**self.rango, "distrito": str(self.b.pk)}
        resp = self.client.get("/reporte/", params)
        self.assertEqual(resp.context["graficas"]["n"], 1)
        self.assertEqual(resp.context["graficas"]["diario"], {"2026-12-07": {"n": 1, "p": 11, "r": 0}})
        csv = self.client.get("/reporte/excel/", params).content.decode("utf-8-sig")
        self.assertIn("Sur,1,11", csv)
        self.assertNotIn("Norte", csv)

    def test_solo_canceladas(self):
        params = {"desde": "2026-12-08", "hasta": "2026-12-08"}
        datos = self.client.get("/reporte/", params).context["graficas"]
        self.assertEqual(datos["diario"], {})
        self.assertEqual(datos["n"], 0)

    def test_operador_sin_acceso_a_reportes(self):
        self.client.force_login(self.usuario)
        for ruta in ("/reporte/", "/reporte/excel/", "/api/agenda?reporte=1"):
            self.assertEqual(self.client.get(ruta).status_code, 403)
