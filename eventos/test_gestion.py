import uuid
from datetime import datetime, timedelta
from io import StringIO

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.utils import timezone

from .gestion.datos import propuestas
from .gestion.registro import cola
from .models import (
    Contacto,
    Equipo,
    Felicitacion,
    Horario,
    Llamada,
    Perfil,
    Reunion,
    Seccion,
)


@override_settings(SECURE_SSL_REDIRECT=False)
class Flujos(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.hoy = timezone.localdate()
        cls.dia = cls.hoy + timedelta(days=12)
        cls.a = Equipo.objects.get(nombre="Distrito 1")
        cls.b = Equipo.objects.get(nombre="Distrito 2")
        cls.h = Horario.objects.filter(activo=True).first()
        cls.admin = User.objects.create_superuser("administracion", password=None)
        for k in Perfil.Rol.values:
            u = User.objects.create_user(k)
            setattr(cls, k, u)
            Perfil.objects.create(
                usuario=u, rol=k, equipo=cls.a if k in ["asesora", "distrito"] else None
            )
        cls.persona = Contacto.objects.create(
            nombres="Lucía",
            paterno="Mena",
            materno="Cruz",
            celular="0000000123",
            direccion="Dirección ficticia",
            municipio="Mérida",
            seccion=309,
            validado=True,
            interes="si",
            permite_llamar=True,
            equipo=cls.a,
            por=cls.validador,
            ingreso=cls.hoy,
            evidencia="Prueba",
        )
        cls.otro = Contacto.objects.create(
            nombres="Reservada",
            celular="0000000124",
            validado=True,
            interes="si",
            permite_llamar=True,
            equipo=cls.b,
            por=cls.validador,
        )
        cls.pend = Contacto.objects.create(
            nombres="En revisión",
            celular="0000000125",
            validado=False,
            permite_llamar=True,
            equipo=cls.a,
            por=cls.validador,
        )
        cls.cita = Reunion.objects.create(
            nombre="Cita ajena",
            telefono=cls.otro.celular,
            personas=1,
            fecha_hora=timezone.make_aware(datetime.combine(cls.dia, cls.h.inicio)),
            hora_fin=cls.h.fin,
            horario=cls.h,
            direccion="Fuera del distrito",
            registrado_por=cls.admin,
            equipo=cls.b,
            contacto=cls.otro,
        )
        cls.url = f"/gestion/llamadas/{cls.persona.pk}/"
        cls.url_otra = f"/gestion/citas/{cls.cita.pk}/"

    def datos(self, **cambios):
        return (
            dict(
                token=str(uuid.uuid4()),
                resultado="cita",
                revision=0,
                fecha=self.dia.isoformat(),
                horario=self.h.pk,
                personas=5,
                direccion="Lugar ficticio",
                equipo=self.b.pk,
                nombre="Alterado",
                telefono="0123456789",
            )
            | cambios
        )

    def agendar(self):
        self.client.force_login(self.asesora)
        resp = self.client.post(self.url, self.datos())
        self.assertEqual(resp.status_code, 302)
        return self.persona.citas.get()

    def test_separacion(self):
        self.client.force_login(self.asesora)
        r = self.client.get("/gestion/llamadas/")
        self.assertContains(r, "Lucía")
        self.assertNotContains(r, "Reservada")
        self.assertNotContains(r, "En revisión")
        for c in (self.otro, self.pend):
            self.assertEqual(
                self.client.post(
                    f"/gestion/llamadas/{c.pk}/", self.datos()
                ).status_code,
                404,
            )
        for path in (
            "/gestion/importar/",
            "/gestion/diario/",
            "/gestion/usuarios/",
            "/gestion/contactos/",
            "/gestion/citas/",
            "/excel/",
            "/dia/",
            "/clasica/",
            "/reporte/",
            "/admin/",
            "/avisos/",
            "/nuevo/",
        ):
            self.assertEqual(self.client.get(path).status_code, 403)
        self.assertEqual(self.client.post("/api/agenda", self.datos()).status_code, 403)
        self.assertEqual(self.client.get("/api/agenda").json()["meetings"], [])
        self.client.force_login(self.distrito)
        for path in ("", "asistentes/", "lista/"):
            self.assertEqual(self.client.get(self.url_otra + path).status_code, 404)
        self.assertEqual(
            self.client.post(
                self.url_otra, {"accion": "cancelar", "revision": 0}
            ).status_code,
            404,
        )
        self.assertNotContains(self.client.get("/gestion/citas/"), "Cita ajena")
        self.client.force_login(self.validador)
        self.assertEqual(self.client.get("/gestion/diario/").status_code, 200)
        self.assertEqual(
            self.client.post(
                self.url_otra, {"accion": "cancelar", "revision": 0}
            ).status_code,
            403,
        )

    def test_formulario_y_catalogo(self):
        self.client.force_login(self.validador)
        datos = dict(
            nombres="Amalia",
            paterno="Rosado",
            materno="Suárez",
            celular="0000000987",
            direccion="Prueba",
            municipio="Mérida",
            seccion="0309",
            equipo=self.b.pk,
            revision=0,
            interes="si",
            validado="on",
            permite_llamar="on",
            evidencia="Prueba",
            nacimiento="1987-04-05",
        )
        post = lambda d: self.client.post("/gestion/contactos/nuevo/", d)
        self.assertEqual(post(datos | {"seccion": "92001"}).status_code, 200)
        self.assertEqual(post(datos | {"evidencia": ""}).status_code, 200)
        self.assertEqual(post(datos).status_code, 302)
        c = Contacto.objects.get(nombres="Amalia")
        self.assertEqual(c.equipo, self.a)
        self.assertEqual(c.revisado_por, self.validador)
        self.assertEqual(propuestas(c)["rfc"], "ROSA870405???")
        self.assertFalse(c.curp or c.rfc)
        self.assertEqual(
            self.client.get("/gestion/distrito/?municipio=merida&seccion=309").json()[
                "distrito"
            ],
            self.a.nombre,
        )
        self.assertEqual(
            self.client.post("/gestion/secciones/", datos).status_code, 403
        )
        self.client.force_login(self.admin)
        self.client.post(
            "/gestion/secciones/",
            dict(municipio="MÉRIDA", numero=309, equipo=self.b.pk, fuente="prueba"),
        )
        c.refresh_from_db()
        self.assertEqual(c.equipo, self.b)
        self.assertFalse(c.validado)

    def test_creacion_y_reagenda_no_duplican(self):
        self.client.force_login(self.asesora)
        payload = self.datos()
        self.assertEqual(self.client.post(self.url, payload).status_code, 302)
        self.assertEqual(self.client.post(self.url, payload).status_code, 302)
        r = self.persona.citas.get()
        self.assertEqual(
            (r.equipo, r.nombre, r.telefono),
            (self.a, self.persona.nombre, self.persona.celular),
        )
        self.assertEqual(Llamada.objects.count(), 1)
        self.assertFalse(cola(self.a).exists())
        antes = r.fecha_hora
        self.client.force_login(self.distrito)
        path = f"/gestion/citas/{r.pk}/"
        self.assertEqual(
            self.client.post(
                path, dict(accion="pendiente", revision=r.revision)
            ).status_code,
            302,
        )
        r.refresh_from_db()
        self.assertTrue(r.por_reagendar)
        self.assertTrue(cola(self.a).first().reagendar)
        self.persona.refresh_from_db()
        self.client.force_login(self.asesora)
        self.assertEqual(
            self.client.post(
                self.url,
                self.datos(
                    fecha=(self.dia + timedelta(days=1)).isoformat(),
                    revision=self.persona.revision,
                ),
            ).status_code,
            302,
        )
        r.refresh_from_db()
        self.assertFalse(r.por_reagendar)
        self.assertNotEqual(r.fecha_hora, antes)
        self.assertEqual(self.persona.citas.count(), 1)
        self.assertEqual(Llamada.objects.get(resultado="cita").inicio_agendado, antes)
        self.assertEqual(
            Llamada.objects.get(resultado="reagendada").inicio_agendado, r.fecha_hora
        )
        self.client.force_login(self.validador)
        diario = self.client.get("/gestion/diario/")
        self.assertEqual(
            diario.context["totales"],
            dict(llamadas=2, nuevas=1, cambios=1, agendadas=2),
        )
        self.assertNotContains(diario, self.persona.celular)
        self.assertContains(
            self.client.get("/gestion/diario/?csv=1"), "asesora,Distrito 1,2,1,1,2"
        )

    def test_estados_ubicacion_asistencia(self):
        r = self.agendar()
        self.client.force_login(self.distrito)
        path = f"/gestion/citas/{r.pk}/"
        self.assertEqual(self.client.get(path + "lista/").status_code, 200)
        self.assertEqual(
            self.client.post(
                path + "asistentes/",
                dict(accion="alta", nombres="Ejemplo", interes="pendiente"),
            ).status_code,
            302,
        )
        self.assertEqual(
            self.client.post(
                path + "asistentes/",
                dict(
                    accion="lista",
                    texto="Elena | Mena | Pérez | 0000000123\nLuis Méndez Paz",
                    revisado="on",
                ),
            ).status_code,
            302,
        )
        self.assertEqual(
            r.asistentes.filter(validado=False, permite_llamar=False).count(), 3
        )
        self.assertEqual(
            self.client.post(
                path,
                dict(accion="ubicar", revision=r.revision, latitud="100", longitud="1"),
            ).status_code,
            200,
        )
        self.assertEqual(
            self.client.post(
                path,
                dict(
                    accion="ubicar",
                    revision=r.revision,
                    latitud="20.97",
                    longitud="-89.53",
                ),
            ).status_code,
            302,
        )
        self.assertContains(self.client.get(path), "20.970000%2C-89.530000")
        r.refresh_from_db()
        self.client.post(
            path,
            self.datos(
                accion="reservar",
                revision=r.revision,
                fecha=(self.dia + timedelta(days=3)).isoformat(),
                equipo=self.b.pk,
                direccion="Cambio prohibido",
            ),
        )
        r.refresh_from_db()
        self.assertEqual(r.equipo, self.a)
        self.assertEqual(r.direccion, "Lugar ficticio")
        self.assertEqual(timezone.localdate(r.fecha_hora), self.dia + timedelta(days=3))
        self.client.post(path, dict(accion="validar", revision=r.revision))
        r.refresh_from_db()
        self.assertEqual(r.estado, "realizada")
        self.client.post(path, dict(accion="cancelar", revision=r.revision))
        r.refresh_from_db()
        self.assertTrue(r.cancelada)

    def test_sin_interes_y_duplicacion(self):
        self.client.force_login(self.asesora)
        self.assertEqual(
            self.client.post(self.url, self.datos(resultado="no")).status_code, 302
        )
        self.assertFalse(cola().filter(pk=self.persona.pk).exists())
        self.pend.celular = self.persona.celular
        self.pend.validado = True
        self.pend.save()
        self.assertFalse(cola().filter(pk=self.pend.pk).exists())
        self.assertEqual(Llamada.objects.count(), 1)

    def test_coordinacion(self):
        self.client.force_login(self.coordina)
        self.assertEqual(self.client.get("/gestion/ejecutivo/").status_code, 200)
        self.assertTrue(self.client.get("/api/agenda?reporte=1").json()["reportes"])
        self.assertEqual(
            self.client.post(
                self.url_otra, self.datos(accion="reservar", direccion="Nueva sede")
            ).status_code,
            302,
        )
        self.cita.refresh_from_db()
        self.assertEqual(self.cita.direccion, "Nueva sede")
        self.assertNotContains(self.client.get("/gestion/usuarios/"), "administracion")
        for u in (self.admin, self.validador, self.coordina):
            self.assertEqual(
                self.client.post(f"/gestion/usuarios/{u.pk}/", {}).status_code, 404
            )
        self.assertEqual(self.client.get("/gestion/usuarios/nuevo/").status_code, 403)
        url = f"/gestion/usuarios/{self.asesora.pk}/"
        datos = dict(
            username="asesora",
            first_name="Revisora",
            rol="admin",
            equipo=self.a.pk,
            is_active="on",
        )
        self.assertEqual(self.client.post(url, datos).status_code, 200)
        self.assertEqual(
            self.client.post(url, datos | {"rol": "asesora"}).status_code, 302
        )
        self.asesora.refresh_from_db()
        self.assertFalse(self.asesora.is_superuser)
        self.assertEqual(self.asesora.first_name, "Revisora")

    def test_usuarios_y_filtro(self):
        self.client.force_login(self.admin)
        r = self.client.get("/gestion/usuarios/?perfil=asesora")
        self.assertEqual([u.username for u in r.context["lista"]], ["asesora"])
        clave = uuid.uuid4().hex
        r = self.client.post(
            "/gestion/usuarios/nuevo/",
            dict(
                first_name="Alta",
                username="nuevo",
                rol="admin",
                clave=clave,
                repetir=clave,
                is_active="on",
            ),
        )
        self.assertEqual(r.status_code, 302)
        self.assertTrue(User.objects.get(username="nuevo").is_superuser)

    def test_importacion_csv_y_vista_previa(self):
        self.client.force_login(self.validador)

        def post(firma="", datos="Juana Pérez Ortiz"):
            archivo = SimpleUploadedFile(
                "prueba.csv",
                (
                    "Nombre completo;Sección electoral;Municipio;Interés;Celular\n"
                    + datos
                    + ";0309;Mérida;No;0000000999\n"
                ).encode(),
            )
            return self.client.post(
                "/gestion/importar/", {"archivo": archivo, "firma": firma}
            )

        firma = post().context["firma"]
        self.assertEqual(post(firma, "Otra persona").status_code, 200)
        self.assertFalse(Contacto.objects.filter(referencia__isnull=False).exists())
        for _ in range(2):
            self.assertEqual(post(firma).status_code, 302)
        c = Contacto.objects.get(referencia__isnull=False)
        self.assertFalse(c.validado or c.permite_llamar)
        self.assertEqual(
            (c.nombres, c.paterno, c.materno, c.interes, c.equipo),
            ("Juana", "Pérez", "Ortiz", "no", self.a),
        )

    def test_cumple_tiene_autorizacion_y_es_idempotente(self):
        Contacto.objects.update(nacimiento=self.hoy)
        call_command("cumpleanos", stdout=StringIO())
        self.assertEqual(Felicitacion.objects.count(), 0)
        Contacto.objects.filter(pk__in=[self.persona.pk, self.pend.pk]).update(
            whatsapp=True, felicitaciones=True
        )
        for i in range(2):
            call_command("cumpleanos", stdout=StringIO())
        self.assertEqual(Felicitacion.objects.get().contacto, self.persona)
        self.client.force_login(self.admin)
        self.client.post("/gestion/cumpleanos/", {"texto": "Saludos, {nombre}."})
        self.assertEqual(Felicitacion.objects.get().mensaje, "Saludos, Lucía.")

    def test_orden_y_conflicto_de_horario(self):
        r = self.agendar()
        self.client.force_login(self.distrito)
        self.client.post(
            f"/gestion/citas/{r.pk}/", dict(accion="pendiente", revision=r.revision)
        )
        self.pend.validado = True
        self.pend.interes = "si"
        self.pend.save()
        antigua = Contacto.objects.create(
            nombres="Nombre",
            celular="0000000111",
            validado=True,
            permite_llamar=True,
            ingreso=self.hoy - timedelta(days=40),
            equipo=self.a,
        )
        self.assertEqual(list(cola(self.a)), [self.persona, self.pend, antigua])
        self.client.force_login(self.asesora)
        self.assertEqual(
            self.client.post(
                f"/gestion/llamadas/{self.pend.pk}/", self.datos()
            ).status_code,
            302,
        )
        self.persona.refresh_from_db()
        self.assertEqual(
            self.client.post(
                self.url, self.datos(revision=self.persona.revision)
            ).status_code,
            200,
        )
        self.assertEqual(Llamada.objects.count(), 2)

    def test_formularios_csrf_y_acceso_inactivo(self):
        c = Client(enforce_csrf_checks=True)
        c.force_login(self.asesora)
        self.assertEqual(c.post(self.url, self.datos()).status_code, 403)
        Perfil.objects.filter(usuario=self.asesora).update(equipo=None)
        self.assertEqual(c.get("/gestion/llamadas/").status_code, 403)

    def test_perfil_cambio_sin_adquirir_privilegios(self):
        self.client.force_login(self.asesora)
        res = self.client.post(
            "/gestion/perfil/",
            dict(
                accion="nombre",
                first_name="Nombre propio",
                rol="admin",
                equipo=self.b.pk,
                is_superuser=True,
            ),
        )
        self.assertEqual(res.status_code, 302)
        self.asesora.refresh_from_db()
        self.assertEqual(self.asesora.first_name, "Nombre propio")
        self.assertFalse(self.asesora.is_superuser)
        self.assertEqual(self.asesora.perfil.equipo, self.a)

    def test_coordinacion_no_asigna_distritos_ni_crea_por_ruta_anterior(self):
        self.client.force_login(self.coordina)
        self.assertEqual(
            self.client.post("/usuarios/", dict(username="fuera")).status_code, 403
        )
        self.assertEqual(self.client.get("/reporte/excel/").status_code, 200)
        self.assertEqual(self.client.get("/reporte/").status_code, 200)
        resp = self.client.post(
            f"/gestion/usuarios/{self.distrito.pk}/",
            dict(
                rol="distrito",
                equipo=self.b.pk,
                first_name="Nombre",
                username="distrito",
                is_active="on",
            ),
        )
        self.assertEqual(resp.status_code, 302)
        self.distrito.refresh_from_db()
        self.assertEqual(self.distrito.perfil.equipo, self.a)
        self.assertNotIn(
            "telefono", self.client.get("/api/agenda?reporte=1").json()["meetings"][0]
        )

    def test_distritacion_local_y_revisiones(self):
        self.assertEqual(Seccion.objects.filter(municipio="MERIDA").count(), 487)
        self.assertEqual(
            Seccion.objects.filter(municipio="MERIDA")
            .order_by()
            .values("equipo")
            .distinct()
            .count(),
            9,
        )
        self.client.force_login(self.validador)
        path = f"/gestion/contactos/{self.persona.pk}/"
        datos = dict(
            nombres="Lucía",
            paterno="Mena",
            materno="Cruz",
            celular=self.persona.celular,
            municipio="Mérida",
            seccion=309,
            direccion="Zona de prueba",
            interes="si",
            permite_llamar="on",
            evidencia="Prueba",
            validado="on",
            revision=0,
        )
        self.assertEqual(self.client.post(path, datos).status_code, 302)
        self.assertEqual(
            self.client.post(path, datos | dict(nombres="Viejo")).status_code, 200
        )
        self.persona.refresh_from_db()
        self.assertEqual(self.persona.nombres, "Lucía")
        self.assertEqual(
            self.client.post(
                path, datos | dict(revision=1, celular="0000000991")
            ).status_code,
            200,
        )
        self.persona.refresh_from_db()
        self.assertEqual(self.persona.celular, "0000000123")

    def test_cita_previa_sin_contacto_requiere_validacion(self):
        self.cita.contacto = None
        self.cita.save()
        self.client.force_login(self.coordina)
        self.client.post(self.url_otra, dict(accion="pendiente", revision=0))
        self.cita.refresh_from_db()
        self.assertTrue(self.cita.por_reagendar)
        self.assertFalse(self.cita.contacto.validado)
        self.assertFalse(cola(self.b).filter(pk=self.cita.contacto_id).exists())
