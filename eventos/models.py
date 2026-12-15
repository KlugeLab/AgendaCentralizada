from datetime import time

from django.conf import settings
from django.core.validators import MinValueValidator, RegexValidator
from django.db import models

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
                condition=models.Q(activo=False) | models.Q(
                    inicio__minute=0, inicio__second=0, fin__minute=0, fin__second=0,
                    fin__hour=models.F("inicio__hour") + 1,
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
    titulo = models.CharField("Título", max_length=100, blank=True, default="")
    nombre = models.CharField("Nombre de quien llama", max_length=100)
    telefono = models.CharField(
        "Teléfono",
        max_length=20,
        validators=[
            RegexValidator(r"^[0-9]{10}$", "Escribe los 10 dígitos, sin espacios ni guiones.")
        ],
    )
    direccion = models.CharField("Dirección y referencias", max_length=250)
    personas = models.PositiveIntegerField(
        "Cuántas personas asistirán", validators=[MinValueValidator(1)]
    )
    fecha_hora = models.DateTimeField("Fecha y hora de inicio")
    horario = models.ForeignKey(Horario, null=True, blank=True, on_delete=models.SET_NULL)
    hora_fin = models.TimeField("Hora final", default=time(0, 0))
    equipo = models.ForeignKey(
        Equipo, verbose_name="Distrito",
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
    """Datos de cada persona: su color del sistema y el equipo al que pertenece."""

    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="perfil"
    )
    color = models.CharField(max_length=7, blank=True, validators=[COLOR])
    equipo = models.ForeignKey(Equipo, verbose_name="Distrito", null=True, blank=True, on_delete=models.SET_NULL)

    def __str__(self):
        return f"Perfil de {self.usuario}"
