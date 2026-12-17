from django.contrib import admin
from django.contrib.auth import views as auth
from django.urls import path, include
from django.views.generic import TemplateView
from eventos import views, panel

urlpatterns = [
    path("gestion/", include("eventos.gestion.urls")),
    path("admin/", admin.site.urls),
    path("", panel.inicio, name="panel"),
    path("api/agenda", panel.agenda, name="api_agenda"),
    path("clasica/", views.semana, name="semana"),
    path("dia/", views.inicio, name="inicio"),
    path("excel/", views.excel, name="excel"),
    path("nuevo/", views.editar, name="nuevo"),
    path("reunion/<int:pk>/", views.editar, name="editar"),
    path("ver/<int:pk>/", views.ver, name="ver"),
    path("reunion/<int:pk>/cancelar/", views.cancelar, name="cancelar"),
    path("reunion/<int:pk>/eliminar/", views.eliminar, name="eliminar"),
    path("reunion/<int:pk>/estado/", views.estado, name="estado"),
    path("avisos/", views.avisos, name="avisos"),
    path("perfil/", views.perfil, name="perfil"),
    path("perfil/color/", views.tema, name="tema"),
    path("usuarios/", views.usuarios, name="usuarios"),
    path("usuarios/<int:pk>/estado/", views.usuario_estado, name="usuario_estado"),
    path("usuarios/<int:pk>/", views.usuario_editar, name="usuario_editar"),
    # Compatibilidad con marcadores de la versión anterior.
    path("equipos/", views.equipos),
    path("equipos/<int:pk>/", views.equipos),
    path("equipos/<int:pk>/eliminar/", views.equipo_eliminar),
    path("distritos/", views.equipos, name="equipos"),
    path("distritos/<int:pk>/", views.equipos, name="equipo_editar"),
    path("distritos/<int:pk>/eliminar/", views.equipo_eliminar, name="equipo_eliminar"),
    path("horarios/estado/", views.horario_estado, name="horario_estado"),
    path("horarios/", views.horarios_vista, name="horarios"),
    path("horarios/<int:pk>/", views.horarios_vista, name="horario_editar"),
    path("horarios/<int:pk>/eliminar/", views.horario_eliminar, name="horario_eliminar"),
    path("reporte/", views.reporte, name="reporte"),
    path("reporte/excel/", views.reporte_excel, name="reporte_excel"),
    path("entrar/", auth.LoginView.as_view(), name="login"),
    path("salir/", auth.LogoutView.as_view(), name="logout"),
    path(
        "sw.js", TemplateView.as_view(template_name="sw.js", content_type="application/javascript")
    ),
]
