from datetime import timedelta

from django.db import transaction
from django.db.models import Case, Exists, F, IntegerField, OuterRef, Q, Value, When
from django.db.models.functions import Coalesce, TruncDate
from django.utils import timezone

from ..models import Contacto, Felicitacion, Plantilla, Reunion


def autorizados():
    negativa = Contacto.objects.filter(celular=OuterRef("celular"), interes="no")
    return (
        Contacto.objects.filter(validado=True, equipo__activo=True)
        .exclude(celular="")
        .filter(~Exists(negativa))
    )


def cola(distrito=None):
    pendientes = Reunion.objects.filter(
        contacto_id=OuterRef("pk"),
        equipo_id=OuterRef("equipo_id"),
        cancelada=False,
        por_reagendar=True,
    )
    vigentes = Reunion.objects.filter(
        contacto_id=OuterRef("pk"),
        cancelada=False,
        por_reagendar=False,
        estado__in=["pendiente", "confirmada"],
    )
    contactos = (
        autorizados()
        .filter(permite_llamar=True)
        .annotate(
            reagendar=Exists(pendientes),
            fecha_orden=Coalesce("ingreso", TruncDate("creado")),
        )
    )
    if distrito:
        contactos = contactos.filter(equipo=distrito)
    previas = Reunion.objects.filter(
        contacto_id=OuterRef("pk"), cancelada=False
    ).filter(Q(estado="realizada") | Q(por_reagendar=True))
    contactos = contactos.filter(~Exists(vigentes)).filter(
        Q(reagendar=True) | ~Exists(previas)
    )
    reciente = timezone.localdate() - timedelta(days=29)
    return contactos.annotate(
        prioridad=Case(
            When(reagendar=True, then=Value(0)),
            When(interes="si", fecha_orden__gte=reciente, then=Value(1)),
            default=Value(2),
            output_field=IntegerField(),
        ),
        reciente=Case(When(prioridad=1, then=F("fecha_orden"))),
    ).order_by("prioridad", "-reciente", "fecha_orden", "pk")


def cumpleaneros(hoy):
    return autorizados().filter(
        whatsapp=True,
        felicitaciones=True,
        nacimiento__month=hoy.month,
        nacimiento__day=hoy.day,
    )


@transaction.atomic
def preparar(hoy):
    texto = Plantilla.objects.get_or_create(pk=1)[0].texto
    nuevos = 0
    for c in cumpleaneros(hoy):
        _, nuevo = Felicitacion.objects.get_or_create(
            contacto=c,
            fecha=hoy,
            defaults={"mensaje": texto.replace("{nombre}", c.nombres)},
        )
        nuevos += int(nuevo)
    return nuevos
