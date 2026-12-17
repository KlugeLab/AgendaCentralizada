from django.core.management.base import BaseCommand
from django.utils import timezone

from eventos.gestion.registro import preparar


class Command(BaseCommand):
    help = "Genera borradores de cumpleaños locales. No envía mensajes."

    def handle(self, *args, **options):
        n = preparar(timezone.localdate())
        self.stdout.write(f"Borradores nuevos: {n}. Envíos desactivados.")
