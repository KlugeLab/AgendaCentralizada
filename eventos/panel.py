"""Interfaz JSON del calendario. La sesión y CSRF se validan en Django."""
import json

from django.contrib.auth import update_session_auth_hash
from .permisos import usuario_activo, es_administrador
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from . import horarios
from .forms import EquipoForm, HorarioForm, NuevoUsuarioForm, ReunionForm, UsuarioEditarForm
from .models import Equipo, Horario, Perfil, Reunion, ESTADOS
from .views import bloquear_agenda


@never_cache
@usuario_activo
def inicio(request):
    return render(request, "panel.html")


def persona(user):
    perfil = getattr(user, "perfil", None)
    return {
        "id": user.pk, "nombre": user.first_name or user.username,
        "usuario": user.username, "activo": user.is_active,
        "equipo": perfil.equipo_id if perfil else None, "admin": user.is_superuser,
    }


def datos(user):
    # El directorio de cuentas solo se entrega al administrador.
    users = User.objects.select_related("perfil") if user.is_superuser else []
    meetings = []
    for r in Reunion.objects.order_by("fecha_hora", "pk"):
        fecha = timezone.localtime(r.fecha_hora)
        meetings.append({
            "id": r.pk, "titulo": r.titulo, "nombre": r.nombre, "telefono": r.telefono,
            "direccion": r.direccion, "personas": r.personas, "notas": r.notas,
            "equipo": r.equipo_id, "horario": r.horario_id, "fecha": fecha.date().isoformat(),
            "inicio": fecha.strftime("%H:%M"),
            "fin": r.hora_fin.strftime("%H:%M") if horarios.minutos(r.hora_fin) else "24:00",
            "estado": "cancelada" if r.cancelada else r.estado,
        })
    return JsonResponse({
        "demo": False, "admin": user.is_superuser, "me": persona(user),
        "users": [persona(u) for u in users],
        "teams": list(Equipo.objects.order_by("pk").values("id", "nombre", "color", "activo")),
        "slots": [{"id": h.pk, "inicio": h.inicio.strftime("%H:%M"),
                   "fin": h.fin.strftime("%H:%M"), "activo": h.activo} for h in Horario.objects.all()],
        "meetings": meetings,
    })


def validar(form):
    if not form.is_valid():
        raise ValidationError([str(error) for group in form.errors.values() for error in group])


def guardar_usuario(request, op, instance):
    campos = {"first_name": op.get("nombre"), "username": op.get("usuario"),
              "equipo": op.get("equipo"), "password1": op.get("password1", ""),
              "password2": op.get("password2", "")}
    form = (UsuarioEditarForm(campos, instance=instance) if instance else NuevoUsuarioForm(campos))
    validar(form)
    u = form.save()
    if not u.is_superuser and not op.get("activo", True):
        u.is_active = False
        u.save(update_fields=["is_active"])
    elif not u.is_active and not u.is_superuser:
        u.is_active = True
        u.save(update_fields=["is_active"])
    if u.pk == request.user.pk and campos["password1"]:
        update_session_auth_hash(request, u)


def guardar_reunion(request, op, instance):
    estado = op.get("estado", "pendiente")
    if estado not in dict(ESTADOS) and estado != "cancelada":
        raise ValidationError("Estado inválido.")
    if op.get("onlyStatus"):
        if not instance:
            raise ValidationError("Se requiere la reunión.")
        obj = instance
        if obj.cancelada and estado != "cancelada":
            start = timezone.localtime(obj.fecha_hora)
            a = horarios.minutos(start.time())
            b = horarios.minutos(obj.hora_fin) or 1440
            if any(eq == obj.equipo_id and ini < b and fin > a
                   for eq, ini, fin in horarios.ocupaciones(start.date(), obj.pk)):
                raise ValidationError("Ese distrito ya tiene una reunión en ese horario.")
    else:
        # La hora se obtiene del catálogo. El navegador no puede fijar su propio intervalo.
        form = ReunionForm(op, instance=instance)
        validar(form)
        obj = form.save(commit=False)
        if not instance:
            obj.registrado_por = request.user
    obj.cancelada = estado == "cancelada"
    if not obj.cancelada:
        obj.estado = estado
    obj.save()


def aplicar(request, op):
    kind = op.get("kind")
    modelos = {"users": User, "teams": Equipo, "slots": Horario, "meetings": Reunion}
    if kind != "meetings" and not es_administrador(request.user):
        return JsonResponse({"error": "Se requiere una cuenta administradora."}, status=403)
    if kind == "deleteSlot":
        bloquear_agenda()
        turno = Horario.objects.select_for_update().filter(pk=op.get("id")).first()
        if turno is None:
            raise ValidationError("El horario ya no existe.")
        # SET_NULL conserva fecha_hora, hora_fin y el resto de la reunión.
        turno.delete()
        return None
    if kind == "deleteMeeting":
        bloquear_agenda()
        eliminadas, _ = Reunion.objects.filter(pk=op.get("id")).delete()
        if not eliminadas:
            raise ValidationError("La reunión ya no existe.")
        return None
    if kind == "bulkSlots":
        horarios.cambiar_estado(op.get("ids"), op.get("activo"))
        return None
    if kind not in modelos:
        raise ValidationError("Acción desconocida.")
    if kind in ("meetings", "slots"):
        bloquear_agenda()
    pk = op.get("id")
    instance = modelos[kind].objects.select_for_update().filter(pk=pk).first() if pk else None
    if pk and not instance:
        raise ValidationError("El registro ya no existe.")
    if kind == "users":
        guardar_usuario(request, op, instance)
    elif kind == "meetings":
        guardar_reunion(request, op, instance)
    else:
        form = (EquipoForm if kind == "teams" else HorarioForm)(op, instance=instance)
        validar(form)
        if kind == "slots" and instance and {"inicio", "fin"}.intersection(form.changed_data):
            Reunion.objects.filter(horario=instance).update(horario=None)
        form.save()
    return None


@never_cache
@usuario_activo
@require_http_methods(["GET", "POST"])
def agenda(request):
    if "reporte" in request.GET and not es_administrador(request.user):
        return JsonResponse({"error":"El reporte es exclusivo del administrador."}, status=403)
    if request.method == "POST":
        if request.content_type != "application/json" or len(request.body) > 48000:
            return JsonResponse({"error": "Formato o tamaño de solicitud inválido."}, status=400)
        try:
            op = json.loads(request.body)
            if not isinstance(op, dict) or any(isinstance(v, (list, dict)) for k, v in op.items() if k != "ids"):
                raise ValidationError("Datos inválidos.")
            for key in ("id", "horario", "equipo", "personas"):
                if op.get(key) is not None and (type(op[key]) is not int or not 0 < op[key] < 2**63):
                    raise ValidationError("Revisa los identificadores y el número de asistentes.")
            for key, val in op.items():
                if key not in ("id", "horario", "equipo", "personas", "onlyStatus", "activo", "admin", "ids") and not isinstance(val, str):
                    raise ValidationError("Verifica el formato de los campos.")
            with transaction.atomic():
                result = aplicar(request, op)
                if result is not None:
                    return result
        except ValidationError as exc:
            return JsonResponse({"error": " ".join(exc.messages)}, status=400)
        except IntegrityError:
            return JsonResponse({"error": "El registro ya existe o está en uso."}, status=409)
        except (ValueError, TypeError, OverflowError):
            return JsonResponse({"error": "Datos inválidos."}, status=400)
        request.user.refresh_from_db()
    return datos(request.user)
