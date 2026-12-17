import csv
from datetime import date, timedelta
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

from defusedxml.common import DefusedXmlException
from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.models import User
from django.core import signing
from django.core.exceptions import PermissionDenied
from django.db.models import Count, F, Q
from django.db.models.functions import TruncDate
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from ..models import Contacto, Equipo, Felicitacion, Llamada, Perfil, Plantilla, Seccion
from . import importacion
from .acceso import (
    ADMIN,
    ASESORA,
    COORD,
    DISTRITO,
    LOCALES,
    NOMBRES,
    VAL,
    escritura,
    pagina,
    permitir,
)
from .datos import buscar_seccion, normalizar, propuestas
from .formularios import ContactoForm, CuentaForm, MensajeForm, SeccionForm
from .registro import cola, cumpleaneros, preparar


def identificador(v):
    return int(v) if v and v.isascii() and v.isdigit() and len(v) < 16 else None


@permitir(*Perfil.Rol.values)
def inicio(request):
    return redirect(
        "gestion:"
        + {
            VAL: "contactos",
            ASESORA: "cola",
            DISTRITO: "citas",
            COORD: "diario",
            ADMIN: "contactos",
        }[request.rol]
    )


def cuentas_visibles(request):
    qs = User.objects.select_related("perfil__equipo").order_by("username")
    if request.rol == COORD:
        qs = qs.filter(is_superuser=False, is_staff=False, perfil__rol__in=LOCALES)
    return qs


@permitir(COORD)
def cuentas(request):
    qs = cuentas_visibles(request)
    tipos = NOMBRES if request.rol == ADMIN else {k: NOMBRES[k] for k in LOCALES}
    tipo = request.GET.get("perfil")
    if tipo in tipos:
        qs = (
            qs.filter(is_superuser=True)
            if tipo == ADMIN
            else qs.filter(is_superuser=False, perfil__rol=tipo)
        )
    q = request.GET.get("q", "").strip()
    if q:
        qs = qs.filter(Q(first_name__icontains=q) | Q(username__icontains=q))
    return pagina(request, "cuentas", "Usuarios", filas=qs, tipos=tipos)


@permitir(COORD)
@escritura
def cuenta(request, pk=None):
    if not pk and request.rol != ADMIN:
        raise PermissionDenied
    obj = get_object_or_404(cuentas_visibles(request), pk=pk) if pk else User()
    form = CuentaForm(
        request.POST if request.method == "POST" else None,
        instance=obj,
        operador=request.user,
    )
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        u = form.save(commit=False)
        u.is_superuser = u.is_staff = d["rol"] == ADMIN
        if d.get("clave"):
            u.set_password(d["clave"])
        u.save()
        p, _ = Perfil.objects.get_or_create(usuario=u)
        p.rol = d["rol"] if not u.is_superuser else VAL
        p.equipo = d["equipo"] if d["rol"] in LOCALES else None
        p.save()
        if u.pk == request.user.pk and d.get("clave"):
            update_session_auth_hash(request, u)
        messages.success(request, "Se guardó la cuenta.")
        return redirect("gestion:cuentas")
    return pagina(
        request,
        "cuenta",
        "Editar usuario" if pk else "Nuevo usuario",
        form=form,
        edicion=bool(pk),
    )


def lista_contactos(request, asesoria=False):
    qs = (
        cola(request.local)
        if asesoria
        else Contacto.objects.order_by("validado", "-pk")
    ).select_related("equipo")
    q = request.GET.get("q", "").strip()
    if q:
        qs = qs.filter(
            Q(nombres__icontains=q)
            | Q(paterno__icontains=q)
            | Q(materno__icontains=q)
            | Q(celular__contains=q)
        )
    if request.GET.get("interes") in Contacto.Interes.values:
        qs = qs.filter(interes=request.GET["interes"])
    estado = request.GET.get("estado")
    if not asesoria:
        if estado in ("valido", "pendiente"):
            qs = qs.filter(validado=estado == "valido")
        if estado == "sin":
            qs = qs.filter(equipo=None)
        if estado == "discrepancia":
            qs = qs.filter(observaciones__contains="distinto del catálogo")
    if asesoria:
        from django.db.models import OuterRef, Subquery

        ultimas = Llamada.objects.filter(
            contacto_id=OuterRef("pk"), equipo_id=OuterRef("equipo_id")
        ).order_by("-fecha")
        qs = qs.annotate(ultima=Subquery(ultimas.values("fecha")[:1]))
    return pagina(
        request,
        "contactos",
        "Lista de llamadas" if asesoria else "Contactos",
        filas=qs,
        asesoria=asesoria,
        intereses=Contacto.Interes.choices,
        pendientes=qs.filter(reagendar=True).count()
        if asesoria
        else qs.filter(validado=False).count(),
    )


@permitir(VAL)
def contactos(request):
    return lista_contactos(request)


@permitir(ASESORA)
def bandeja(request):
    return lista_contactos(request, asesoria=True)


@permitir(VAL)
@escritura
def contacto(request, pk=None):
    obj = (
        get_object_or_404(Contacto, pk=pk)
        if pk
        else Contacto(por=request.user, ingreso=timezone.localdate())
    )
    form = ContactoForm(
        request.POST if request.method == "POST" else None, instance=obj
    )
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        obj.revisado_por = request.user if obj.validado else None
        obj.revision += 1
        obj.save()
        messages.success(
            request,
            "Contacto validado."
            if obj.validado
            else "Contacto guardado para revisión.",
        )
        if "seguir" in request.POST:
            proximo = (
                Contacto.objects.filter(validado=False)
                .exclude(pk=obj.pk)
                .order_by("pk")
                .first()
            )
            if proximo:
                return redirect("gestion:contacto", proximo.pk)
        return redirect("gestion:contactos")
    repetidos = (
        Contacto.objects.filter(celular=obj.celular).exclude(pk=obj.pk)
        if obj.celular
        else []
    )
    return pagina(
        request,
        "contacto",
        "Revisar contacto" if pk else "Nuevo contacto",
        form=form,
        c=obj,
        propuesta=propuestas(obj),
        repetidos=repetidos,
    )


@permitir(VAL)
def buscar(request):
    s = buscar_seccion(
        request.GET.get("municipio", ""), identificador(request.GET.get("seccion"))
    )
    return JsonResponse(
        {"distrito": s.equipo.nombre if s else "", "fuente": s.fuente if s else ""}
    )


@permitir()
@escritura
def secciones(request):
    q = request.GET.get("q", "").strip()
    zonas = Seccion.objects.select_related("equipo")
    if q:
        zonas = (
            zonas.filter(numero=identificador(q))
            if identificador(q)
            else zonas.filter(municipio__contains=normalizar(q))
        )
    form = SeccionForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        m = normalizar(d["municipio"])
        s, _ = Seccion.objects.update_or_create(
            municipio=m,
            numero=d["numero"],
            defaults={"equipo": d["equipo"], "fuente": d["fuente"]},
        )
        ids = [
            c.pk
            for c in Contacto.objects.filter(seccion=s.numero).exclude(equipo=s.equipo)
            if normalizar(c.municipio) == m
        ]
        Contacto.objects.filter(pk__in=ids).update(
            equipo=s.equipo,
            validado=False,
            revisado_por=None,
            revision=F("revision") + 1,
        )
        messages.success(
            request,
            f"Sección actualizada. {len(ids)} contactos pasan a revisión. Las citas conservan su distrito.",
        )
        return redirect("gestion:secciones")
    return pagina(request, "secciones", "Secciones electorales", filas=zonas, form=form)


@permitir(VAL)
def importar(request):
    datos = {}
    if request.method == "POST":
        archivo = request.FILES.get("archivo")
        try:
            if not archivo:
                raise ValueError("Selecciona un archivo.")
            filas, omitidas, sha = importacion.procesar(archivo)
            firma = request.POST.get("firma")
            payload = [request.user.pk, sha]
            if firma:
                if signing.loads(firma, salt="carga", max_age=900) != payload:
                    raise ValueError("El archivo cambió. Repite la vista previa.")
                nuevos = importacion.guardar(filas, request.user)
                messages.success(
                    request,
                    f"Contactos nuevos para validar · {nuevos}. Filas ya registradas · {len(filas) - nuevos}.",
                )
                return redirect("gestion:contactos")
            datos = {
                "cifras": importacion.resumen(filas, omitidas),
                "firma": signing.dumps(payload, salt="carga"),
            }
            if request.headers.get("X-Preview") == "1":
                return render(request, "gestion/previa.html", datos)
        except signing.BadSignature:
            messages.error(
                request, "La vista previa venció. Genera otra antes de importar."
            )
        except (
            BadZipFile,
            KeyError,
            IndexError,
            OSError,
            TypeError,
            AttributeError,
            ParseError,
            RuntimeError,
            csv.Error,
            DefusedXmlException,
            OverflowError,
            UnicodeError,
        ):
            messages.error(
                request,
                "No se pudo leer el archivo. Vuelve a guardarlo como Excel .xlsx o CSV.",
            )
        except ValueError as exc:
            messages.error(
                request,
                str(exc)
                if str(exc).startswith(
                    ("Usa ", "El archivo", "El Excel", "Se requiere", "Divide")
                )
                else "Archivo inválido.",
            )
    return pagina(request, "importar", "Importar contactos", **datos)


@permitir()
def cumple(request):
    hoy = timezone.localdate()
    plantilla = Plantilla.objects.get_or_create(pk=1)[0]
    form = MensajeForm(
        request.POST if request.method == "POST" else None, instance=plantilla
    )
    if request.method == "POST" and form.is_valid():
        form.save()
        n = preparar(hoy)
        for borrador in Felicitacion.objects.filter(
            fecha=hoy, contacto__in=cumpleaneros(hoy)
        ).select_related("contacto"):
            borrador.mensaje = plantilla.texto.replace(
                "{nombre}", borrador.contacto.nombres
            )
            borrador.save(update_fields=["mensaje"])
        messages.success(
            request,
            f"Plantilla actualizada. {n} borradores nuevos. No se envió ningún mensaje.",
        )
        return redirect("gestion:cumple")
    return pagina(
        request,
        "cumple",
        "Cumpleaños",
        form=form,
        hoy=hoy,
        elegibles=cumpleaneros(hoy).count(),
        total=Contacto.objects.filter(
            nacimiento__month=hoy.month, nacimiento__day=hoy.day
        ).count(),
        filas=Felicitacion.objects.filter(fecha=hoy, contacto__in=cumpleaneros(hoy))
        .select_related("contacto")
        .order_by("pk"),
    )


def fecha_filtro(valor, base):
    try:
        d = date.fromisoformat(valor)
        return d if 1901 <= d.year <= 2099 else base
    except (ValueError, TypeError):
        return base


@permitir(VAL, COORD)
def diario(request):
    hoy = timezone.localdate()
    desde = fecha_filtro(request.GET.get("desde"), hoy - timedelta(days=6))
    hasta = fecha_filtro(request.GET.get("hasta"), hoy)
    if hasta < desde or (hasta - desde).days > 365:
        messages.error(request, "Selecciona entre 1 y 366 días.")
        desde = hasta = hoy
    qs = Llamada.objects.filter(fecha__date__range=(desde, hasta))
    eq = identificador(request.GET.get("distrito"))
    agente = identificador(request.GET.get("asesora"))
    if eq:
        qs = qs.filter(equipo_id=eq)
    if agente:
        qs = qs.filter(usuario_id=agente)
    medidas = dict(
        llamadas=Count("pk"),
        nuevas=Count("pk", filter=Q(resultado="cita")),
        cambios=Count("pk", filter=Q(resultado="reagendada")),
        agendadas=Count("inicio_agendado"),
    )
    totales = qs.aggregate(**medidas)
    por_dia = {
        r["dia"]: r
        for r in qs.annotate(dia=TruncDate("fecha")).values("dia").annotate(**medidas)
    }
    dias = []
    for i in range((hasta - desde).days + 1):
        d = hasta - timedelta(days=i)
        dias.append(por_dia.get(d, dict.fromkeys(medidas, 0) | {"dia": d}))
    maximo = max([x["llamadas"] for x in dias] + [1])
    for x in dias:
        x["ancho"] = round(100 * x["llamadas"] / maximo)
        x["parte"] = round(100 * x["agendadas"] / maximo)
    detalle = (
        qs.annotate(dia=TruncDate("fecha"))
        .values("dia", "usuario__username", "equipo__nombre")
        .annotate(**medidas)
        .order_by("-dia", "usuario__username", "equipo__nombre")
    )
    if request.GET.get("csv"):
        res = HttpResponse(content_type="text/csv; charset=utf-8")
        res["Content-Disposition"] = 'attachment; filename="reporte-llamadas.csv"'
        res.write("\ufeff")
        writer = csv.writer(res)
        writer.writerow(
            [
                "Día de llamada",
                "Usuario",
                "Distrito",
                "Llamadas",
                "Citas nuevas",
                "Reagendadas",
                "Total agendado",
            ]
        )
        for x in detalle:
            writer.writerow(
                [
                    ("'" if str(v).lstrip().startswith(("=", "+", "-", "@")) else "")
                    + str(v)
                    for v in (
                        x["dia"],
                        x["usuario__username"],
                        x["equipo__nombre"],
                        *(x[k] for k in medidas),
                    )
                ]
            )
        return res
    return pagina(
        request,
        "diario",
        "Llamadas y citas por día",
        totales=totales,
        dias=dias,
        detalle=detalle,
        desde=desde,
        hasta=hasta,
        equipos=Equipo.objects.filter(
            Q(activo=True) | Q(llamada__isnull=False)
        ).distinct(),
        agentes=User.objects.filter(llamada__isnull=False)
        .distinct()
        .order_by("username"),
        filas=qs.filter(inicio_agendado__isnull=False)
        .select_related("usuario", "equipo")
        .order_by("-fecha"),
    )


@permitir(COORD)
def ejecutivo(request):
    return render(
        request, "gestion/ejecutivo.html", {"hoy": timezone.localdate().isoformat()}
    )


@permitir(VAL)
def propuesta(request):
    if request.method != "POST":
        raise PermissionDenied
    c = Contacto(
        **{k: request.POST.get(k, "")[:100] for k in ("nombres", "paterno", "materno")}
    )
    c.nacimiento = fecha_filtro(request.POST.get("nacimiento"), None)
    return JsonResponse(propuestas(c))


@permitir(*Perfil.Rol.values)
def perfil(request):
    from ..forms import ClavePropiaForm, PerfilForm

    accion = request.POST.get("accion")
    nombre = PerfilForm(
        request.POST if accion == "nombre" else None, instance=request.user
    )
    clave = ClavePropiaForm(request.user, request.POST if accion == "clave" else None)
    if accion == "clave" and clave.is_valid():
        clave.save()
        update_session_auth_hash(request, request.user)
        messages.success(request, "Contraseña actualizada.")
        return redirect("gestion:perfil")
    if accion == "nombre" and nombre.is_valid():
        nombre.save()
        messages.success(request, "Nombre actualizado.")
        return redirect("gestion:perfil")
    return pagina(request, "perfil", "Mi cuenta", nombre=nombre, clave=clave)
