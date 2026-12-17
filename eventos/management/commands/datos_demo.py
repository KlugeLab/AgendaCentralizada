"""Prepara las seis cuentas de demostración y tres semanas de reuniones."""

import secrets
import uuid
from datetime import datetime, timedelta

from django.conf import settings
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from eventos.gestion.acceso import NOMBRES
from eventos.gestion.registro import preparar
from eventos.models import (
    CambioCita,
    Contacto,
    Equipo,
    Horario,
    Llamada,
    Perfil,
    Reunion,
    Seccion,
)


class Command(BaseCommand):
    help = "Genera datos de ejemplo en una agenda sin cuentas ni reuniones."

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("La demostración requiere DEBUG=1 en una instalación de prueba.")
        if User.objects.exists() or Reunion.objects.exists() or Contacto.objects.exists():
            raise CommandError(
                "Ya hay cuentas, contactos o reuniones. Se conservan los registros existentes."
            )
        distritos = list(Equipo.objects.filter(activo=True).order_by("pk"))
        horarios = list(Horario.objects.filter(activo=True).order_by("inicio"))
        if len(distritos) < 9 or len(horarios) < 2:
            raise CommandError(
                "Aplica las migraciones iniciales para crear los nueve distritos y los dos horarios."
            )

        cuentas, accesos = {}, []
        for usuario, rol, nombre in (
            ("admin01", "admin", "Administración Uno"),
            ("admin02", "admin", "Administración Dos"),
            ("validador01", "validador", "Validación de ejemplo"),
            ("asesora01", "asesora", "Asesora Uno"),
            ("distrito01", "distrito", "Responsable Uno"),
            ("coordinacion01", "coordina", "Coordinación"),
        ):
            clave = secrets.token_urlsafe(15)
            etiqueta = NOMBRES[rol]
            if rol == "admin":
                u = User.objects.create_superuser(
                    usuario, first_name=nombre, password=clave
                )
            else:
                u = User.objects.create_user(usuario, first_name=nombre, password=clave)
                distrito = distritos[0] if rol in ("asesora", "distrito") else None
                Perfil.objects.create(usuario=u, rol=rol, equipo=distrito)
                if distrito:
                    etiqueta += " / " + distrito.nombre
            cuentas[usuario] = u
            accesos.append(f"{usuario} | {etiqueta} | {clave}")
        operadores = [cuentas["admin01"], cuentas["admin02"]]

        hoy = timezone.localdate()
        inicio = hoy - timedelta(days=hoy.weekday() + 7)
        ahora = timezone.now()
        titulos = [
            "Reunión informativa",
            "Seguimiento de acuerdos",
            "Sesión de coordinación",
        ]
        reuniones = []
        for dia in range(21):
            fecha = inicio + timedelta(days=dia)
            cantidad = 0 if dia == 3 else 4 + dia % 5
            for indice in range(cantidad):
                distrito = distritos[(dia + indice) % 9]
                horario = horarios[(dia + indice) % 2]
                momento = timezone.make_aware(datetime.combine(fecha, horario.inicio))
                folio = len(reuniones) + 1
                if momento < ahora:
                    estado = "no_asistio" if folio % 11 == 0 else "realizada"
                else:
                    estado = "pendiente" if folio % 3 == 0 else "confirmada"
                reuniones.append(
                    Reunion(
                        titulo=titulos[folio % len(titulos)],
                        nombre=f"Contacto de ejemplo {folio:03d}",
                        telefono=f"000000{folio:04d}",
                        direccion=f"Sala ficticia {indice + 1}",
                        fecha_hora=momento,
                        horario=horario,
                        hora_fin=horario.fin,
                        equipo=distrito,
                        personas=4 + folio * 7 % 21,
                        estado=estado,
                        cancelada=folio % 17 == 0,
                        registrado_por=operadores[indice % len(operadores)],
                        notas="Registro de demostración.",
                    )
                )
        # Coordenadas exclusivamente ficticias, solo para los ejemplos.
        puntos_prueba = [
            (20.9963, -89.6283),
            (20.9772, -89.6581),
            (21.0097, -89.6042),
            (20.9623, -89.6087),
            (20.9461, -89.6437),
            (20.9883, -89.5971),
            (20.9574, -89.6705),
            (21.0162, -89.6413),
            (20.9436, -89.6012),
        ]
        for n, r in enumerate(reuniones, 1):
            if r.estado == "realizada" and not r.cancelada and n % 7:
                lat, lon = puntos_prueba[distritos.index(r.equipo)]
                r.latitud = round(lat + ((3 * n) % 11 - 5) * 0.0024, 6)
                r.longitud = round(lon + ((7 * n) % 11 - 5) * 0.0024, 6)
        Reunion.objects.bulk_create(reuniones)
        val = cuentas["validador01"]
        asesora = cuentas["asesora01"]
        fichas = []
        for i, nombre in enumerate(
            (
                "Alba",
                "Berta",
                "Carla",
                "Diana",
                "Elisa",
                "Felipe",
                "Gloria",
                "Hugo",
                "Inés",
                "Juan",
                "Karla",
                "Luz",
                "Marina",
                "Nora",
                "Olga",
                "Pablo",
                "Raquel",
                "Sara",
            )
        ):
            eq = distritos[0 if i < 12 else (i - 11)]
            seccion = Seccion.objects.filter(equipo=eq, municipio="MERIDA").first()
            autorizado = i not in (4, 5, 6, 10)
            c = Contacto.objects.create(
                nombres=nombre,
                paterno="Ejemplo",
                materno=f"Prueba {chr(65 + i)}",
                direccion=f"Calle ficticia {101 + i}",
                celular=f"000009{i:04d}",
                municipio="Mérida",
                seccion=seccion.numero if seccion else None,
                equipo=eq,
                interes="no" if i == 4 else "pendiente" if i in (3, 5, 7) else "si",
                validado=i not in (5, 6),
                permite_llamar=autorizado,
                whatsapp=autorizado and i % 2 == 0,
                felicitaciones=i == 2,
                evidencia="Autorización ficticia" if autorizado else "",
                revisado_por=val if i not in (5, 6) else None,
                ingreso=hoy - timedelta(days=(45 + i if i in (3, 7, 11) else i)),
                por=val,
                nacimiento=hoy.replace(year=hoy.year - 28) if i == 2 else None,
                origen="Demostración",
            )
            fichas.append(c)
        for pos, r in enumerate(
            [
                r
                for r in reuniones
                if r.equipo_id == distritos[0].pk
                and r.fecha_hora > ahora
                and not r.cancelada
            ][:2]
        ):
            c = fichas[8 + pos]
            r.contacto = c
            r.nombre = c.nombre
            r.telefono = c.celular
            r.direccion = c.direccion
            r.registrado_por = asesora
            r.save()
            l = Llamada.objects.create(
                contacto=c,
                usuario=asesora,
                equipo=c.equipo,
                resultado="cita",
                cita=r,
                inicio_agendado=r.fecha_hora,
                token=uuid.uuid4(),
            )
            Llamada.objects.filter(pk=l.pk).update(fecha=ahora - timedelta(days=pos))
        c = fichas[0]
        h = horarios[0]
        r = Reunion.objects.create(
            contacto=c,
            nombre=c.nombre,
            telefono=c.celular,
            direccion=c.direccion,
            titulo="Visita de ejemplo",
            personas=5,
            fecha_hora=timezone.make_aware(
                datetime.combine(hoy - timedelta(days=1), h.inicio)
            ),
            equipo=c.equipo,
            horario=h,
            hora_fin=h.fin,
            registrado_por=asesora,
            por_reagendar=True,
        )
        CambioCita.objects.create(
            cita=r,
            usuario=cuentas["distrito01"],
            accion="Pendiente de reagendar",
            anterior=r.fecha_hora,
        )
        for i in range(7):
            for n in range(1 + i % 4):
                c = fichas[(1, 2, 3, 7)[n]]
                l = Llamada.objects.create(
                    contacto=c,
                    usuario=asesora,
                    equipo=c.equipo,
                    resultado="sin_respuesta" if n % 2 else "despues",
                    token=uuid.uuid4(),
                )
                Llamada.objects.filter(pk=l.pk).update(
                    fecha=ahora - timedelta(days=i, minutes=n)
                )
        preparar(hoy)
        self.stdout.write("ACCESOS DE PRUEBA · AGENDA CENTRALIZADA")
        self.stdout.write("Usuario | Rol y distrito inicial | Contraseña")
        for linea in accesos:
            self.stdout.write(linea)
        self.stdout.write(
            f"\n{len(reuniones)} reuniones de calendario y una por reagendar. Periodo del {inicio:%d/%m/%Y} al {fecha:%d/%m/%Y}."
        )
        self.stdout.write(
            "Guarda las claves en privado. Utiliza estas cuentas solo en pruebas."
        )
