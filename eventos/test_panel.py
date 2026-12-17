"""Recorrido integrado del panel, con base de datos independiente."""
import json
import secrets
from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase, Client, override_settings
from django.utils import timezone
from .models import Equipo, Horario, Reunion


@override_settings(SECURE_SSL_REDIRECT=False)
class PanelTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(username="supervision", password=secrets.token_urlsafe(26))
        self.client.force_login(self.admin)
        self.equipo = Equipo.objects.create(nombre="Distrito Aurora")
        self.horario = Horario.objects.create(inicio="11:00", fin="12:00")
        self.clave = secrets.token_urlsafe(26)
        self.usuario = dict(kind="users", nombre="Iris Prueba", usuario="iris.demo",
                            equipo=self.equipo.pk, password1=self.clave, password2=self.clave,
                            activo=True)
        self.turno = dict(kind="meetings", equipo=self.equipo.pk, titulo="Planeación",
                          nombre="Leo Prueba", telefono="0000000000", direccion="Aula de prueba",
                          fecha=(timezone.localdate()+timedelta(days=10)).isoformat(),
                          horario=self.horario.pk, estado="confirmada", notas="", personas=4)

    def enviar(self, payload, status=200):
        r = self.client.post("/api/agenda", json.dumps(payload), content_type="application/json")
        self.assertEqual(r.status_code, status, r.content[:220])
        self.assertNotIn(self.clave.encode(), r.content)
        return r.json()

    def test_panel_privado_y_clasico(self):
        self.assertEqual(Client().get("/").status_code, 302)
        self.assertContains(self.client.get("/"), "panel.js")
        self.assertContains(self.client.get("/clasica/"), "Administración")
        self.assertContains(self.client.get("/usuarios/"), "Nuevo usuario")
        fields = list(self.client.get("/gestion/usuarios/nuevo/").context["form"].fields)
        self.assertEqual(fields, ["first_name","rol","equipo","username","clave","repetir","is_active"])

    def test_usuarios_y_permisos(self):
        self.enviar({**self.usuario, "password2": "x"}, 400)
        self.enviar({**self.usuario, "admin": True})
        nuevo = User.objects.get(username="iris.demo")
        self.assertFalse(nuevo.is_superuser or nuevo.is_staff)
        self.assertEqual(nuevo.perfil.equipo, self.equipo)
        self.assertTrue(self.client.login(username="iris.demo", password=self.clave))
        self.assertEqual(self.client.get("/api/agenda").json()["users"], [])
        self.enviar(self.usuario, 403)
        self.enviar(dict(kind="teams",nombre="Nuevo"), 403)
        self.enviar(dict(kind="slots",inicio="09:00",fin="10:00"), 403)
        self.enviar(self.turno,403)
        self.assertFalse(Reunion.objects.exists())

    def test_creacion_edicion_desactivacion(self):
        self.enviar(self.usuario)
        u = User.objects.get(username="iris.demo")
        self.enviar({**self.usuario, "usuario": "IRIS.DEMO"}, 400)
        self.enviar({**self.usuario, "id": u.pk, "nombre": "Iris Dos", "activo": False,
                     "password1": "", "password2": ""})
        u.refresh_from_db()
        self.assertFalse(u.is_active)
        self.assertEqual(u.first_name,"Iris Dos")
        self.assertTrue(u.check_password(self.clave))

    def test_equipos_horarios(self):
        equipo = dict(kind="teams", nombre="Taller ficticio", color="#287CC1", activo=True)
        result = self.enviar(equipo)
        self.assertTrue(any(e["nombre"]==equipo["nombre"] for e in result["teams"]))
        self.enviar({**equipo,"nombre":"taller ficticio"},400)
        self.enviar(dict(kind="slots", inicio="10:00",fin="09:00",activo=True),400)
        h = dict(kind="slots", inicio="14:00",fin="15:00",activo=True)
        result = self.enviar(h)
        self.assertTrue(any(s["inicio"]=="14:00" for s in result["slots"]))
        self.enviar(h,400)

    def test_validar_horas_completas_al_crear_y_activar(self):
        for ini, fin in (("17:15","18:15"),("14:00","14:45"),("10:00","12:00"),("09:00","09:00")):
            self.enviar(dict(kind="slots",inicio=ini,fin=fin,activo=True),400)
        previo = Horario.objects.create(inicio="07:15",fin="08:15",activo=False)
        self.horario.activo=False
        self.horario.save()
        self.enviar(dict(kind="bulkSlots",ids=[self.horario.pk,previo.pk],activo=True),400)
        self.assertFalse(Horario.objects.filter(pk__in=[self.horario.pk,previo.pk],activo=True).exists())

    def test_recrear_turno_no_vincula_ni_duplica_reservas(self):
        self.enviar(self.turno)
        pk=Reunion.objects.get().pk
        self.enviar(dict(kind="deleteSlot", id=self.horario.pk))
        self.enviar(dict(kind="slots", inicio="11:00",fin="12:00",activo=True))
        nuevo = Horario.objects.get(inicio="11:00")
        self.enviar({**self.turno,"horario":nuevo.pk},400)
        self.enviar({**self.turno,"id":pk,"horario":None,"titulo":"Conservar"})
        r=Reunion.objects.get()
        self.assertIsNone(r.horario_id)
        self.assertEqual(r.titulo,"Conservar")

    def test_cambiar_franja_no_mueve_reserva(self):
        self.enviar(self.turno)
        self.enviar(dict(kind="slots",id=self.horario.pk,inicio="15:00",fin="16:00",activo=True))
        r=Reunion.objects.get()
        self.assertIsNone(r.horario_id)
        self.assertEqual(timezone.localtime(r.fecha_hora).hour,11)
        self.assertEqual(r.hora_fin.hour,12)

    def test_reserva_traslape_y_reactivacion(self):
        result = self.enviar(self.turno)
        r = result["meetings"][0]
        self.assertEqual(r["titulo"],"Planeación")
        self.assertEqual(r["inicio"],"11:00")
        otro = self.horario
        self.enviar({**self.turno,"horario":otro.pk},400)
        op = dict(kind="meetings",id=r["id"], onlyStatus=True,estado="cancelada")
        self.enviar(op)
        self.enviar({**self.turno, "horario":otro.pk})
        self.enviar({**op, "estado":"pendiente"},400)
        self.assertEqual(Reunion.objects.filter(cancelada=False).count(),1)

    def test_csrf(self):
        cliente = Client(enforce_csrf_checks=True)
        cliente.force_login(self.admin)
        cliente.get("/")
        data = json.dumps(self.turno)
        self.assertEqual(cliente.post("/api/agenda",data,content_type="application/json").status_code,403)
        self.assertEqual(cliente.post("/api/agenda",data,content_type="application/json",
                                      HTTP_X_CSRFTOKEN=cliente.cookies["csrftoken"].value).status_code,200)

    def test_inactivos_y_fechas(self):
        self.enviar({**self.turno,"fecha":"2000-01-01"},400)
        self.enviar({**self.turno,"horario":None},400)
        self.equipo.activo=False
        self.equipo.save()
        self.enviar(self.usuario,400)
        self.enviar(self.turno,400)
        self.assertFalse(Reunion.objects.exists())

    def test_datos_ficticios_sin_credenciales(self):
        from django.core.management import call_command, CommandError
        from io import StringIO
        call_command("datos_ficticios", stdout=StringIO())
        self.assertEqual(Reunion.objects.count(), 4)
        usuarios = User.objects.filter(is_superuser=False)
        self.assertEqual(usuarios.count(), 4)
        self.assertTrue(all(not u.is_active and not u.has_usable_password() for u in usuarios))
        with self.assertRaises(CommandError):
            call_command("datos_ficticios", stdout=StringIO())
        self.assertEqual(Reunion.objects.count(), 4)

    def test_entrada_y_estaticos(self):
        from django.contrib.staticfiles import finders
        r = Client().get("/entrar/")
        self.assertContains(r, "Agenda Centralizada")
        for recurso in ("panel.js", "panel.css", "inter.woff2", "favicon.svg"):
            self.assertIsNotNone(finders.find(recurso))

    def test_distritos_y_color_nombre(self):
        pantalla = self.client.get("/gestion/usuarios/nuevo/")
        self.assertContains(pantalla, "Distrito")
        self.assertContains(pantalla, "Distrito Aurora · Morado (#6D5BD0)")
        self.assertContains(pantalla, "Distrito 1")
        self.assertNotContains(pantalla, ">Equipos</a")

    def test_activacion_conjunta_y_horario_inactivo(self):
        otro = Horario.objects.create(inicio="07:00", fin="08:00")
        ids = [self.horario.pk, otro.pk]
        op = dict(kind="bulkSlots", ids=ids, activo=False)
        self.enviar({**op, "ids": [otro.pk, 9999999]}, 400)
        self.assertEqual(Horario.objects.filter(pk__in=ids,activo=True).count(),2)
        self.enviar(op)
        self.assertFalse(Horario.objects.filter(pk__in=ids,activo=True).exists())
        self.enviar(self.turno,400)
        self.assertFalse(Reunion.objects.exists())
        activos = self.client.get("/clasica/").context["turnos_activos"]
        self.assertFalse(set(ids) & {s["id"] for s in activos})
        self.enviar({**op, "activo":True})
        self.enviar(self.turno)
        self.enviar(op)
        self.assertEqual(Reunion.objects.count(),1)
        reu = Reunion.objects.get()
        self.enviar({**self.turno,"id":reu.pk,"fecha":(timezone.localdate()+timedelta(days=15)).isoformat()},400)
        self.assertEqual(self.client.post("/horarios/estado/",{"ids":ids,"accion":"activar"}).status_code,302)
        self.assertEqual(Horario.objects.filter(pk__in=ids,activo=True).count(),2)

    def test_horario_borrado_conserva_historial_pero_no_permite_reprogramar(self):
        self.enviar(self.turno)
        reu = Reunion.objects.get()
        borrado = self.enviar(dict(kind="deleteSlot", id=self.horario.pk))
        self.assertIsNone(borrado["meetings"][0]["horario"])
        self.assertEqual([borrado["meetings"][0][k] for k in ("inicio","fin")], ["11:00","12:00"])
        self.enviar(self.turno,400)
        self.enviar(dict(kind="deleteSlot", id=self.horario.pk),400)
        vieja = {**self.turno, "id": reu.pk, "horario": None}
        self.enviar({**vieja, "fecha": (timezone.localdate()+timedelta(days=20)).isoformat()}, 400)
        self.enviar({**vieja, "titulo":"Nueva nota"})
        reu.refresh_from_db()
        self.assertEqual(reu.titulo, "Nueva nota")
        self.assertEqual(timezone.localtime(reu.fecha_hora).date().isoformat(), self.turno["fecha"])

    def test_reporte_borrado_y_cambios_masivos_exclusivos(self):
        self.enviar(self.turno)
        op = dict(kind="deleteMeeting",id=Reunion.objects.get().pk)
        u=User.objects.create_user("operador_prueba",is_staff=True)
        self.client.force_login(u)
        self.enviar(op,403)
        self.enviar(dict(kind="deleteSlot", id=self.horario.pk),403)
        self.enviar(dict(kind="bulkSlots", ids=[self.horario.pk],activo=False),403)
        self.assertEqual(self.client.get("/api/agenda?reporte=1").status_code,403)
        self.assertEqual(self.client.post("/horarios/estado/",{"ids":[self.horario.pk],"accion":"desactivar"}).status_code,403)
        self.assertEqual(Reunion.objects.count(),1)
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get("/api/agenda?reporte=1").status_code,200)
        self.enviar(op)
        self.assertFalse(Reunion.objects.exists())

    def test_elegir_turno_y_cambiar_usuario(self):
        self.assertContains(self.client.get("/clasica/"), "Cerrar sesión")
        self.assertEqual(self.client.get("/nuevo/",{"fecha":self.turno["fecha"],"turno":self.horario.pk}).context["form"].initial["horario"],self.horario.pk)
        self.assertEqual(self.client.post("/salir/").url,"/entrar/")
        self.assertEqual(self.client.get("/api/agenda").status_code,302)


class CuentasFicticiasTests(TestCase):
    def test_solo_dos_horarios_iniciales(self):
        self.assertEqual([str(h) for h in Horario.objects.filter(activo=True)],["17:00 a 18:00","19:00 a 20:00"])

    @override_settings(DEBUG=True, SECURE_SSL_REDIRECT=False)
    def test_cuentas_y_ejemplos_con_claves_independientes(self):
        from django.core.management import call_command, CommandError
        from io import StringIO
        salida = StringIO()
        call_command("cuentas_prueba", "--con-ejemplos", stdout=salida)
        self.assertEqual(Reunion.objects.count(), 4)
        self.assertEqual(Horario.objects.filter(activo=True).count(),2)
        self.assertEqual({timezone.localtime(r.fecha_hora).hour for r in Reunion.objects.all()}, {17,19})
        logins = [s.split() for s in salida.getvalue().splitlines() if s.startswith(("admin.demo ", "usuario.demo "))]
        self.assertEqual(len(logins), 2)
        self.assertTrue(logins[0][1] != logins[1][1])
        for cuenta, clave in logins:
            c = Client()
            self.assertTrue(c.login(username=cuenta, password=clave))
            self.assertEqual(c.get("/api/agenda").json()["admin"], cuenta == "admin.demo")
            self.assertEqual(c.get("/api/agenda?reporte=1").status_code, 200 if cuenta=="admin.demo" else 403)
        with self.assertRaises(CommandError):
            call_command("cuentas_prueba", stdout=StringIO())
        self.assertEqual(User.objects.filter(is_active=True).count(), 2)

    @override_settings(DEBUG=False)
    def test_no_habilitar_cuentas_en_produccion(self):
        from django.core.management import call_command, CommandError
        from io import StringIO
        with self.assertRaises(CommandError):
            call_command("cuentas_prueba", stdout=StringIO())
        self.assertFalse(User.objects.exists())
