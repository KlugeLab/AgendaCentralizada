"""Ayuda para encontrar equipos y horarios libres, y para saber cuándo todo está lleno."""

from django.utils import timezone

from .bloqueos import bloquear_agenda
from .models import Equipo, Horario, Reunion

PASO = 15  # minutos entre un tramo y otro al calcular cuándo está "lleno"


def hm(m):
    return f"{m // 60:02d}:{m % 60:02d}"


def ocupaciones(fecha, excluir_pk=None):
    """Lista de (equipo_id, minuto_inicio, minuto_fin) de las reuniones activas de ese día."""
    qs = Reunion.objects.filter(por_reagendar=False, cancelada=False, fecha_hora__date=fecha)
    if excluir_pk:
        qs = qs.exclude(pk=excluir_pk)
    res = []
    for r in qs:
        ini = timezone.localtime(r.fecha_hora)
        res.append(
            (
                r.equipo_id,
                ini.hour * 60 + ini.minute,
                r.hora_fin.hour * 60 + r.hora_fin.minute or 24 * 60,
            )
        )
    return res


def libres(ocup, equipos, ini, fin):
    """Equipos sin reunión entre ini y fin (en minutos)."""
    ocupados = {e for e, a, b in ocup if a < fin and b > ini}
    return [e for e in equipos if e.pk not in ocupados]


def minutos(t):
    return t.hour * 60 + t.minute


def horario_para_hora(hora):
    """Horario activo que empieza en esa hora (o que la contiene). Sirve al hacer clic en el calendario."""
    activos = list(Horario.objects.filter(activo=True))
    for h in activos:
        if h.inicio.hour == hora:
            return h
    return next((h for h in activos if minutos(h.inicio) <= hora * 60 < minutos(h.fin)), None)


def sugerencias(fecha, horario_ini, horario_fin, equipo, excluir_pk=None):
    """Alternativas cuando el pedido choca: otro equipo libre en el mismo horario,
    o el mismo equipo (o cualquiera) en otro horario. Devuelve una lista de dicts."""
    equipos = list(Equipo.objects.filter(activo=True))
    ocup = ocupaciones(fecha, excluir_pk)
    ahora = timezone.localtime()
    out = []
    otros = libres(ocup, equipos, horario_ini, horario_fin)
    if equipo and otros:
        out.append(
            {
                "texto": f"{otros[0].nombre} está libre de {hm(horario_ini)} a {hm(horario_fin)}",
                "horario": "",
                "equipo": otros[0].pk,
            }
        )
    for h in Horario.objects.filter(activo=True):
        ini, fin = minutos(h.inicio), minutos(h.fin)
        if (ini, fin) == (horario_ini, horario_fin):
            continue
        if fecha == ahora.date() and ini <= ahora.hour * 60 + ahora.minute:
            continue  # ese horario ya empezó
        if equipo:
            if equipo in libres(ocup, equipos, ini, fin):
                out.append(
                    {
                        "texto": f"{equipo.nombre} está libre de {h}",
                        "horario": h.pk,
                        "equipo": equipo.pk,
                    }
                )
        else:
            lib = libres(ocup, equipos, ini, fin)
            if lib:
                out.append({"texto": f"{h} ({lib[0].nombre})", "horario": h.pk, "equipo": ""})
    return out[:4]


def tramos_llenos(reuniones, total_equipos, desde, hasta):
    """Tramos (minuto_inicio, minuto_fin) en que todos los equipos están ocupados."""
    tramos, abierto = [], None
    for t in range(desde, hasta, PASO):
        ocupados = {r.equipo_id for r in reuniones if r.m_ini <= t < r.m_fin}
        lleno = total_equipos > 0 and len(ocupados) >= total_equipos
        if lleno and abierto is None:
            abierto = t
        if not lleno and abierto is not None:
            tramos.append((abierto, t))
            abierto = None
    if abierto is not None:
        tramos.append((abierto, hasta))
    return tramos


def hora_completa(inicio, fin):
    return (not any((inicio.minute, inicio.second, inicio.microsecond,
                     fin.minute, fin.second, fin.microsecond))
            and fin.hour == inicio.hour + 1)


def cambiar_estado(ids, activo):
    """Valida toda la selección antes de actualizar y conserva las reservas."""
    from django.core.exceptions import ValidationError
    from django.db import transaction
    if (not isinstance(ids, list) or not ids or not isinstance(activo, bool)
            or any(type(i) is not int or not 0 < i < 2**63 for i in ids)):
        raise ValidationError("Selecciona horarios válidos.")
    with transaction.atomic():
        bloquear_agenda()
        filas = Horario.objects.filter(pk__in=ids)
        elegidos = list(filas.select_for_update().order_by("pk"))
        if len(elegidos) != len(set(ids)):
            raise ValidationError("Un horario ya no existe. Actualiza la lista.")
        if activo and not all(hora_completa(h.inicio, h.fin) for h in elegidos):
            raise ValidationError("Solo se activan horarios de una hora en punto. Edita primero los anteriores.")
        filas.update(activo=activo)
