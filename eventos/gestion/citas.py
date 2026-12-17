import uuid
from copy import copy

from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from ..bloqueos import bloquear_agenda
from ..forms import ReunionForm
from ..models import CambioCita, Contacto, Equipo, Horario, Llamada, Reunion
from .acceso import ADMIN, ASESORA, COORD, DISTRITO, escritura, pagina, permitir
from .archivos import almacen
from .datos import buscar_seccion, separar, telefono
from .formularios import AsistenciaForm, ResultadoForm, UbicacionForm
from .lectura import transcribir
from .registro import cola
from .vistas import fecha_filtro, identificador


def historial(r, usuario, accion, anterior):
    CambioCita.objects.create(
        cita=r,
        usuario=usuario,
        accion=accion,
        anterior=anterior,
        nuevo=None if r.cancelada or r.por_reagendar else r.fecha_hora,
    )


def preparar_reserva(cita=None, datos=None, contacto=None, completa=False):
    inicial = {}
    if contacto:
        inicial = {
            "nombre": contacto.nombre[:100],
            "telefono": contacto.celular,
            "equipo": contacto.equipo_id,
            "direccion": cita.direccion if cita else contacto.direccion,
            "personas": cita.personas if cita else 1,
        }
    form = ReunionForm(datos, instance=copy(cita), initial=inicial)
    form.fields["equipo"].required = True
    form.fields["equipo"].empty_label = None
    if not completa or (cita and cita.contacto_id):
        eq = contacto.equipo_id if contacto else cita.equipo_id
        if (
            completa
            and cita
            and cita.por_reagendar
            and cita.contacto_id
            and cita.contacto.equipo_id
        ):
            eq = cita.contacto.equipo_id
            form.initial["equipo"] = eq
        form.fields["equipo"].queryset = Equipo.objects.filter(pk=eq, activo=True)
        form.fields["equipo"].disabled = True
        form.fields["equipo"].help_text = ""
    if not completa:
        for k in ("nombre", "telefono"):
            form.fields[k].disabled = True
    if not completa and not contacto:
        for k in ("direccion", "personas", "notas", "titulo"):
            form.fields[k].disabled = True
    if not completa or (cita and (cita.cancelada or cita.por_reagendar)):
        form.fields["horario"].queryset = Horario.objects.filter(activo=True)
        form.fields["horario"].required = True
        form.fields["horario"].empty_label = "Elige un horario"
    elif cita and timezone.localtime(cita.fecha_hora).date() < timezone.localdate():
        form.fields["fecha"].widget.attrs.pop("min", None)
    return form


@permitir(ASESORA)
@escritura
def llamar(request, pk):
    post = request.method == "POST"
    if post:
        bloquear_agenda()
        try:
            token = uuid.UUID(request.POST.get("token", ""))
        except ValueError:
            token = None
        if (
            token
            and Llamada.objects.filter(
                token=token, usuario=request.user, contacto_id=pk
            ).exists()
        ):
            messages.info(request, "La llamada ya se registró.")
            return redirect("gestion:cola")
    c = get_object_or_404(cola(request.local), pk=pk)
    anterior = (
        c.citas.filter(por_reagendar=True, cancelada=False, equipo=c.equipo)
        .order_by("pk")
        .first()
    )
    form = ResultadoForm(
        request.POST if post else None,
        initial={"token": uuid.uuid4(), "revision": c.revision},
    )
    if anterior:
        form.fields["resultado"].choices = [
            (k, "Reagendar cita" if k == "cita" else v)
            for k, v in form.fields["resultado"].choices
        ]
    reserva = preparar_reserva(
        anterior,
        request.POST if post and request.POST.get("resultado") == "cita" else None,
        c,
    )
    if post and form.is_valid():
        d = form.cleaned_data
        if (
            d["revision"] != c.revision
            or Llamada.objects.filter(token=d["token"]).exists()
        ):
            form.add_error(None, "El registro cambió. Recarga la ficha.")
        elif d["resultado"] != "cita" or reserva.is_valid():
            r = None
            resultado = d["resultado"]
            if resultado == "cita":
                r = reserva.save(commit=False)
                if r.fecha_hora < timezone.now():
                    reserva.add_error("fecha", "Elige una fecha y hora futuras.")
                    r = None
                else:
                    if anterior:
                        resultado = "reagendada"
                    else:
                        r.registrado_por = request.user
                    if anterior and anterior.direccion != r.direccion:
                        r.latitud = r.longitud = None
                    r.estado = "confirmada"
                    r.cancelada = r.por_reagendar = False
                    r.contacto = c
                    r.revision += 1
                    r.save()
                    historial(
                        r,
                        request.user,
                        "Reagendada por llamada"
                        if anterior
                        else "Agendada por llamada",
                        anterior.fecha_hora if anterior else None,
                    )
            if resultado != "cita" or r:
                if resultado == "no":
                    c.interes = "no"
                    c.permite_llamar = c.whatsapp = c.felicitaciones = False
                    c.evidencia = ""
                elif resultado == "numero":
                    c.validado = c.permite_llamar = c.whatsapp = c.felicitaciones = (
                        False
                    )
                    c.revisado_por = None
                    c.observaciones += "\nNúmero incorrecto reportado por la asesora."
                c.revision += 1
                c.save()
                registro = Llamada.objects.create(
                    contacto=c,
                    usuario=request.user,
                    equipo=c.equipo,
                    resultado=resultado,
                    cita=r,
                    inicio_agendado=r.fecha_hora if r else None,
                    nota=d["nota"],
                    token=d["token"],
                )
                messages.success(
                    request,
                    f"Llamada #{registro.pk} · {registro.get_resultado_display()}.",
                )
                return redirect("gestion:cola")
    hist = c.llamadas.filter(equipo=c.equipo).order_by("-fecha")[:8]
    return pagina(
        request,
        "llamar",
        "Registrar llamada",
        c=c,
        form=form,
        reserva=reserva,
        hist=hist,
        pendiente=bool(anterior),
    )


def visibles(request):
    qs = Reunion.objects.select_related("equipo")
    if request.local:
        qs = qs.filter(equipo=request.local)
    return qs


@permitir(DISTRITO, COORD)
def citas(request):
    hoy = timezone.localdate()
    qs = visibles(request)
    estado = request.GET.get("estado", "proximas")
    dia = fecha_filtro(request.GET.get("dia"), None)
    eq = identificador(request.GET.get("distrito"))
    if eq and not request.local:
        qs = qs.filter(equipo_id=eq)
    if dia:
        qs = qs.filter(fecha_hora__date=dia)
    if estado == "proximas":
        qs = qs.filter(
            cancelada=False, por_reagendar=False, estado__in=["confirmada", "pendiente"]
        )
        if not dia:
            qs = qs.filter(fecha_hora__date__gte=hoy)
    elif estado == "pendientes":
        qs = qs.filter(por_reagendar=True, cancelada=False)
    elif estado == "canceladas":
        qs = qs.filter(cancelada=True)
    elif estado == "validadas":
        qs = qs.filter(estado="realizada", cancelada=False, por_reagendar=False)
    return pagina(
        request,
        "citas",
        "Citas",
        filas=qs.order_by("fecha_hora", "pk"),
        estado=estado,
        equipos=Equipo.objects.filter(activo=True) if not request.local else [],
        hoy=hoy,
    )


def pendiente(r, user):
    if not r.contacto_id:
        nombres, a, b = separar(r.nombre)
        r.contacto = Contacto.objects.create(
            nombres=nombres,
            paterno=a,
            materno=b,
            celular=telefono(r.telefono),
            direccion=r.direccion,
            municipio="",
            equipo=r.equipo,
            origen=f"Cita previa #{r.pk}",
            por=user,
            original={"nombre": r.nombre},
            observaciones="Cotejar datos, sección e interés antes de llamar.",
        )
    r.por_reagendar = True
    r.estado = "pendiente"
    r.contacto.revision += 1
    r.contacto.save(update_fields=["revision"])


@permitir(DISTRITO, COORD)
@escritura
def cita(request, pk):
    if request.method == "POST":
        bloquear_agenda()
    r = get_object_or_404(visibles(request), pk=pk)
    completa = request.rol in (ADMIN, COORD)
    accion = request.POST.get("accion")
    datos = request.POST if request.method == "POST" else None
    reserva = preparar_reserva(
        r, datos if accion == "reservar" else None, completa=completa
    )
    ubicacion = UbicacionForm(datos if accion == "ubicar" else None, instance=copy(r))
    if request.method == "POST":
        antes = r.fecha_hora
        if request.POST.get("revision") != str(r.revision):
            messages.error(
                request, "La cita cambió. Vuelve a abrirla y revisa el estado actual."
            )
            return redirect("gestion:cita", pk)
        if accion == "ubicar":
            if ubicacion.is_valid():
                r = ubicacion.save(commit=False)
                texto = "Ubicación actualizada"
            else:
                texto = None
        elif accion == "reservar":
            texto = None
            if reserva.is_valid():
                nueva = reserva.save(commit=False)
                if (
                    r.cancelada or r.por_reagendar or not completa
                ) and nueva.fecha_hora < timezone.now():
                    reserva.add_error("fecha", "Selecciona un horario futuro.")
                elif (
                    not completa
                    and nueva.fecha_hora == antes
                    and not (r.por_reagendar or r.cancelada)
                ):
                    reserva.add_error("fecha", "Elige otra fecha u horario.")
                else:
                    if r.direccion != nueva.direccion or r.equipo_id != nueva.equipo_id:
                        nueva.latitud = nueva.longitud = None
                    cambio = nueva.fecha_hora != antes or r.por_reagendar or r.cancelada
                    r = nueva
                    if cambio:
                        r.estado = "confirmada"
                        r.cancelada = r.por_reagendar = False
                    texto = "Reagendada" if cambio else "Cita editada"
        elif accion == "cancelar" and not r.cancelada:
            r.cancelada = True
            r.por_reagendar = False
            texto = "Cancelada"
        elif accion == "pendiente" and not r.cancelada and not r.por_reagendar:
            pendiente(r, request.user)
            texto = "Pendiente de reagendar"
        elif accion == "validar" and not (r.cancelada or r.por_reagendar):
            r.estado = "realizada"
            texto = "Validada"
        else:
            raise PermissionDenied
        if texto:
            r.revision += 1
            r.save()
            historial(r, request.user, texto, antes)
            messages.success(request, texto + ".")
            return redirect("gestion:cita", pk)
    en_cola = r.por_reagendar and cola().filter(pk=r.contacto_id).exists()
    punto = ""
    if r.latitud is not None and r.longitud is not None:
        punto = f"{r.latitud},{r.longitud}"
    return pagina(
        request,
        "cita",
        f"Cita #{r.pk}",
        r=r,
        reserva=reserva,
        ubicacion=ubicacion,
        punto=punto,
        en_cola=en_cola,
        cambios=r.cambios.select_related("usuario").order_by("-fecha"),
    )


@permitir(DISTRITO)
def imprimir(request, pk):
    r = get_object_or_404(visibles(request), pk=pk)
    return render(request, "gestion/imprimir.html", {"r": r, "lineas": range(1, 19)})


def convertir_lineas(texto):
    if len(texto) > 25000:
        raise ValueError("Reduce la lista a 25,000 caracteres.")
    registros = []
    for i, linea in enumerate(texto.splitlines(), 1):
        if not linea.strip():
            continue
        partes = [x.strip() for x in linea.split("|")]
        if len(partes) == 1:
            nombres, a, b = separar(partes[0])
            tel = ""
        elif len(partes) in (3, 4, 5):
            nombres, a, b = partes[:3]
            tel = partes[3] if len(partes) >= 4 else ""
        else:
            raise ValueError(f"Revisa los separadores de la línea {i}.")
        if (
            not nombres
            or len(nombres) > 100
            or max(len(a), len(b)) > 80
            or (tel and not telefono(tel))
        ):
            raise ValueError(f"Revisa el nombre y el celular de la línea {i}.")
        interes = "pendiente"
        if len(partes) == 5 and partes[4]:
            interes = {"sí": "si", "si": "si", "no": "no"}.get(partes[4].lower())
            if not interes:
                raise ValueError(
                    f"Revisa el interés en la línea {i}. Usa Sí, No o deja en blanco."
                )
        registros.append(
            Contacto(
                nombres=nombres,
                paterno=a,
                materno=b,
                celular=telefono(tel),
                municipio="",
                interes=interes,
                original={"nombre": linea.strip()},
            )
        )
    if not 1 <= len(registros) <= 150:
        raise ValueError("Guarda entre 1 y 150 personas por lote.")
    return registros


@permitir(DISTRITO)
def asistencia(request, pk):
    r = get_object_or_404(
        visibles(request), pk=pk, cancelada=False, por_reagendar=False
    )
    accion = request.POST.get("accion")
    form = AsistenciaForm(request.POST if accion == "alta" else None)
    texto = request.POST.get("texto", "")
    lote = []
    try:
        if accion == "alta" and form.is_valid():
            c = form.save(commit=False)
            z = buscar_seccion(c.municipio, c.seccion)
            c.equipo = z.equipo if z else None
            lote = [c]
        elif accion == "leer":
            if request.POST.get("foto"):
                try:
                    identificador = uuid.UUID(request.POST["foto"])
                except ValueError:
                    raise ValueError("Selecciona una foto de la galería de asistencia.")
                foto = get_object_or_404(
                    r.fotografias, pk=identificador, tipo="asistencia"
                )
                try:
                    with almacen().open(foto.archivo, "rb") as archivo:
                        texto = transcribir(archivo)
                except FileNotFoundError:
                    raise ValueError(
                        "No se encontró la imagen. Comprueba la carpeta de fotos."
                    )
            else:
                texto = transcribir(request.FILES.get("escaneo"))
            messages.info(
                request,
                "Transcripción preliminar. Quita encabezados, numeración y errores antes de guardar.",
            )
        elif accion == "lista":
            if not request.POST.get("revisado"):
                raise ValueError("Confirma que revisaste todos los nombres.")
            lote = convertir_lineas(texto)
        if lote:
            with transaction.atomic():
                r = get_object_or_404(
                    visibles(request), pk=pk, cancelada=False, por_reagendar=False
                )
                for c in lote:
                    c.por = request.user
                    c.asistencia = r
                    c.origen = f"Asistencia #{pk} · " + (
                        "lista revisada" if accion == "lista" else "captura"
                    )
                    c.ingreso = timezone.localdate()
                    c.save()
            messages.success(request, f"{len(lote)} registros enviados a validación.")
            return redirect("gestion:asistencia", pk)
    except ValueError as exc:
        messages.error(request, str(exc))
    return pagina(
        request,
        "asistencia",
        "Lista de asistencia",
        r=r,
        form=form,
        texto=texto,
        registrados=r.asistentes.count(),
    )
