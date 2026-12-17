"""Carga local opcional, sin contraseñas ni correo saliente."""
from datetime import datetime, time, timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from eventos.models import Equipo, Horario, Perfil, Reunion
from eventos.bloqueos import bloquear_agenda


class Command(BaseCommand):
    help = "Genera cuatro reuniones y cuentas de ejemplo sin acceso, solo en una agenda vacía."

    @transaction.atomic
    def handle(self, *args, **options):
        bloquear_agenda()
        if Reunion.objects.exists() or User.objects.filter(is_superuser=False).exists():
            raise CommandError("La agenda ya contiene reuniones o usuarios. No se modificó.")
        admin = User.objects.filter(is_active=True, is_superuser=True).first()
        if not admin:
            raise CommandError("Crea primero tu cuenta con createsuperuser.")
        names = ["Marina Prueba", "Bruno Ejemplo", "Nadia Muestra", "Alex Prueba"]
        for i, (name, color) in enumerate([
            ("Coordinación", "#7652df"), ("Operaciones", "#267cde"),
            ("Vinculación", "#159876"), ("Logística", "#e67d30"),
        ]):
            team, _ = Equipo.objects.get_or_create(nombre=name, defaults={"color":color})
            if not team.activo:
                raise CommandError("Se encontró un distrito de ejemplo desactivado. Carga cancelada.")
            user = User.objects.create_user(username=f"muestra.{i+1}", first_name=names[i],
                                            password=None, is_active=False)
            Perfil.objects.create(usuario=user, equipo=team)
            hora = 17 if i % 2 == 0 else 19
            slot, _ = Horario.objects.get_or_create(inicio=time(hora), fin=time(hora+1))
            if not slot.activo:
                raise CommandError("Se encontró un horario de ejemplo desactivado. Carga cancelada.")
            fecha = timezone.localdate() + timedelta(days=1)
            Reunion.objects.create(
                titulo=["Planeación","Avances","Taller","Inventario"][i],
                nombre=names[i], telefono=f"000000000{i}", equipo=team, horario=slot,
                direccion=f"Sala de prueba {i+1}", personas=i+2, registrado_por=admin,
                fecha_hora=timezone.make_aware(datetime.combine(fecha,slot.inicio)),
                hora_fin=slot.fin, estado="confirmada", notas="Ejemplo ficticio",
            )
        self.stdout.write(self.style.SUCCESS("Se crearon cuatro reuniones para mañana y cuatro usuarios sin acceso."))
