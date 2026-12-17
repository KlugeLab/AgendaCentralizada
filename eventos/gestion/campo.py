import uuid
from contextlib import suppress

from django.core.exceptions import PermissionDenied
from django.core.files.base import ContentFile
from django.db import transaction
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_GET

from ..models import Equipo, FotoCita
from .acceso import ADMIN, COORD, DISTRITO, pagina, permitir
from .archivos import almacen, preparar_foto
from .citas import visibles


@permitir(COORD, DISTRITO)
@require_GET
def mapa(request):
    ahora = timezone.localtime()
    reuniones = (
        visibles(request)
        .filter(
            estado="realizada",
            cancelada=False,
            por_reagendar=False,
            fecha_hora__lte=ahora,
        )
        .only(
            "id",
            "equipo_id",
            "fecha_hora",
            "titulo",
            "direccion",
            "latitud",
            "longitud",
            "personas",
            "equipo__id",
        )
    )
    equipos = Equipo.objects.all().order_by("pk")
    if request.local:
        equipos = equipos.filter(pk=request.local.pk)
    datos = {
        "teams": list(equipos.values("id", "nombre", "color", "activo")),
        "meetings": [],
        "hoy": {"today": ahora.date().isoformat(), "time": ahora.strftime("%H:%M")},
    }
    for r in reuniones.iterator():
        momento = timezone.localtime(r.fecha_hora)
        datos["meetings"].append(
            {
                "id": r.pk,
                "fecha": momento.date().isoformat(),
                "inicio": momento.strftime("%H:%M"),
                "estado": "realizada",
                "titulo": r.titulo,
                "direccion": r.direccion,
                "personas": r.personas,
                "equipo": r.equipo_id,
                "punto": [float(r.latitud), float(r.longitud)]
                if r.latitud is not None and r.longitud is not None
                else None,
            }
        )
    return pagina(request, "mapa", "Mapa de sesiones", datos=datos)


def acceso_cita(request, pk, tipo, *, bloquear=False):
    if tipo not in FotoCita.Tipo.values:
        raise Http404
    if tipo == FotoCita.Tipo.ASISTENCIA and request.rol not in (ADMIN, DISTRITO):
        raise PermissionDenied
    citas = visibles(request)
    if bloquear:
        citas = citas.select_for_update(of=("self",))
    return get_object_or_404(citas, pk=pk)


def puede_quitar(request, foto):
    return request.rol == ADMIN or foto.autor_id == request.user.pk


def listado(request, r, tipo):
    return JsonResponse(
        {
            "lista": [
                {
                    "id": str(f.pk),
                    "fecha": timezone.localtime(f.fecha).strftime("%d/%m/%Y · %H:%M"),
                    "url": reverse("gestion:foto", args=[r.pk, tipo, f.pk]),
                    "borrable": puede_quitar(request, f),
                }
                for f in r.fotografias.filter(tipo=tipo)
            ],
            "activa": not (r.cancelada or r.por_reagendar),
        }
    )


@permitir(COORD, DISTRITO)
def fotos(request, pk, tipo):
    r = acceso_cita(request, pk, tipo)
    if request.method == "GET":
        return listado(request, r, tipo)
    accion = request.POST.get("accion")
    if accion == "quitar":
        try:
            identificador = uuid.UUID(request.POST.get("foto", ""))
        except ValueError:
            raise Http404
        with transaction.atomic():
            r = acceso_cita(request, pk, tipo, bloquear=True)
            f = get_object_or_404(r.fotografias, tipo=tipo, pk=identificador)
            if not puede_quitar(request, f):
                raise PermissionDenied
            f.delete()
        return listado(request, r, tipo)
    entradas = request.FILES.getlist("archivos")
    if accion != "agregar" or not 1 <= len(entradas) <= 4:
        return JsonResponse({"error": "Elige entre una y cuatro fotos."}, status=400)
    try:
        imagenes = [preparar_foto(f) for f in entradas]
    except ValueError as exc:
        return JsonResponse({"error": str(exc)}, status=400)
    guardadas = []
    disco = almacen()
    try:
        with transaction.atomic():
            r = acceso_cita(request, pk, tipo, bloquear=True)
            if r.cancelada or r.por_reagendar:
                return JsonResponse(
                    {"error": "Esta cita ya no está programada."}, status=409
                )
            if r.fotografias.filter(tipo=tipo).count() + len(imagenes) > 10:
                return JsonResponse(
                    {"error": "Máximo de diez fotos por galería."}, status=409
                )
            for img in imagenes:
                f = FotoCita(cita=r, autor=request.user, tipo=tipo)
                nombre = f.pk.hex
                f.archivo = disco.save(f"{nombre[:2]}/{nombre}.jpg", ContentFile(img))
                guardadas.append(f.archivo)
                f.save(force_insert=True)
    except Exception as exc:
        for nombre in guardadas:
            with suppress(OSError):
                disco.delete(nombre)
        if isinstance(exc, OSError):
            return JsonResponse(
                {
                    "error": "No se pudo guardar en el servidor. Revisa espacio y permisos de la carpeta privada."
                },
                status=503,
            )
        raise
    return listado(request, r, tipo)


@permitir(COORD, DISTRITO)
@require_GET
def foto(request, pk, tipo, identificador):
    r = acceso_cita(request, pk, tipo)
    f = get_object_or_404(r.fotografias, tipo=tipo, pk=identificador)
    try:
        respuesta = FileResponse(
            almacen().open(f.archivo, "rb"),
            content_type="image/jpeg",
            filename=f"foto-{f.pk}.jpg",
        )
    except FileNotFoundError:
        raise Http404
    respuesta["Cross-Origin-Resource-Policy"] = "same-origin"
    respuesta["Content-Security-Policy"] = "default-src 'none'; sandbox"
    respuesta["X-Content-Type-Options"] = "nosniff"
    return respuesta
