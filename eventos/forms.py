from datetime import datetime

from django import forms
from django.contrib.auth import password_validation
from django.core.exceptions import ValidationError
from django.contrib.auth.forms import PasswordChangeForm, UserCreationForm
from django.contrib.auth.models import User
from django.db import connection
from django.db.models import Q
from django.utils import timezone
from . import horarios
from .models import Equipo, Horario, Perfil, Reunion

HORA = forms.TimeInput(attrs={"type": "time"}, format="%H:%M")
COLOR = forms.TextInput(attrs={"type": "color"})


class ReunionForm(forms.ModelForm):
    """Registrar o editar una reunión. La hora sale del horario que se elija."""

    sugerencias = []

    fecha = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"))

    field_order = [
        "titulo",
        "nombre",
        "telefono",
        "direccion",
        "personas",
        "fecha",
        "horario",
        "equipo",
        "notas",
    ]

    class Meta:
        model = Reunion
        fields = ["titulo", "nombre", "telefono", "direccion", "personas", "horario", "equipo", "notas"]
        widgets = {"notas": forms.Textarea(attrs={"rows": 2})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["fecha"].widget.attrs["min"] = timezone.localdate().isoformat()
        self._preparar_horario()
        self._preparar_equipo()
        self.fields["telefono"].widget.attrs.update(
            type="tel",
            inputmode="numeric",
            maxlength="10",
            minlength="10",
            pattern="[0-9]{10}",
            title="10 dígitos",
            oninput="this.value = this.value.replace(/[^0-9]/g, '')",
        )
        self.fields["personas"].widget.attrs.update(
            min="1",
            inputmode="numeric",
            onkeydown="if ('eE+-.'.includes(event.key)) event.preventDefault()",
        )

    def _preparar_horario(self):
        """Lista de horarios activos. Una reunión vieja sin horario conserva su hora actual."""
        r = self.instance
        campo = self.fields["horario"]
        campo.queryset = Horario.objects.filter(Q(activo=True) | Q(pk=r.horario_id))
        campo.empty_label = "Elige un horario"
        if not r.pk or r.horario_id:
            campo.required = True
        if not r.pk:
            return
        local = timezone.localtime(r.fecha_hora)
        self.initial["fecha"] = local.date()
        if not r.horario_id:
            campo.required = False
            campo.empty_label = f"Conservar {local:%H:%M} a {r.hora_fin:%H:%M}"

    def _preparar_equipo(self):
        campo = self.fields["equipo"]
        campo.queryset = Equipo.objects.filter(Q(activo=True) | Q(pk=self.instance.equipo_id))
        campo.empty_label = "Asignar uno libre"
        campo.label = "Distrito"
        campo.help_text = "Puedes elegir otro distrito disponible."

    def clean(self):
        d = super().clean()
        fecha, horario, equipo = d.get("fecha"), d.get("horario"), d.get("equipo")
        if not fecha or "horario" in self.errors:
            return d
        if horario:
            # El panel y la vista clásica validan dentro de una transacción.
            # Evita reservar tras una desactivación masiva concurrente.
            if connection.in_atomic_block:
                vigente = Horario.objects.select_for_update().filter(pk=horario.pk).first()
                if not vigente or (vigente.inicio, vigente.fin, vigente.activo) != (
                        horario.inicio, horario.fin, horario.activo):
                    self.add_error("horario", "Cambió el horario. Actualiza la agenda y vuelve a elegir.")
                    return d
            inicio, fin = horario.inicio, horario.fin
            if not horario.activo:
                original = timezone.localtime(self.instance.fecha_hora) if self.instance.pk else None
                if (not original or original.date() != fecha or original.time() != inicio or
                        self.instance.hora_fin != fin or getattr(equipo, "pk", None) != self.instance.equipo_id):
                    self.add_error("horario", "Activa el horario o selecciona uno disponible.")
                    return d
        else:  # reunión vieja: se conserva su hora
            original = timezone.localtime(self.instance.fecha_hora)
            if fecha != original.date() or getattr(equipo, "pk", None) != self.instance.equipo_id:
                self.add_error("horario", "Para reprogramar, selecciona un horario activo.")
                return d
            inicio = original.time()
            fin = self.instance.hora_fin
        nuevo = timezone.make_aware(datetime.combine(fecha, inicio))
        if (
            nuevo != self.instance.fecha_hora and nuevo < timezone.now()
        ):  # reuniones nuevas, o cambios de fecha/horario, solo hacia adelante
            ahora = timezone.localtime()
            if fecha < ahora.date():
                self.add_error("fecha", "Esa fecha ya pasó. Elige hoy o un día que sigue.")
            else:
                self.add_error(
                    "horario",
                    f"Ese horario ya empezó. Ahora son las {ahora:%H:%M}; elige uno posterior.",
                )
            return d
        self.instance.fecha_hora = nuevo
        self.instance.hora_fin = fin
        ini_m, fin_m = horarios.minutos(inicio), horarios.minutos(fin) or 24 * 60
        activos = Equipo.objects.filter(activo=True)
        ocupados = {
            e
            for e, a, b in horarios.ocupaciones(fecha, self.instance.pk)
            if a < fin_m and b > ini_m
        }
        if not equipo:
            d["equipo"] = activos.exclude(pk__in=ocupados).first()
            if not d["equipo"]:
                self.add_error(
                    "horario",
                    "No hay distritos libres en ese horario. Los %d distritos están ocupados."
                    % activos.count(),
                )
        elif equipo.pk in ocupados:
            self.add_error("equipo", "Ese distrito ya tiene una reunión en ese horario.")
        if self.errors and (not d.get("equipo") or d["equipo"].pk in ocupados):
            self.sugerencias = horarios.sugerencias(fecha, ini_m, fin_m, equipo, self.instance.pk)
        return d


class EquipoForm(forms.ModelForm):
    class Meta:
        model = Equipo
        fields = ["nombre", "color", "activo"]
        widgets = {"color": COLOR}

    def clean_nombre(self):
        value = self.cleaned_data["nombre"]
        if Equipo.objects.exclude(pk=self.instance.pk).filter(nombre__iexact=value).exists():
            raise ValidationError("Ese distrito ya existe.")
        return value
        labels = {"activo": "Activo (puede recibir reuniones)"}


class HorarioForm(forms.ModelForm):
    class Meta:
        model = Horario
        fields = ["inicio", "fin", "activo"]
        widgets = {
            "inicio": forms.TimeInput(attrs={"type":"time", "step":3600}, format="%H:%M"),
            "fin": forms.TimeInput(attrs={"type":"time", "step":3600}, format="%H:%M"),
        }
        labels = {"activo": "Activo (se puede elegir al registrar)"}

    def clean(self):
        d = super().clean()
        if d.get("inicio") and d.get("fin") and not horarios.hora_completa(d["inicio"], d["fin"]):
            self.add_error("fin", "El horario debe empezar en punto y durar exactamente una hora.")
        return d


class NuevoUsuarioForm(UserCreationForm):
    equipo = forms.ModelChoiceField(
        Equipo.objects.none(), label="Distrito", empty_label="Elige un distrito"
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ["username", "first_name"]
        labels = {"username": "Usuario para entrar", "first_name": "Nombre de la persona"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["first_name"].required = True
        if "equipo" in self.fields:
            self.fields["equipo"].label_from_instance = lambda e: f"{e.nombre} · {e.nombre_color} ({e.color.upper()})"
        self.fields["username"].help_text = "Letras, números y . @ + - _"
        self.fields["equipo"].queryset = Equipo.objects.filter(activo=True)
        self.fields["first_name"].label = "Nombre"
        self.fields["username"].label = "Usuario"
        self.fields["password1"].label = "Contraseña"
        self.fields["password2"].label = "Confirmar contraseña"
        self.fields["username"].widget.attrs.pop("autofocus", None)
        self.fields["first_name"].widget.attrs["autofocus"] = True
        self.order_fields(["first_name", "equipo", "username", "password1", "password2"])

    def save(self, commit=True):
        u = super().save(commit=False)
        # Las cuentas creadas aquí no tienen privilegios de administración.
        u.is_staff = u.is_superuser = False
        if commit:
            u.save()
            Perfil.objects.update_or_create(
                usuario=u, defaults={"equipo": self.cleaned_data["equipo"]}
            )
        return u


class UsuarioEditarForm(forms.ModelForm):
    """El administrador cambia los datos de un usuario: nombre, usuario, equipo y contraseña."""

    equipo = forms.ModelChoiceField(
        Equipo.objects.none(), label="Distrito", empty_label="Elige un distrito", required=False
    )
    password1 = forms.CharField(
        label="Nueva contraseña (opcional)",
        required=False,
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
        help_text="Déjala vacía para conservar la actual.",
    )
    password2 = forms.CharField(
        label="Repite la nueva contraseña",
        required=False,
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )

    class Meta:
        model = User
        fields = ["username", "first_name"]
        labels = {"username": "Usuario para entrar", "first_name": "Nombre de la persona"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        u = self.instance
        self.fields["first_name"].required = True
        if "equipo" in self.fields:
            self.fields["equipo"].label_from_instance = lambda e: f"{e.nombre} · {e.nombre_color} ({e.color.upper()})"
        self.fields["username"].help_text = "Letras, números y . @ + - _"
        actual = Perfil.objects.filter(usuario=u).first()
        self.fields["equipo"].queryset = Equipo.objects.filter(
            Q(activo=True) | Q(pk=actual.equipo_id if actual else None)
        )
        if actual:
            self.initial["equipo"] = actual.equipo_id
        if u.is_superuser:  # el administrador no pertenece a un equipo
            del self.fields["equipo"]
        else:
            self.fields["equipo"].required = True

    def clean(self):
        d = super().clean()
        username = d.get("username")
        if username and User.objects.exclude(pk=self.instance.pk).filter(username__iexact=username).exists():
            self.add_error("username", "Ese usuario ya existe.")
        clave, repite = d.get("password1"), d.get("password2")
        if clave or repite:
            if clave != repite:
                self.add_error("password2", "Las dos contraseñas no coinciden.")
            else:
                try:
                    password_validation.validate_password(clave, self.instance)
                except ValidationError as e:
                    self.add_error("password1", e)
        return d

    def save(self, commit=True):
        u = super().save(commit=False)
        if self.cleaned_data.get("password1"):
            u.set_password(self.cleaned_data["password1"])
        if commit:
            u.save()
            if "equipo" in self.fields:
                Perfil.objects.update_or_create(
                    usuario=u, defaults={"equipo": self.cleaned_data["equipo"]}
                )
        return u


class PerfilForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["first_name"]
        labels = {"first_name": "Nombre de la persona"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["first_name"].required = True
        if "equipo" in self.fields:
            self.fields["equipo"].label_from_instance = lambda e: f"{e.nombre} · {e.nombre_color} ({e.color.upper()})"


class ClavePropiaForm(PasswordChangeForm):
    pass
