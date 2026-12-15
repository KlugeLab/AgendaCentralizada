"""Crea dos perfiles nuevos solo para pruebas locales. No importa claves del sitio."""
import secrets
from django.conf import settings
from django.contrib.auth.models import User
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from eventos.models import Equipo, Perfil, Reunion


class Command(BaseCommand):
    help = "Crea dos cuentas con claves aleatorias en una instalación de pruebas vacía."

    def add_arguments(self, parser):
        parser.add_argument("--con-ejemplos", action="store_true",
                            help="Carga también cuatro reuniones ficticias para mañana.")

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG or User.objects.exists() or Reunion.objects.exists():
            raise CommandError("Requiere DEBUG=1 y una base sin cuentas ni reuniones.")
        distrito = Equipo.objects.filter(activo=True).first()
        if not distrito:
            raise CommandError("Se necesita un distrito activo.")
        admin, normal = secrets.token_urlsafe(16), secrets.token_urlsafe(16)
        User.objects.create_superuser(username="admin.demo", first_name="Ana Morales", password=admin)
        if options["con_ejemplos"]:
            call_command("datos_ficticios", stdout=self.stdout)
        u = User.objects.create_user("usuario.demo", first_name="Iris Solís", password=normal)
        Perfil.objects.create(usuario=u, equipo=distrito)
        self.stdout.write("Claves nuevas solo para esta instalación local. Guárdalas de forma privada.")
        self.stdout.write("admin.demo  " + admin)
        self.stdout.write("usuario.demo  " + normal)
