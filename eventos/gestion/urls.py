from django.urls import path

from . import campo
from . import citas as c
from . import vistas as v

app_name = "gestion"
urlpatterns = [
    path("mapa/", campo.mapa, name="mapa"),
    path("citas/<int:pk>/fotos/<str:tipo>/", campo.fotos, name="fotos"),
    path(
        "citas/<int:pk>/fotos/<str:tipo>/<uuid:identificador>/", campo.foto, name="foto"
    ),
    path("", v.inicio, name="inicio"),
    path("perfil/", v.perfil, name="perfil"),
    path("usuarios/", v.cuentas, name="cuentas"),
    path("usuarios/nuevo/", v.cuenta, name="nueva_cuenta"),
    path("usuarios/<int:pk>/", v.cuenta, name="cuenta"),
    path("contactos/", v.contactos, name="contactos"),
    path("contactos/nuevo/", v.contacto, name="nuevo"),
    path("contactos/<int:pk>/", v.contacto, name="contacto"),
    path("importar/", v.importar, name="importar"),
    path("distrito/", v.buscar, name="buscar"),
    path("propuesta/", v.propuesta, name="propuesta"),
    path("secciones/", v.secciones, name="secciones"),
    path("llamadas/", v.bandeja, name="cola"),
    path("llamadas/<int:pk>/", c.llamar, name="llamar"),
    path("citas/", c.citas, name="citas"),
    path("citas/<int:pk>/", c.cita, name="cita"),
    path("citas/<int:pk>/asistentes/", c.asistencia, name="asistencia"),
    path("citas/<int:pk>/lista/", c.imprimir, name="imprimir"),
    path("diario/", v.diario, name="diario"),
    path("ejecutivo/", v.ejecutivo, name="ejecutivo"),
    path("cumpleanos/", v.cumple, name="cumple"),
]
