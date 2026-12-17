from django.apps import AppConfig


class EventosConfig(AppConfig):
    name = "eventos"

    def ready(self):
        from django.db.models.signals import post_delete

        from .gestion.archivos import retirar_archivo
        from .models import FotoCita

        post_delete.connect(
            retirar_archivo, sender=FotoCita, dispatch_uid="eventos.retirar_foto"
        )
