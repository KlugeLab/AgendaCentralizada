import io
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.utils import timezone
from PIL import Image

from .models import Equipo, FotoCita, Perfil, Reunion


def muestra(fmt="PNG"):
    buf = io.BytesIO()
    exif = Image.Exif()
    exif[270] = "Etiqueta privada"
    Image.new("RGB", (120, 80), "blue").save(buf, format=fmt, exif=exif)
    return SimpleUploadedFile(
        "anotacion." + fmt.lower(), buf.getvalue(), content_type="image/" + fmt.lower()
    )


@override_settings(SECURE_SSL_REDIRECT=False)
class Campo(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_superuser("principal", password=None)
        cls.a = Equipo.objects.get(nombre="Distrito 1")
        cls.b = Equipo.objects.get(nombre="Distrito 2")
        for rol in Perfil.Rol.values:
            u = User.objects.create_user(rol)
            setattr(cls, rol, u)
            Perfil.objects.create(
                usuario=u,
                rol=rol,
                equipo=cls.a if rol in ("distrito", "asesora") else None,
            )
        datos = {
            "nombre": "Contacto de prueba",
            "telefono": "0000000012",
            "direccion": "Prueba",
            "personas": 7,
            "estado": "realizada",
            "registrado_por": cls.admin,
        }
        ayer = timezone.now() - timedelta(days=1)
        cls.r = Reunion.objects.create(
            **datos,
            titulo="Sede A",
            fecha_hora=ayer,
            equipo=cls.a,
            latitud="20.9911",
            longitud="-89.6555",
        )
        cls.otra = Reunion.objects.create(
            **datos, titulo="Solo B", fecha_hora=ayer, equipo=cls.b
        )
        for i, mod in enumerate(
            [
                {"estado": "pendiente"},
                {"cancelada": True},
                {"por_reagendar": True},
                {"estado": "no_asistio"},
                {"fecha_hora": ayer + timedelta(days=8)},
            ]
        ):
            Reunion.objects.create(
                **{
                    **datos,
                    "fecha_hora": ayer - timedelta(days=i + 1),
                    "equipo": cls.a,
                    **mod,
                }
            )

    def setUp(self):
        t = TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.base = Path(t.name)
        cfg = override_settings(FOTOS_PRIVADAS=t.name)
        cfg.enable()
        self.addCleanup(cfg.disable)
        self.ruta = f"/gestion/citas/{self.r.pk}/"
        self.cita = self.ruta + "fotos/cita/"
        self.pase = self.ruta + "fotos/asistencia/"
        self.client.force_login(self.distrito)

    def subir(self, ruta, archivos=None):
        return self.client.post(
            ruta, {"accion": "agregar", "archivos": archivos or [muestra()]}
        )

    def test_mapa(self):
        url = "/gestion/mapa/"
        for u in (self.distrito, self.admin, self.coordina):
            self.client.force_login(u)
            resp = self.client.get(url)
            self.assertContains(resp, "Mapa de sesiones")
            self.assertNotContains(resp, "0000000012")
            regs = resp.context["datos"]["meetings"]
            self.assertEqual(len(regs), 1 if u == self.distrito else 2)
            self.assertEqual(
                next(r for r in regs if r["id"] == self.r.pk)["punto"],
                [20.9911, -89.6555],
            )
            if u == self.distrito:
                self.assertNotContains(resp, "Solo B")
            else:
                self.assertTrue(any(r["punto"] is None for r in regs))
        for u in (self.validador, self.asesora):
            self.client.force_login(u)
            self.assertEqual(self.client.get(url).status_code, 403)

    def test_formularios_y_foto_sin_exif(self):
        self.assertContains(self.client.get(self.ruta), 'data-tipo="cita"')
        self.assertContains(
            self.client.get(self.ruta + "asistentes/"), 'data-tipo="asistencia"'
        )
        resp = self.subir(self.cita, [muestra("JPEG"), muestra("PNG"), muestra("WEBP")])
        self.assertEqual(resp.status_code, 200)
        fotos = resp.json()["lista"]
        self.assertEqual(len(fotos), 3)
        self.assertEqual(self.client.get(self.pase).json()["lista"], [])
        img = self.client.get(fotos[0]["url"])
        self.assertEqual(img["Content-Type"], "image/jpeg")
        self.assertIn("no-store", img["Cache-Control"])
        self.assertEqual(
            Image.open(io.BytesIO(b"".join(img.streaming_content))).getexif(), {}
        )
        self.assertEqual(self.r.asistentes.count(), 0)
        self.assertEqual(len(list(self.base.rglob("*.jpg"))), 3)

    def test_permisos_directos(self):
        foto = self.subir(self.pase).json()["lista"][0]
        url = foto["url"]
        otra = "/gestion/citas/" + str(self.otra.pk) + "/fotos/cita/"
        self.assertEqual(self.subir(otra).status_code, 404)
        self.assertEqual(
            self.client.get(url.replace("asistencia/", "cita/")).status_code, 404
        )
        for u in (self.coordina, self.validador, self.asesora):
            self.client.force_login(u)
            self.assertEqual(self.client.get(url).status_code, 403)
            self.assertEqual(self.subir(self.pase).status_code, 403)
        self.client.force_login(self.coordina)
        fo = self.subir(self.cita).json()["lista"][0]
        self.client.force_login(self.distrito)
        self.assertEqual(
            self.client.post(
                self.cita, {"accion": "quitar", "foto": fo["id"]}
            ).status_code,
            403,
        )
        self.client.force_login(self.admin)
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(
                self.client.post(
                    self.pase, {"accion": "quitar", "foto": foto["id"]}
                ).status_code,
                200,
            )
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(len(list(self.base.rglob("*.jpg"))), 1)
        self.client.logout()
        self.assertEqual(self.client.get(fo["url"]).status_code, 302)

    def test_validacion_lotes_y_canceladas(self):
        falso = SimpleUploadedFile("muestra.jpg", b"<svg/>", content_type="image/jpeg")
        self.assertEqual(self.subir(self.pase, [muestra(), falso]).status_code, 400)
        self.assertEqual(
            self.subir(self.pase, [muestra() for _ in range(5)]).status_code, 400
        )
        self.assertFalse(FotoCita.objects.exists())
        self.r.cancelada = True
        self.r.save()
        self.assertEqual(self.subir(self.cita).status_code, 409)
        self.assertFalse(list(self.base.rglob("*.jpg")))

    @patch("eventos.gestion.citas.transcribir", return_value="Alma Prueba")
    def test_ocr_solo_foto_asistencia(self, leer):
        url = self.ruta + "asistentes/"
        f = self.subir(self.cita).json()["lista"][0]
        self.assertEqual(
            self.client.post(url, {"accion": "leer", "foto": f["id"]}).status_code, 404
        )
        f = self.subir(self.pase).json()["lista"][0]
        self.assertContains(
            self.client.post(url, {"accion": "leer", "foto": f["id"]}), "Alma Prueba"
        )
        leer.assert_called_once()
        self.assertFalse(self.r.asistentes.exists())
        with self.captureOnCommitCallbacks(execute=True):
            self.r.delete()
        self.assertFalse(list(self.base.rglob("*.jpg")))
