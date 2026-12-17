"""Pruebas de regresión de concurrencia y autorización en SQLite y PostgreSQL."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, time, timedelta
from threading import Barrier

from django.contrib.auth.models import Permission, User
from django.db import close_old_connections, connections
from django.test import Client, TestCase, TransactionTestCase, override_settings
import secrets
import uuid
from django.urls import reverse
from django.utils import timezone

from .models import Contacto, Equipo, Horario, Llamada, Perfil, Reunion


@override_settings(SECURE_SSL_REDIRECT=False)
class ReservasConcurrentesTests(TransactionTestCase):
    def setUp(self):
        self.equipo, _ = Equipo.objects.get_or_create(nombre="Equipo de prueba")
        self.horario, _ = Horario.objects.get_or_create(inicio=time(17), fin=time(18))
        self.fecha = timezone.localdate() + timedelta(days=7)
        self.usuarios = [User.objects.create_superuser(username=f"operador{i}") for i in range(2)]
        self.clientes = []
        for usuario in self.usuarios:
            cliente = Client()
            cliente.force_login(usuario)
            self.clientes.append(cliente)

    def datos(self, nombre):
        return {
            "nombre": nombre, "telefono": "9990000000", "direccion": "Prueba ficticia",
            "personas": 5, "fecha": self.fecha.isoformat(), "horario": self.horario.pk,
            "equipo": self.equipo.pk, "notas": "",
        }

    def simultaneas(self, operaciones):
        barrera = Barrier(2, timeout=10)

        def enviar(i):
            close_old_connections()
            try:
                barrera.wait()
                ruta, datos = operaciones[i]
                return self.clientes[i].post(ruta, datos).status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            return list(pool.map(enviar, range(2)))

    def test_dos_asesoras_no_reservan_el_mismo_turno_desde_llamadas(self):
        operaciones = []
        for i, cliente in enumerate(self.clientes):
            asesora = User.objects.create_user(username=f"asesora{i}")
            Perfil.objects.create(usuario=asesora, rol="asesora", equipo=self.equipo)
            cliente.force_login(asesora)
            persona = Contacto.objects.create(
                nombres=f"Prueba {i}", paterno="Ejemplo", celular=f"000000000{i}",
                validado=True, interes="si", permite_llamar=True, equipo=self.equipo,
                por=self.usuarios[0], direccion="Calle de prueba", municipio="Mérida",
            )
            datos = self.datos("Prueba") | {"token": str(uuid.uuid4()), "resultado": "cita", "revision": 0}
            operaciones.append((f"/gestion/llamadas/{persona.pk}/", datos))
        resultados = self.simultaneas(operaciones)
        self.assertEqual(sorted(resultados), [200, 302])
        self.assertEqual(Reunion.objects.filter(equipo=self.equipo).count(), 1)
        self.assertEqual(Llamada.objects.filter(equipo=self.equipo).count(), 1)

    def test_dos_operadores_no_reservan_mismo_equipo_y_horario(self):
        resultados = self.simultaneas([
            (reverse("nuevo"), self.datos("Reserva A")),
            (reverse("nuevo"), self.datos("Reserva B")),
        ])
        self.assertCountEqual(resultados, [200, 302])
        self.assertEqual(Reunion.objects.filter(cancelada=False, equipo=self.equipo).count(), 1)

    def test_reactivacion_no_compite_con_reserva_nueva(self):
        respuesta = self.clientes[0].post(reverse("nuevo"), self.datos("Reserva previa"))
        self.assertEqual(respuesta.status_code, 302)
        anterior = Reunion.objects.get(nombre="Reserva previa")
        self.clientes[0].post(reverse("cancelar", args=[anterior.pk]))
        anterior.refresh_from_db()
        self.assertTrue(anterior.cancelada)
        resultados = self.simultaneas([
            (reverse("cancelar", args=[anterior.pk]), {}),
            (reverse("nuevo"), self.datos("Reserva nueva")),
        ])
        self.assertIn(resultados[1], [200, 302])
        self.assertEqual(resultados[0], 302)
        self.assertEqual(Reunion.objects.filter(cancelada=False, equipo=self.equipo).count(), 1)


# Solo la administración utiliza las rutas clásicas de la agenda. Las pruebas usan únicamente datos ficticios.
@override_settings(SECURE_SSL_REDIRECT=False)
class PermisosAgendaTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.a = Equipo.objects.create(nombre="Equipo A permisos")
        cls.b = Equipo.objects.create(nombre="Equipo B permisos")
        cls.h, _ = Horario.objects.get_or_create(inicio=time(17), fin=time(18))
        cls.fecha = timezone.localdate() + timedelta(days=7)
        cls.admin = User.objects.create_superuser("admin_prueba", password=secrets.token_urlsafe(24))
        cls.usuario = User.objects.create_user("usuario_prueba", password=secrets.token_urlsafe(24))
        cls.staff = User.objects.create_user("staff_prueba", is_staff=True)
        cls.staff.user_permissions.set(Permission.objects.all())
        cls.inactivo = User.objects.create_user("inactivo_prueba", is_active=False)
        Perfil.objects.create(usuario=cls.usuario, equipo=cls.a)
        Perfil.objects.create(usuario=cls.staff, equipo=cls.a)
        cls.ra = cls.crear_reunion(cls.a, "Contacto ficticio A", "9990000001")
        cls.rb = cls.crear_reunion(cls.b, "Contacto ficticio B", "9990000002")

    @classmethod
    def crear_reunion(cls, equipo, nombre, telefono):
        return Reunion.objects.create(
            nombre=nombre, telefono=telefono, direccion="Dirección ficticia " + nombre,
            personas=3, fecha_hora=timezone.make_aware(datetime.combine(cls.fecha, cls.h.inicio)),
            hora_fin=cls.h.fin, horario=cls.h, equipo=equipo, registrado_por=cls.admin,
        )

    def datos(self, equipo, nombre, fecha=None):
        return {"nombre": nombre, "telefono": "9990000003", "direccion": "Dirección ficticia",
                "personas": 5, "fecha": (fecha or self.fecha).isoformat(),
                "horario": self.h.pk, "equipo": equipo.pk, "notas": "Nota ficticia"}

    def rutas_admin(self):
        return [
            ("usuarios", [], "get"), ("usuarios", [], "post"),
            ("usuario_editar", [self.usuario.pk], "get"),
            ("usuario_editar", [self.usuario.pk], "post"),
            ("usuario_estado", [self.usuario.pk], "post"),
            ("equipos", [], "get"), ("equipos", [], "post"),
            ("equipo_editar", [self.a.pk], "get"), ("equipo_editar", [self.a.pk], "post"),
            ("equipo_eliminar", [self.a.pk], "post"),
            ("horarios", [], "get"), ("horarios", [], "post"),
            ("horario_editar", [self.h.pk], "get"), ("horario_editar", [self.h.pk], "post"),
            ("horario_eliminar", [self.h.pk], "post"),
            ("reporte", [], "get"), ("reporte_excel", [], "get"),
            ("eliminar", [self.rb.pk], "post"),
        ]

    def test_administradores_consultan_calendario_datos_y_exportacion_global(self):
        for cuenta in (self.admin, ):
            with self.subTest(cuenta=cuenta.username):
                self.client.force_login(cuenta)
                for vista in ("dia", "semana", "mes", "anio", "agenda"):
                    self.assertEqual(self.client.get(reverse("semana"), {
                        "dia": self.fecha.isoformat(), "vista": vista}).status_code, 200)
                lista = self.client.get(reverse("inicio"), {"dia": self.fecha.isoformat()})
                self.assertContains(lista, self.ra.nombre)
                self.assertContains(lista, self.rb.nombre)
                self.assertNotContains(lista, "no-mio")
                agrupada = self.client.get(reverse("inicio"), {"dia": self.fecha.isoformat(),
                                                               "agrupar": "equipo"})
                self.assertContains(agrupada, self.rb.nombre)
                self.assertNotContains(agrupada, "no-mio")
                for r in (self.ra, self.rb):
                    ficha = self.client.get(reverse("ver", args=[r.pk]))
                    self.assertContains(ficha, r.telefono)
                    self.assertContains(ficha, r.direccion)
                    self.assertContains(self.client.get(reverse("editar", args=[r.pk])), r.nombre)
                csv_resp = self.client.get(reverse("excel"), {"dia": self.fecha.isoformat()})
                self.assertContains(csv_resp, self.ra.telefono)
                self.assertContains(csv_resp, self.rb.telefono)
                filtrado = self.client.get(reverse("excel"), {"dia": self.fecha.isoformat(),
                                                             "equipo": self.b.pk})
                self.assertContains(filtrado, self.rb.telefono)
                self.assertNotContains(filtrado, self.ra.telefono)
                self.assertEqual(self.client.get(reverse("avisos")).status_code, 200)

    def test_administradores_registran_y_editan_en_cualquier_equipo(self):
        for i, cuenta in enumerate((self.admin, )):
            self.client.force_login(cuenta)
            for j, equipo in enumerate((self.a, self.b)):
                with self.subTest(cuenta=cuenta.username, equipo=equipo.pk):
                    datos = self.datos(equipo, f"Alta ficticia {i}-{j}",
                                       self.fecha + timedelta(days=1+i))
                    self.assertEqual(self.client.post(reverse("nuevo"), datos).status_code, 302)
                    alta = Reunion.objects.get(nombre=datos["nombre"])
                    self.assertEqual(alta.registrado_por_id, cuenta.pk)
                    self.assertEqual(alta.equipo_id, equipo.pk)
            for r in (self.ra, self.rb):
                datos = self.datos(r.equipo, f"Edición ficticia {i}-{r.pk}")
                self.assertEqual(self.client.post(reverse("editar", args=[r.pk]), datos).status_code, 302)
                r.refresh_from_db()
                self.assertEqual(r.nombre, datos["nombre"])
                self.assertEqual(r.registrado_por_id, self.admin.pk)

    def test_asesora_no_puede_reasignar_a_otro_equipo_libre(self):
        self.client.force_login(self.usuario)
        datos = self.datos(self.b, "Reasignación ficticia", self.fecha + timedelta(days=1))
        self.assertEqual(self.client.post(reverse("editar", args=[self.ra.pk]), datos).status_code, 403)
        self.ra.refresh_from_db()
        self.assertEqual(self.ra.equipo_id, self.a.pk)

    def test_administradores_cancelan_reactivan_y_cambian_estado(self):
        for cuenta in (self.admin, ):
            self.client.force_login(cuenta)
            for r in (self.ra, self.rb):
                with self.subTest(cuenta=cuenta.username, reunion=r.pk):
                    ruta = reverse("cancelar", args=[r.pk])
                    self.assertEqual(self.client.post(ruta).status_code, 302)
                    r.refresh_from_db()
                    self.assertTrue(r.cancelada)
                    self.assertEqual(self.client.post(ruta).status_code, 302)
                    r.refresh_from_db()
                    self.assertFalse(r.cancelada)
                    self.assertEqual(self.client.post(reverse("estado", args=[r.pk]),
                                                      {"estado": "confirmada"}).status_code, 302)
                    r.refresh_from_db()
                    self.assertEqual(r.estado, "confirmada")

    def test_usuario_y_staff_con_permisos_no_acceden_a_administracion(self):
        for cuenta in (self.usuario, self.staff):
            self.client.force_login(cuenta)
            for nombre, args, metodo in self.rutas_admin():
                with self.subTest(cuenta=cuenta.username, ruta=nombre, metodo=metodo):
                    resp = getattr(self.client, metodo)(reverse(nombre, args=args))
                    self.assertEqual(resp.status_code, 403)
            for ruta in (reverse("admin:index"), reverse("admin:eventos_reunion_changelist"),
                         reverse("admin:eventos_reunion_delete", args=[self.rb.pk]),
                         reverse("admin:auth_user_changelist")):
                self.assertEqual(self.client.get(ruta).status_code, 403)
                self.assertEqual(self.client.post(ruta, {"post": "yes"}).status_code, 403)
            lista = self.client.get(reverse("inicio"), {"dia": self.fecha.isoformat()})
            self.assertEqual(lista.status_code, 403)
            self.assertEqual(self.client.get(reverse("excel")).status_code, 403)
        self.assertTrue(Reunion.objects.filter(pk=self.rb.pk).exists())
        self.usuario.refresh_from_db()
        self.assertTrue(self.usuario.is_active)
        self.assertTrue(Equipo.objects.filter(pk=self.a.pk).exists())
        self.assertTrue(Horario.objects.filter(pk=self.h.pk).exists())

    def test_admin_accede_a_administracion_y_elimina(self):
        self.client.force_login(self.admin)
        for nombre, args, metodo in self.rutas_admin():
            if metodo == "get":
                self.assertEqual(self.client.get(reverse(nombre, args=args)).status_code, 200)
        self.assertEqual(self.client.get(reverse("admin:index")).status_code, 200)
        lista = self.client.get(reverse("inicio"), {"dia": self.fecha.isoformat()})
        self.assertContains(lista, reverse("eliminar", args=[self.rb.pk]))
        self.assertContains(lista, reverse("usuarios"))
        self.assertEqual(self.client.post(reverse("eliminar", args=[self.rb.pk])).status_code, 302)
        self.assertFalse(Reunion.objects.filter(pk=self.rb.pk).exists())

    def test_admin_gestiona_catalogos_y_usuarios_sin_escalamiento(self):
        self.client.force_login(self.admin)
        temp_key = secrets.token_urlsafe(24)
        self.assertEqual(self.client.post(reverse("usuarios"), {
            "username": "nuevo_permiso", "first_name": "Usuario ficticio", "equipo": self.a.pk,
            "password1": temp_key, "password2": temp_key,
            "is_staff": "on", "is_superuser": "on"}).status_code, 302)
        nuevo = User.objects.get(username="nuevo_permiso")
        self.assertFalse(nuevo.is_staff)
        self.assertFalse(nuevo.is_superuser)
        self.assertEqual(nuevo.perfil.equipo_id, self.a.pk)
        self.assertEqual(self.client.post(reverse("usuario_estado", args=[nuevo.pk])).status_code, 302)
        nuevo.refresh_from_db()
        self.assertFalse(nuevo.is_active)
        self.assertEqual(self.client.post(reverse("equipos"), {"nombre": "Equipo adicional",
                         "color": "#123456", "activo": "on"}).status_code, 302)
        self.assertTrue(Equipo.objects.filter(nombre="Equipo adicional").exists())
        self.assertEqual(self.client.post(reverse("horarios"), {"inicio": "12:00", "fin": "13:00",
                         "activo": "on"}).status_code, 302)
        self.assertTrue(Horario.objects.filter(inicio=time(12), fin=time(13)).exists())

    def test_anonimo_e_inactivo_no_acceden(self):
        rutas = [("semana", [], "get"), ("inicio", [], "get"), ("excel", [], "get"),
                 ("ver", [self.rb.pk], "get"), ("editar", [self.rb.pk], "get"),
                 ("editar", [self.rb.pk], "post"), ("nuevo", [], "post"),
                 ("cancelar", [self.rb.pk], "post"), ("estado", [self.rb.pk], "post"),
                 ("avisos", [], "get"), ("perfil", [], "get"), ("tema", [], "post")] + self.rutas_admin()
        for cuenta in (None, self.inactivo):
            self.client.logout()
            if cuenta:
                self.client.force_login(cuenta)
            for nombre, args, metodo in rutas:
                with self.subTest(cuenta=cuenta, ruta=nombre, metodo=metodo):
                    resp = getattr(self.client, metodo)(reverse(nombre, args=args))
                    self.assertIn(resp.status_code, (302, 403))
                    if resp.status_code == 302:
                        self.assertTrue(resp.url.startswith(reverse("login") + "?next="))
        self.assertTrue(Reunion.objects.filter(pk=self.rb.pk, cancelada=False).exists())

    def test_mutaciones_no_admiten_get_ni_post_sin_csrf(self):
        cliente = Client(enforce_csrf_checks=True)
        cliente.force_login(self.admin)
        for nombre, args in (("eliminar", [self.rb.pk]), ("cancelar", [self.rb.pk]),
                             ("estado", [self.rb.pk]), ("usuario_estado", [self.usuario.pk]),
                             ("equipo_eliminar", [self.a.pk]), ("horario_eliminar", [self.h.pk]),
                             ("tema", [])):
            ruta = reverse(nombre, args=args)
            self.assertEqual(cliente.get(ruta).status_code, 405)
            self.assertEqual(cliente.post(ruta).status_code, 403)
        for nombre, args in (("nuevo", []), ("editar", [self.rb.pk]), ("usuarios", []),
                             ("equipos", []), ("horarios", [])):
            self.assertEqual(cliente.post(reverse(nombre, args=args)).status_code, 403)
        self.assertTrue(Reunion.objects.filter(pk=self.rb.pk, cancelada=False).exists())
