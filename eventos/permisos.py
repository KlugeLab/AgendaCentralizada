"""Política de acceso de Agenda Centralizada: cinco perfiles. Las rutas anteriores son de administración."""

from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


def es_administrador(usuario):
    return usuario.is_authenticated and usuario.is_active and usuario.is_superuser


def usuario_activo(vista):
    """Operaciones comunes a cualquier cuenta autenticada y activa."""

    @login_required
    @wraps(vista)
    def envoltura(request, *args, **kwargs):
        if not request.user.is_active:
            raise PermissionDenied
        return vista(request, *args, **kwargs)

    return envoltura


def solo_admin(vista):
    """Operaciones reservadas al administrador, incluso por URL directa."""

    @usuario_activo
    @wraps(vista)
    def envoltura(request, *args, **kwargs):
        if not es_administrador(request.user):
            raise PermissionDenied
        return vista(request, *args, **kwargs)

    return envoltura


class AccesoAdminDjangoMiddleware:
    """El flag is_staff o los permisos de modelo no conceden el rol Agenda.

    Django conserva su autenticación y requisitos nativos para /admin/.
    Las cuentas autenticadas sin el rol administrador reciben HTTP 403.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_view(self, request, view_func, view_args, view_kwargs):
        match = request.resolver_match
        if (
            not match
            or not request.user.is_authenticated
            or es_administrador(request.user)
        ):
            return None
        if match.namespace == "gestion":
            return None  # Las vistas exigen perfil y distrito por separado.
        if not match.namespace and (
            match.url_name in {"login", "logout", "panel", "api_agenda"}
            or match.url_name
            in {"reporte", "reporte_excel", "usuarios", "usuario_editar"}
            and request.method == "GET"
            or match.route == "sw.js"
        ):
            return None
        raise PermissionDenied
