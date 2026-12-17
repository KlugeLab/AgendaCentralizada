import uuid
from datetime import time

from django.conf import settings
from django.core.validators import MinValueValidator, RegexValidator
from django.db import models

from .expresiones import FinTurno

COLOR = RegexValidator(r"^#[0-9a-fA-F]{6}$", "Elige un color válido.")


class Equipo(models.Model):
    """Un equipo de trabajo. El administrador los crea y les elige color."""

    nombre = models.CharField(max_length=60, unique=True)
    color = models.CharField(max_length=7, default="#6d5bd0", validators=[COLOR])
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ["id"]
        verbose_name = "Distrito"
        verbose_name_plural = "Distritos"

    @property
    def nombre_color(self):
        from .colores import nombre_color

        return nombre_color(self.color)

    def __str__(self):
        return self.nombre


class Horario(models.Model):
    """Horario fijo en el que se pueden hacer reuniones (por ejemplo, de 17:00 a 18:00)."""

    inicio = models.TimeField("Hora de inicio")
    fin = models.TimeField("Hora final")
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ["inicio", "fin"]
        constraints = [
            models.UniqueConstraint(fields=["inicio", "fin"], name="horario_unico"),
            models.CheckConstraint(
                condition=models.Q(activo=False)
                | models.Q(
                    inicio__in=[time(hora) for hora in range(23)],
                    fin=FinTurno(models.F("inicio")),
                ),
                name="turno_activo_de_una_hora",
                violation_error_message="El turno activo debe empezar en punto y durar una hora.",
            ),
        ]

    def __str__(self):
        return f"{self.inicio:%H:%M} a {self.fin:%H:%M}"


ESTADOS = [
    ("pendiente", "Pendiente"),
    ("confirmada", "Confirmada"),
    ("realizada", "Realizada"),
    ("no_asistio", "No asistió"),
]


class Reunion(models.Model):
    contacto = models.ForeignKey(
        "Contacto",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="citas",
    )
    por_reagendar = models.BooleanField(default=False)
    latitud = models.DecimalField(max_digits=9, decimal_places=6, blank=True, null=True)
    longitud = models.DecimalField(
        max_digits=9, decimal_places=6, blank=True, null=True
    )
    revision = models.PositiveIntegerField(default=0)
    titulo = models.CharField("Título", max_length=100, blank=True, default="")
    nombre = models.CharField("Nombre de quien llama", max_length=100)
    telefono = models.CharField(
        "Teléfono",
        max_length=20,
        validators=[
            RegexValidator(
                r"^[0-9]{10}$", "Escribe los 10 dígitos, sin espacios ni guiones."
            )
        ],
    )
    direccion = models.CharField("Dirección y referencias", max_length=250)
    personas = models.PositiveIntegerField(
        "Cuántas personas asistirán", validators=[MinValueValidator(1)]
    )
    fecha_hora = models.DateTimeField("Fecha y hora de inicio")
    horario = models.ForeignKey(
        Horario, null=True, blank=True, on_delete=models.SET_NULL
    )
    hora_fin = models.TimeField("Hora final", default=time(0, 0))
    equipo = models.ForeignKey(
        Equipo,
        verbose_name="Distrito",
        on_delete=models.PROTECT,
        blank=True,
        help_text="Déjalo vacío para asignar uno libre.",
    )
    cancelada = models.BooleanField(default=False)
    estado = models.CharField(max_length=12, choices=ESTADOS, default="pendiente")
    notas = models.TextField(blank=True)
    registrado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, editable=False
    )

    class Meta:
        ordering = ["fecha_hora", "equipo"]


class Perfil(models.Model):
    class Rol(models.TextChoices):
        VALIDADOR = "validador", "Validador"
        ASESORA = "asesora", "Asesora"
        DISTRITO = "distrito", "Responsable de distrito"
        COORDINA = "coordina", "Responsable de asesora"

    rol = models.CharField(max_length=16, choices=Rol.choices, default=Rol.ASESORA)

    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="perfil"
    )
    color = models.CharField(max_length=7, blank=True, validators=[COLOR])
    equipo = models.ForeignKey(
        Equipo,
        verbose_name="Distrito",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
    )

    def __str__(self):
        return f"Perfil de {self.usuario}"


class Seccion(models.Model):
    municipio = models.CharField(max_length=90)
    numero = models.PositiveIntegerField()
    equipo = models.ForeignKey(Equipo, on_delete=models.PROTECT)
    fuente = models.CharField(max_length=250)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["municipio", "numero"], name="seccion_municipio"
            )
        ]
        ordering = ["municipio", "numero"]


class Contacto(models.Model):
    class Interes(models.TextChoices):
        SI = "si", "Sí"
        NO = "no", "No desea contacto"
        DUDA = "pendiente", "Por confirmar"

    nombres = models.CharField("Nombre(s)", max_length=100, blank=True)
    paterno = models.CharField("Primer apellido", max_length=80, blank=True)
    materno = models.CharField("Segundo apellido", max_length=80, blank=True)
    celular = models.CharField(
        "Celular de 10 dígitos", max_length=10, blank=True, db_index=True
    )
    direccion = models.CharField("Dirección", max_length=250, blank=True)
    municipio = models.CharField(max_length=90, blank=True, default="Mérida")
    seccion = models.PositiveIntegerField("Sección electoral", null=True, blank=True)
    equipo = models.ForeignKey(
        Equipo, on_delete=models.PROTECT, null=True, blank=True, verbose_name="Distrito"
    )
    nacimiento = models.DateField("Fecha de nacimiento", null=True, blank=True)
    interes = models.CharField(
        "Interés en una cita",
        choices=Interes.choices,
        default=Interes.DUDA,
        max_length=12,
    )
    permite_llamar = models.BooleanField("Autorizó llamadas para citas", default=False)
    whatsapp = models.BooleanField("Autorizó el contacto por WhatsApp", default=False)
    felicitaciones = models.BooleanField(
        "Autorizó felicitaciones de cumpleaños", default=False
    )
    evidencia = models.CharField(
        "Referencia de la autorización", max_length=200, blank=True
    )
    curp = models.CharField("CURP documentada", max_length=18, blank=True)
    rfc = models.CharField("RFC documentado", max_length=13, blank=True)
    identidad_revisada = models.BooleanField(
        "Cotejé los identificadores con sus documentos", default=False
    )
    validado = models.BooleanField("Contacto validado", default=False)
    revisado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    revision = models.PositiveIntegerField(default=0)
    origen = models.CharField(max_length=100, default="Captura")
    referencia = models.CharField(max_length=90, unique=True, null=True, blank=True)
    original = models.JSONField(default=dict, blank=True)
    observaciones = models.TextField(blank=True)
    creado = models.DateTimeField(auto_now_add=True)
    ingreso = models.DateField(
        null=True, blank=True, verbose_name="Fecha original de registro"
    )
    por = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+"
    )
    asistencia = models.ForeignKey(
        Reunion,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="asistentes",
    )

    @property
    def nombre(self):
        return " ".join(filter(None, [self.nombres, self.paterno, self.materno]))

    def __str__(self):
        return self.nombre or f"Registro {self.pk}"


class Llamada(models.Model):
    class Resultado(models.TextChoices):
        CITA = "cita", "Cita agendada"
        REAGENDADA = "reagendada", "Reagendada"
        DESPUES = "despues", "Volver a llamar"
        NO_CONTESTA = "sin_respuesta", "Sin respuesta"
        NO = "no", "No desea contacto"
        NUMERO = "numero", "Número incorrecto"

    contacto = models.ForeignKey(
        Contacto, on_delete=models.PROTECT, related_name="llamadas"
    )
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    equipo = models.ForeignKey(Equipo, on_delete=models.PROTECT)
    fecha = models.DateTimeField(auto_now_add=True, db_index=True)
    resultado = models.CharField(max_length=16, choices=Resultado.choices)
    cita = models.ForeignKey(
        Reunion, null=True, on_delete=models.SET_NULL, related_name="gestiones"
    )
    inicio_agendado = models.DateTimeField(null=True, blank=True)
    nota = models.CharField(max_length=300, blank=True)
    token = models.UUIDField(unique=True)


class CambioCita(models.Model):
    cita = models.ForeignKey(Reunion, on_delete=models.CASCADE, related_name="cambios")
    fecha = models.DateTimeField(auto_now_add=True)
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    accion = models.CharField(max_length=60)
    anterior = models.DateTimeField(null=True)
    nuevo = models.DateTimeField(null=True)


class Plantilla(models.Model):
    texto = models.CharField(
        max_length=500,
        default="¡Feliz cumpleaños, {nombre}! Que disfrutes mucho tu día.",
    )
    nombre_meta = models.CharField(
        "Plantilla aprobada en Meta", max_length=120, blank=True
    )
    idioma = models.CharField(max_length=12, default="es_MX")


class Felicitacion(models.Model):
    fecha = models.DateField()
    contacto = models.ForeignKey(Contacto, on_delete=models.PROTECT)
    mensaje = models.TextField()
    estado = models.CharField(max_length=25, default="preparada")
    respuesta = models.CharField(max_length=150, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["fecha", "contacto"], name="un_cumple_por_fecha"
            )
        ]


class FotoCita(models.Model):
    """La imagen se sirve únicamente desde una vista con control de acceso."""

    class Tipo(models.TextChoices):
        CITA = "cita", "Cita"
        ASISTENCIA = "asistencia", "Pase de asistencia"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    cita = models.ForeignKey(
        Reunion, on_delete=models.CASCADE, related_name="fotografias"
    )
    tipo = models.CharField(max_length=10, choices=Tipo.choices)
    archivo = models.CharField(max_length=100, unique=True, editable=False)
    autor = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL
    )
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-fecha",)
