import calendar
import math
import re
import csv
from datetime import date, datetime, timedelta
from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import Count, Q, Sum
from django.db.models.functions import TruncDate
from django.forms.models import model_to_dict
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from .bloqueos import bloquear_agenda
from .forms import (
    ClavePropiaForm,
    EquipoForm,
    HorarioForm,
    NuevoUsuarioForm,
    PerfilForm,
    ReunionForm,
    UsuarioEditarForm,
)
from . import horarios
from .models import ESTADOS, Equipo, Horario, Perfil, Reunion
from .permisos import solo_admin, usuario_activo
from .gestion.acceso import permitir, COORD

VISTAS = [
    ("dia", "Día", "D"),
    ("semana", "Semana", "W"),
    ("mes", "Mes", "M"),
    ("anio", "Año", "Y"),
    ("agenda", "Agenda", "A"),
]


def equipo_de(usuario):
    """El equipo asignado a esa persona (o None, por ejemplo el administrador)."""
    perfil = Perfil.objects.filter(usuario=usuario).select_related("equipo").first()
    return perfil.equipo if perfil else None


def filtrar(request):
    try:
        dia = date.fromisoformat(request.GET.get("dia", ""))
    except ValueError:
        dia = timezone.localdate()
    equipo = request.GET.get("distrito", request.GET.get("equipo", ""))
    reuniones = Reunion.objects.filter(
        por_reagendar=False, fecha_hora__date=dia
    ).select_related("equipo")
    if equipo.isdecimal():
        reuniones = reuniones.filter(equipo_id=equipo)
    q = request.GET.get("q", "").strip()
    if q:
        reuniones = reuniones.filter(
            Q(nombre__icontains=q)
            | Q(telefono__icontains=q)
            | Q(direccion__icontains=q)
        )
    return dia, equipo, reuniones


@usuario_activo
def semana(request):
    """Calendario con vistas Día, Semana, Mes, Año y Agenda."""
    dia, equipo, _ = filtrar(request)
    if not 2000 <= dia.year <= 2100:
        dia = timezone.localdate()
    vista = request.GET.get("vista")
    if vista not in [v[0] for v in VISTAS]:
        vista = "semana"
    mes1 = dia.replace(day=1)
    sig_mes = (mes1 + timedelta(32)).replace(day=1)
    if vista == "dia":
        ini, fin, ant, sig = dia, dia, dia - timedelta(1), dia + timedelta(1)
    elif vista == "semana":
        ini = dia - timedelta(dia.isoweekday() % 7)  # empieza en domingo
        fin = ini + timedelta(6)
        ant, sig = dia - timedelta(7), dia + timedelta(7)
    elif vista == "anio":
        ini, fin = date(dia.year, 1, 1), date(dia.year, 12, 31)
        ant, sig = date(dia.year - 1, 1, 1), date(dia.year + 1, 1, 1)
    elif vista == "agenda":
        ini, fin, ant, sig = (
            dia,
            dia + timedelta(30),
            dia - timedelta(30),
            dia + timedelta(30),
        )
    else:
        ini, fin, ant, sig = (
            mes1,
            sig_mes - timedelta(1),
            (mes1 - timedelta(1)).replace(day=1),
            sig_mes,
        )
    qs = Reunion.objects.filter(
        por_reagendar=False, cancelada=False, fecha_hora__date__range=(ini, fin)
    ).select_related("equipo")
    if equipo.isdecimal():
        qs = qs.filter(equipo_id=equipo)
    lista, por_dia = list(qs), {}
    for r in lista:
        r.local = timezone.localtime(r.fecha_hora)
        por_dia.setdefault(r.local.date(), []).append(r)
    ctx = {
        "vista": vista,
        "vistas": VISTAS,
        "dia": dia,
        "ini": ini,
        "fin": fin,
        "ant": ant,
        "sig": sig,
        "hoy": timezone.localdate(),
        "equipo": equipo,
        "equipos": Equipo.objects.all(),
        "n_equipos": Equipo.objects.filter(activo=True).count(),
        "total": len(lista),
        "personas": sum(r.personas for r in lista),
        "dias_con": list(por_dia.items()),
    }
    if vista in ("dia", "semana"):
        turnos = list(Horario.objects.filter(activo=True))
        ctx["turnos_activos"] = [
            {
                "id": h.pk,
                "inicio": h.inicio.strftime("%H:%M"),
                "fin": h.fin.strftime("%H:%M"),
            }
            for h in turnos
        ]

        def mins(t):
            return t.hour * 60 + t.minute

        for r in lista:
            r.m_ini = mins(r.local)
            r.m_fin = max(mins(r.hora_fin), r.m_ini + 30)
        h0 = min([r.m_ini // 60 for r in lista] + [h.inicio.hour for h in turnos] + [8])
        h1 = max(
            [(r.m_fin + 59) // 60 for r in lista]
            + [(horarios.minutos(h.fin) + 59) // 60 for h in turnos]
            + [20]
        )
        total_eq = Equipo.objects.filter(activo=True).count()
        if (
            equipo.isdecimal()
        ):  # "lleno" se calcula con todos los equipos, aunque filtres uno
            todas = list(
                Reunion.objects.filter(
                    por_reagendar=False,
                    cancelada=False,
                    fecha_hora__date__range=(ini, fin),
                )
            )
            todas_dia = {}
            for r in todas:
                r.local = timezone.localtime(r.fecha_hora)
                r.m_ini = mins(r.local)
                r.m_fin = max(mins(r.hora_fin), r.m_ini + 30)
                todas_dia.setdefault(r.local.date(), []).append(r)
        else:
            todas_dia = por_dia
        tope = 2 if vista == "semana" else 9  # columnas visibles lado a lado
        cols = []
        for i in range((fin - ini).days + 1):
            d = ini + timedelta(i)
            evs = sorted(por_dia.get(d, []), key=lambda r: (r.m_ini, r.m_fin))
            grupos_d, actual, fin_g = [], [], -1
            for r in evs:  # grupos de reuniones que se empalman
                if actual and r.m_ini >= fin_g:
                    grupos_d.append(actual)
                    actual, fin_g = [], -1
                actual.append(r)
                fin_g = max(fin_g, r.m_fin)
            if actual:
                grupos_d.append(actual)
            visibles = []
            for g in grupos_d:
                finales = []  # fin de cada columna
                for r in g:
                    for c, f in enumerate(finales):
                        if r.m_ini >= f:
                            finales[c] = r.m_fin
                            r.col = c
                            break
                    else:
                        finales.append(r.m_fin)
                        r.col = len(finales) - 1
                n = min(len(finales), tope)
                ocultas = [r for r in g if r.col >= n]
                for r in g:
                    if r.col < n:
                        r.estilo = (
                            f"top:calc(var(--hh)*{(r.m_ini - h0 * 60) / 60:.4f});"
                            f"height:calc(var(--hh)*{(r.m_fin - r.m_ini) / 60:.4f} - 2px);"
                            f"left:{r.col * 100 / n:.3f}%;width:calc({100 / n:.3f}% - 2px)"
                        )
                        r.corto = (r.m_fin - r.m_ini) <= 45
                        r.estrecho = vista == "semana" and n > 1
                        visibles.append(r)
                if ocultas:
                    visibles.append(
                        {
                            "mas": len(ocultas),
                            "estilo": f"top:calc(var(--hh)*{(max(r.m_fin for r in g) - h0 * 60) / 60:.4f} - 1.15rem)",
                        }
                    )
            llenos = [
                f"top:calc(var(--hh)*{(a - h0 * 60) / 60:.4f});height:calc(var(--hh)*{(b - a) / 60:.4f})"
                for a, b in horarios.tramos_llenos(
                    todas_dia.get(d, []), total_eq, h0 * 60, h1 * 60
                )
            ]
            cols.append((d, visibles, llenos))
        ctx.update(cols=cols, h0=h0, nh=h1 - h0, horas=list(range(h0, h1)))
    elif vista in ("mes", "anio"):
        cal = calendar.Calendar(firstweekday=6)  # la semana empieza en domingo
        if vista == "mes":
            ctx["semanas"] = [
                [
                    (d, por_dia.get(d, [])) if d.month == dia.month else (None, [])
                    for d in w
                ]
                for w in cal.monthdatescalendar(dia.year, dia.month)
            ]
        else:
            meses = []
            for m in range(1, 13):
                semanas = [
                    [(d, d.month == m, d in por_dia) for d in w]
                    for w in cal.monthdatescalendar(dia.year, m)
                ]
                semanas += [[(None, False, False)] * 7] * (
                    6 - len(semanas)
                )  # todos los meses con 6 filas
                meses.append((date(dia.year, m, 1), semanas))
            ctx["meses"] = meses
    return render(request, "calendario.html", ctx)


def efectividad(activas):
    """% de reuniones que se realizaron, de las que ya se cerraron (realizada o no asistió)."""
    ok = sum(1 for r in activas if r.estado == "realizada")
    cerradas = ok + sum(1 for r in activas if r.estado == "no_asistio")
    return round(100 * ok / cerradas) if cerradas else None


@usuario_activo
def inicio(request):
    """Lista de un día: estadísticas, búsqueda, agrupar por equipo, imprimir y Excel."""
    dia, equipo, reuniones = filtrar(request)
    q = request.GET.get("q", "").strip()
    agrupar = request.GET.get("agrupar") == "equipo"
    lista = list(reuniones.select_related("registrado_por"))
    activas = [r for r in lista if not r.cancelada]
    ahora = timezone.localtime()
    proxima = None
    if dia >= ahora.date():
        proxima = next(
            (
                r
                for r in activas
                if dia > ahora.date() or timezone.localtime(r.fecha_hora) >= ahora
            ),
            None,
        )
    equipos = list(Equipo.objects.all())
    grupos = []
    if agrupar:
        por_equipo = {}
        for r in lista:
            por_equipo.setdefault(r.equipo_id, []).append(r)
        grupos = [
            (
                e,
                por_equipo[e.pk],
                sum(1 for r in por_equipo[e.pk] if not r.cancelada),
                sum(r.personas for r in por_equipo[e.pk] if not r.cancelada),
            )
            for e in equipos
            if e.pk in por_equipo
        ]
    filtros = {
        k: val
        for k, val in (
            ("equipo", equipo),
            ("q", q),
            ("agrupar", "equipo" if agrupar else ""),
        )
        if val
    }
    return render(
        request,
        "inicio.html",
        {
            "canceladas": len(lista) - len(activas),
            "efectividad": efectividad(activas),
            "cerradas": sum(
                1 for r in activas if r.estado in ("realizada", "no_asistio")
            ),
            "confirmadas": sum(1 for r in activas if r.estado == "confirmada"),
            "estados": ESTADOS,
            "dia": dia,
            "hoy": timezone.localdate(),
            "equipo": equipo,
            "q": q,
            "agrupar": agrupar,
            "equipo_sel": next((e for e in equipos if str(e.pk) == equipo), None),
            "equipos": equipos,
            "n_equipos": sum(1 for e in equipos if e.activo),
            "lista": lista,
            "grupos": grupos,
            "anterior": dia - timedelta(days=1),
            "despues": dia + timedelta(days=1),
            "filtros": ("&" + urlencode(filtros)) if filtros else "",
            "excel_qs": urlencode({"dia": dia, **filtros}),
            "total": len(activas),
            "personas": sum(r.personas for r in activas),
            "ocupados": len({r.equipo_id for r in activas}),
            "proxima": proxima,
        },
    )


def volver(request, por_defecto):
    """A dónde regresar después de una acción (solo dentro de este sitio)."""
    destino = request.POST.get("next", "")
    ok = url_has_allowed_host_and_scheme(
        destino, allowed_hosts={request.get_host()}
    ) and destino.startswith("/")
    return destino if ok else por_defecto


@usuario_activo
@require_POST
def estado(request, pk):
    r = get_object_or_404(Reunion, pk=pk)
    nuevo = request.POST.get("estado")
    if nuevo in dict(ESTADOS):
        r.estado = nuevo
        r.save(update_fields=["estado"])
        messages.success(request, f"{r.nombre}: {r.get_estado_display().lower()}.")
    dia = timezone.localtime(r.fecha_hora).date()
    return redirect(volver(request, f"{reverse('inicio')}?dia={dia}"))


@usuario_activo
def avisos(request):
    """Datos para las notificaciones: las reuniones que vienen hoy."""
    ahora = timezone.localtime()
    proximas = []
    for r in Reunion.objects.filter(
        cancelada=False,
        fecha_hora__date=ahora.date(),
        estado__in=["pendiente", "confirmada"],
    ).select_related("equipo"):
        ini = timezone.localtime(r.fecha_hora)
        falta = (ini - ahora).total_seconds() / 60
        if falta >= -1:
            proximas.append(
                {
                    "id": r.pk,
                    "nombre": r.nombre,
                    "equipo": r.equipo.nombre,
                    "hora": ini.strftime("%H:%M"),
                    "en_min": max(0, math.ceil(falta)),
                    "personas": r.personas,
                }
            )
    proximas.sort(key=lambda p: (p["en_min"], p["id"]))
    return JsonResponse({"hoy": ahora.date().isoformat(), "proximas": proximas[:6]})


@usuario_activo
def ver(request, pk):
    """Ficha de solo lectura de una reunión (desde el calendario)."""
    r = get_object_or_404(
        Reunion.objects.select_related("equipo", "registrado_por"), pk=pk
    )
    r.local = timezone.localtime(r.fecha_hora)
    m = max(
        r.hora_fin.hour * 60 + r.hora_fin.minute - (r.local.hour * 60 + r.local.minute),
        0,
    )
    r.duracion = " ".join(
        p
        for p in (f"{m // 60} h" if m >= 60 else "", f"{m % 60} min" if m % 60 else "")
        if p
    )
    return render(request, "ver.html", {"r": r})


@solo_admin
@require_POST
def eliminar(request, pk):
    """Borra una reunión para siempre (solo el administrador)."""
    r = get_object_or_404(Reunion, pk=pk)
    dia = timezone.localtime(r.fecha_hora).date()
    nombre = r.nombre
    r.delete()
    messages.success(request, f"Reunión de {nombre} eliminada.")
    return redirect(volver(request, f"{reverse('inicio')}?dia={dia}"))


@usuario_activo
@require_POST
def cancelar(request, pk):
    """Cancela una reunión (sigue registrada) o la reactiva si el equipo sigue libre."""
    with transaction.atomic():
        bloquear_agenda()
        r = get_object_or_404(Reunion, pk=pk)
        dia = timezone.localtime(r.fecha_hora).date()
        if not r.cancelada:
            r.cancelada = True
            r.save(update_fields=["cancelada"])
            messages.success(
                request,
                f"Reunión de {r.nombre} cancelada. Sigue en la lista; puedes reactivarla.",
            )
        else:
            ini = horarios.minutos(timezone.localtime(r.fecha_hora).time())
            fin = horarios.minutos(r.hora_fin) or 24 * 60
            choque = any(
                equipo_id == r.equipo_id and a < fin and b > ini
                for equipo_id, a, b in horarios.ocupaciones(dia, excluir_pk=r.pk)
            )
            if choque:
                messages.error(
                    request,
                    f"No se puede reactivar: {r.equipo.nombre} ya tiene otra reunión en ese horario. Edita la reunión y elige otro distrito u horario.",
                )
            else:
                r.cancelada = False
                r.save(update_fields=["cancelada"])
                messages.success(request, f"Reunión de {r.nombre} reactivada.")
    return redirect(volver(request, f"{reverse('inicio')}?dia={dia}"))


@usuario_activo
def editar(request, pk=None):
    with transaction.atomic():
        if request.method == "POST":
            bloquear_agenda()
        reunion = get_object_or_404(Reunion, pk=pk) if pk else None
        inicial = {}
        if not reunion:
            mio = equipo_de(request.user)
            inicial["equipo"] = mio.pk if mio else None
            if request.GET.get("fecha"):
                inicial["fecha"] = request.GET["fecha"]
                hora = request.GET.get("hora", "")
                horario = (
                    horarios.horario_para_hora(int(hora)) if hora.isdecimal() else None
                )
                elegido = request.GET.get("turno", "")
                if elegido.isdecimal() and len(elegido) < 18:
                    horario = Horario.objects.filter(pk=elegido, activo=True).first()
                inicial["horario"] = horario.pk if horario else None
        ubicacion_previa = (reunion.direccion, reunion.equipo_id) if reunion else None
        form = ReunionForm(request.POST or None, instance=reunion, initial=inicial)
        if form.is_valid():
            r = form.save(commit=False)
            if not reunion:
                r.registrado_por = request.user
            elif ubicacion_previa != (r.direccion, r.equipo_id):
                r.latitud = r.longitud = None
            r.revision += 1
            r.save()
            messages.success(request, f"Reunión guardada. Va el {r.equipo.nombre}.")
            return redirect(
                f"{reverse('inicio')}?dia={timezone.localtime(r.fecha_hora).date()}"
            )
    return render(request, "evento.html", {"form": form, "reunion": reunion})


def seguro(texto):
    # evita que Excel ejecute como fórmula algo que dictó quien llamó
    return "'" + texto if texto.startswith(("=", "+", "-", "@")) else texto


@usuario_activo
def excel(request):
    dia, _, reuniones = filtrar(request)
    resp = HttpResponse(content_type="text/csv; charset=utf-8")
    resp["Content-Disposition"] = f'attachment; filename="reuniones_{dia}.csv"'
    resp.write("﻿")
    w = csv.writer(resp)
    w.writerow(
        [
            "Inicio",
            "Final",
            "Distrito",
            "Nombre",
            "Teléfono",
            "Dirección",
            "Personas",
            "Estado",
            "Notas",
        ]
    )
    for r in reuniones.filter(cancelada=False):
        w.writerow(
            [
                timezone.localtime(r.fecha_hora).strftime("%H:%M"),
                r.hora_fin.strftime("%H:%M"),
                seguro(r.equipo.nombre),
                seguro(r.nombre),
                seguro(r.telefono),
                seguro(r.direccion),
                r.personas,
                r.get_estado_display(),
                seguro(r.notas),
            ]
        )
    return resp


@permitir(COORD)
def usuarios(request):
    if request.method == "GET":
        from .gestion.vistas import cuentas

        return cuentas(request)
    if not request.user.is_superuser:
        return HttpResponse(status=403)
    form = NuevoUsuarioForm(request.POST or None)
    if form.is_valid():
        u = form.save()
        messages.success(
            request, f"Usuario {u.username} creado. Ya puede entrar con su contraseña."
        )
        return redirect("usuarios")
    return render(
        request,
        "usuarios.html",
        {
            "form": form,
            "lista": User.objects.order_by("-is_active", "username").select_related(
                "perfil__equipo"
            ),
            "equipos": Equipo.objects.filter(activo=True),
        },
    )


@solo_admin
@require_POST
def usuario_estado(request, pk):
    u = get_object_or_404(User, pk=pk)
    if u == request.user:
        messages.error(request, "No puedes desactivar tu propia cuenta.")
    else:
        u.is_active = not u.is_active
        u.save(update_fields=["is_active"])
        messages.success(
            request, f"{u.username} {'activado' if u.is_active else 'desactivado'}."
        )
    return redirect("usuarios")


@permitir(COORD)
def usuario_editar(request, pk):
    """Cambiar los datos de un usuario (nombre, usuario, equipo y, si se quiere, su contraseña)."""
    if request.method == "GET":
        from .gestion.vistas import cuenta

        return cuenta(request, pk)
    if not request.user.is_superuser:
        return HttpResponse(status=403)
    u = get_object_or_404(User, pk=pk)
    form = UsuarioEditarForm(request.POST or None, instance=u)
    if form.is_valid():
        form.save()
        if u == request.user and form.cleaned_data.get("password1"):
            update_session_auth_hash(request, u)  # no te saca de tu sesión
        messages.success(request, f"Datos de {u.username} guardados.")
        return redirect("usuarios")
    return render(request, "usuario_editar.html", {"form": form, "u": u})


@usuario_activo
def perfil(request):
    """Cada persona edita su nombre y su contraseña."""
    accion = request.POST.get("accion")
    form = PerfilForm(
        request.POST if accion == "datos" else None, instance=request.user
    )
    clave = ClavePropiaForm(request.user, request.POST if accion == "clave" else None)
    if accion == "datos" and form.is_valid():
        form.save()
        messages.success(request, "Tu perfil se actualizó.")
        return redirect("perfil")
    if accion == "clave" and clave.is_valid():
        clave.save()
        update_session_auth_hash(request, clave.user)  # no te saca de tu sesión
        messages.success(request, "Tu contraseña se cambió.")
        return redirect("perfil")
    return render(request, "perfil.html", {"form": form, "clave": clave})


@usuario_activo
@require_POST
def tema(request):
    """Guarda el color elegido por esta persona (vacío = el color original)."""
    color = request.POST.get("color", "")
    if color and not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
        return JsonResponse({"ok": False}, status=400)
    Perfil.objects.update_or_create(usuario=request.user, defaults={"color": color})
    return JsonResponse({"ok": True})


# ---------- Equipos y horarios (administración y coordinación) ----------


@transaction.atomic
def catalogo(request, Modelo, Formulario, plantilla, ruta, contexto, pk=None):
    """Lista + formulario de alta (o de edición si llega pk) para equipos y horarios."""
    if Modelo is Horario and request.method == "POST":
        bloquear_agenda()
    objeto = (
        get_object_or_404(Modelo.objects.select_for_update(), pk=pk) if pk else None
    )
    form = Formulario(request.POST or None, instance=objeto)
    if form.is_valid():
        if (
            Modelo is Horario
            and objeto
            and {"inicio", "fin"}.intersection(form.changed_data)
        ):
            Reunion.objects.filter(horario=objeto).update(horario=None)
        guardado = form.save()
        messages.success(request, f"Guardado: {guardado}.")
        return redirect(ruta)
    return render(
        request,
        plantilla,
        {"form": form, "objeto": objeto, "lista": Modelo.objects.all(), **contexto},
    )


@solo_admin
def equipos(request, pk=None):
    contexto = {"siguiente": Equipo.objects.count() + 1}
    return catalogo(
        request, Equipo, EquipoForm, "equipos.html", "equipos", contexto, pk
    )


@solo_admin
def horarios_vista(request, pk=None):
    return catalogo(request, Horario, HorarioForm, "horarios.html", "horarios", {}, pk)


@solo_admin
@require_POST
def equipo_eliminar(request, pk):
    """Borra un equipo. Si ya tiene reuniones registradas no se puede: hay que desactivarlo."""
    e = get_object_or_404(Equipo, pk=pk)
    n = Reunion.objects.filter(equipo=e).count()
    if n or e.seccion_set.exists() or e.contacto_set.exists() or e.llamada_set.exists():
        messages.error(
            request,
            f"{e.nombre} está vinculado al catálogo o tiene {n} reuniones registradas y no se puede eliminar. "
            "Edítalo y desactívalo para que ya no reciba reuniones.",
        )
    else:
        e.delete()
        messages.success(request, f"{e.nombre} eliminado.")
    return redirect("equipos")


@solo_admin
@require_POST
def horario_estado(request):
    from django.core.exceptions import ValidationError

    try:
        ids = [int(k) for k in request.POST.getlist("ids")]
        estado = {"activar": True, "desactivar": False}.get(request.POST.get("accion"))
        horarios.cambiar_estado(ids, estado)
    except (ValueError, ValidationError):
        messages.error(request, "Selecciona horarios válidos y una acción.")
    else:
        messages.success(request, "Horarios actualizados.")
    return redirect("horarios")


@solo_admin
@require_POST
@transaction.atomic
def horario_eliminar(request, pk):
    """Borra un horario. Las reuniones ya registradas conservan su hora."""
    bloquear_agenda()
    h = get_object_or_404(Horario.objects.select_for_update(), pk=pk)
    h.delete()
    messages.success(request, f"Horario {h} eliminado.")
    return redirect("horarios")


# ---------- Reporte por equipo (administración y coordinación) ----------


def datos_reporte(request):
    """Reuniones y personas por equipo entre dos fechas. Por defecto, la semana actual."""
    hoy = timezone.localdate()
    try:
        desde = date.fromisoformat(request.GET.get("desde", ""))
    except ValueError:
        desde = hoy - timedelta(hoy.isoweekday() % 7)  # domingo de esta semana
    try:
        hasta = date.fromisoformat(request.GET.get("hasta", ""))
    except ValueError:
        hasta = desde + timedelta(min(6, (date.max - desde).days))
    if hasta < desde:
        desde, hasta = hasta, desde
    equipo = request.GET.get("distrito", request.GET.get("equipo", ""))
    # Una consulta para el reporte y las series, agrupada por fecha civil en Mérida.
    base = Reunion.objects.filter(
        por_reagendar=False, cancelada=False, fecha_hora__date__range=(desde, hasta)
    )
    if equipo.isdecimal() and len(equipo) <= 19:
        base = base.filter(equipo_id=int(equipo))
    else:
        equipo = ""
    grupos = (
        base.order_by()
        .annotate(dia=TruncDate("fecha_hora"))
        .values("dia", "equipo")
        .annotate(
            n=Count("id"),
            p=Sum("personas"),
            r=Count("id", filter=Q(estado="realizada")),
        )
    )
    sumas, diario = {}, {}
    for grupo in grupos:
        totales = sumas.setdefault(grupo["equipo"], {"n": 0, "personas": 0})
        totales["n"] += grupo["n"]
        totales["personas"] += grupo["p"]
        dia = diario.setdefault(grupo["dia"].isoformat(), {"n": 0, "p": 0, "r": 0})
        for clave in dia:
            dia[clave] += grupo[clave]
    filas = []
    for e in Equipo.objects.all():
        if equipo.isdecimal() and e.pk != int(equipo):
            continue
        if not e.activo and e.pk not in sumas:
            continue
        datos = sumas.get(e.pk, {})
        filas.append(
            {
                "equipo": e,
                "reuniones": datos.get("n", 0),
                "personas": datos.get("personas", 0),
            }
        )
    mayor = max([f["reuniones"] for f in filas] + [1])
    for f in filas:
        f["pct"] = round(100 * f["reuniones"] / mayor)
    total = {
        "equipos": sum(1 for f in filas if f["reuniones"]),
        "reuniones": sum(f["reuniones"] for f in filas),
        "personas": sum(f["personas"] for f in filas),
    }
    return desde, hasta, equipo, filas, total, diario


@permitir(COORD)
def reporte(request):
    if request.rol == COORD:
        from .gestion.vistas import ejecutivo

        return ejecutivo(request)
    desde, hasta, equipo, filas, total, diario = datos_reporte(request)
    return render(
        request,
        "reporte.html",
        {
            "desde": desde,
            "hasta": hasta,
            "equipo": equipo,
            "filas": filas,
            "total": total,
            "equipos": Equipo.objects.all(),
            "graficas": {
                "desde": desde.isoformat(),
                "hasta": hasta.isoformat(),
                "diario": diario,
                "n": total["reuniones"],
                "distritos": [
                    {
                        "id": f["equipo"].pk,
                        "nombre": f["equipo"].nombre,
                        "color": f["equipo"].color,
                        "n": f["reuniones"],
                    }
                    for f in filas
                ],
            },
            "excel_qs": urlencode({"desde": desde, "hasta": hasta, "equipo": equipo}),
        },
    )


@permitir(COORD)
def reporte_excel(request):
    desde, hasta, _, filas, total, _ = datos_reporte(request)
    resp = HttpResponse(content_type="text/csv; charset=utf-8")
    resp["Content-Disposition"] = (
        f'attachment; filename="reporte_{desde}_a_{hasta}.csv"'
    )
    resp.write("\ufeff")
    w = csv.writer(resp)
    w.writerow([f"Reporte del {desde} al {hasta}"])
    w.writerow(["Distrito", "Reuniones", "Personas"])
    for f in filas:
        w.writerow([seguro(f["equipo"].nombre), f["reuniones"], f["personas"]])
    w.writerow(["Total", total["reuniones"], total["personas"]])
    return resp
