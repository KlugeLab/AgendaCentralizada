from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from ..models import Perfil

ADMIN = "admin"
VAL, ASESORA, DISTRITO, COORD = Perfil.Rol.values
NOMBRES = dict(Perfil.Rol.choices + [(ADMIN, "Administrador")])
LOCALES = (ASESORA, DISTRITO)


def rol(user):
    if not user.is_authenticated or not user.is_active:
        return None
    if user.is_superuser:
        return ADMIN
    perfil = getattr(user, "perfil", None)
    if not perfil or perfil.rol not in Perfil.Rol.values:
        return None
    if perfil.rol in LOCALES and not (perfil.equipo_id and perfil.equipo.activo):
        return None
    return perfil.rol


def permitir(*roles):
    def decorador(vista):
        @never_cache
        @login_required
        @require_http_methods(["GET", "POST"])
        @wraps(vista)
        def autorizada(request, *args, **kwargs):
            request.rol = rol(request.user)
            if request.rol != ADMIN and request.rol not in roles:
                raise PermissionDenied
            request.local = (
                request.user.perfil.equipo if request.rol in LOCALES else None
            )
            return vista(request, *args, **kwargs)

        return autorizada

    return decorador


def pagina(request, archivo, titulo, **kw):
    if "filas" in kw:
        kw["lista"] = Paginator(kw.pop("filas"), 25).get_page(request.GET.get("p"))
        query = request.GET.copy()
        query.pop("p", None)
        kw["filtros"] = query.urlencode()
    return render(
        request,
        "gestion/" + archivo + ".html",
        {
            "titulo": titulo,
            "rol": request.rol,
            "tipo": NOMBRES[request.rol],
            "admin": request.rol == ADMIN,
            "valida": request.rol in (ADMIN, VAL),
            "coordina": request.rol in (ADMIN, COORD),
            "distrito": request.local,
            **kw,
        },
    )


def escritura(vista):
    """Abre la transacción de escritura solo al procesar un POST."""

    @wraps(vista)
    def protegida(request, *args, **kwargs):
        if request.method == "POST":
            with transaction.atomic():
                return vista(request, *args, **kwargs)
        return vista(request, *args, **kwargs)

    return protegida
