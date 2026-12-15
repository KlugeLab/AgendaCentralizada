"""Datos disponibles en todas las plantillas."""

from django.utils.safestring import mark_safe

from .models import Equipo


def colores_equipos(request):
    """CSS con el color que el administrador eligió para cada equipo (clases .c<id>)."""
    reglas = "".join(
        f".c{e.pk}{{background:color-mix(in srgb,{e.color} 18%,#fff);--fuerte:{e.color}}}"
        for e in Equipo.objects.all()
    )
    return {"css_equipos": mark_safe(reglas)}
