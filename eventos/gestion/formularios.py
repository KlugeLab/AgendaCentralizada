import re

from django import forms
from django.contrib.auth import password_validation
from django.contrib.auth.models import User
from django.utils import timezone

from ..models import Contacto, Equipo, Llamada, Plantilla, Reunion
from .acceso import ADMIN, LOCALES, NOMBRES
from .datos import buscar_seccion, telefono


class CuentaForm(forms.ModelForm):
    rol = forms.ChoiceField(label="Tipo de usuario", choices=list(NOMBRES.items()))
    equipo = forms.ModelChoiceField(
        Equipo.objects.filter(activo=True), label="Distrito", required=False
    )
    clave = forms.CharField(
        label="Contraseña nueva",
        widget=forms.PasswordInput,
        required=False,
        strip=False,
    )
    repetir = forms.CharField(
        label="Confirmar contraseña",
        widget=forms.PasswordInput,
        required=False,
        strip=False,
    )

    class Meta:
        model = User
        fields = [
            "first_name",
            "rol",
            "equipo",
            "username",
            "clave",
            "repetir",
            "is_active",
        ]
        labels = {
            "first_name": "Nombre",
            "username": "Usuario",
            "is_active": "Cuenta activa",
        }
        help_texts = {"is_active": "", "username": ""}

    def __init__(self, *args, operador, **kwargs):
        super().__init__(*args, **kwargs)
        self.operador = operador
        self.fields["first_name"].required = True
        self.fields["equipo"].label_from_instance = lambda e: (
            f"{e.nombre} · {e.nombre_color} ({e.color.upper()})"
        )
        if not operador.is_superuser:
            self.fields["rol"].choices = [(k, NOMBRES[k]) for k in LOCALES]
            self.fields["equipo"].disabled = True
            self.fields["equipo"].help_text = "El administrador asigna el distrito."
        if self.instance.pk:
            p = getattr(self.instance, "perfil", None)
            self.initial.update(
                rol=ADMIN if self.instance.is_superuser else getattr(p, "rol", ""),
                equipo=getattr(p, "equipo_id", None),
            )
        else:
            self.fields["clave"].required = self.fields["repetir"].required = True

    def clean(self):
        d = super().clean()
        if d.get("rol") in LOCALES and not d.get("equipo"):
            self.add_error("equipo", "Este perfil necesita un distrito activo.")
        if self.instance.pk == self.operador.pk and (
            d.get("rol") != ADMIN or not d.get("is_active")
        ):
            raise forms.ValidationError("Conserva tu propio acceso de administración.")
        if d.get("clave") != d.get("repetir"):
            self.add_error("repetir", "Las contraseñas no coinciden.")
        if d.get("clave"):
            password_validation.validate_password(d["clave"], self.instance)
        return d


class ContactoForm(forms.ModelForm):
    revision = forms.IntegerField(widget=forms.HiddenInput, initial=0)
    celular = forms.CharField(
        label="Celular",
        required=False,
        max_length=24,
        widget=forms.TextInput(attrs={"inputmode": "tel"}),
    )

    class Meta:
        model = Contacto
        fields = [
            "nombres",
            "paterno",
            "materno",
            "celular",
            "direccion",
            "municipio",
            "seccion",
            "ingreso",
            "nacimiento",
            "interes",
            "permite_llamar",
            "whatsapp",
            "felicitaciones",
            "evidencia",
            "curp",
            "rfc",
            "identidad_revisada",
            "observaciones",
            "validado",
            "revision",
        ]
        widgets = {
            **{
                n: forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"})
                for n in ("nacimiento", "ingreso")
            },
            "observaciones": forms.Textarea(attrs={"rows": 3}),
        }

    def clean_celular(self):
        valor = self.cleaned_data["celular"]
        if valor and not telefono(valor):
            raise forms.ValidationError("Corrige el celular o deja el campo en blanco.")
        return telefono(valor)

    def clean(self):
        d = super().clean()
        if d.get("revision") != self.instance.revision:
            raise forms.ValidationError(
                "Otra persona actualizó la ficha. Recarga antes de continuar."
            )
        if not any(d.get(k) for k in ("nombres", "paterno", "celular")):
            self.add_error("nombres", "Proporciona un nombre o un teléfono.")
        for k in ("ingreso", "nacimiento"):
            if d.get(k) and d[k] > timezone.localdate():
                self.add_error(k, "La fecha no puede ser futura.")
        z = buscar_seccion(d.get("municipio"), d.get("seccion"))
        self.instance.equipo = z.equipo if z else None
        if d.get("validado"):
            for k in (
                "nombres",
                "paterno",
                "municipio",
                "seccion",
                "celular",
                "direccion",
            ):
                if not d.get(k):
                    self.add_error(k, "Completa el dato para validar.")
            if not z:
                self.add_error(
                    "seccion", "Confirma sección y municipio en el catálogo local."
                )
            if (
                self.instance.pk
                and self.instance.citas.filter(
                    cancelada=False,
                    por_reagendar=False,
                    estado__in=["pendiente", "confirmada"],
                )
                .exclude(equipo=self.instance.equipo)
                .exists()
            ):
                raise forms.ValidationError(
                    "La ficha tiene una cita activa en otro distrito. Revisa la cita antes de validar."
                )
        if (
            self.instance.pk
            and self.instance.celular != d.get("celular")
            and self.instance.celular
            and self.instance.evidencia
            and d.get("evidencia") == self.instance.evidencia
            and d.get("interes") != "no"
            and any(d.get(k) for k in ("whatsapp", "permite_llamar", "felicitaciones"))
        ):
            self.add_error(
                "evidencia",
                "Cambió el número. Confirma el permiso para el nuevo teléfono o desactiva las autorizaciones.",
            )
        if d.get("interes") == "no":
            d.update(
                permite_llamar=False, whatsapp=False, felicitaciones=False, evidencia=""
            )
        if d.get("felicitaciones") and not d.get("whatsapp"):
            self.add_error(
                "whatsapp", "Revisa la autorización específica para WhatsApp."
            )
        if any(
            d.get(k) for k in ("permite_llamar", "whatsapp", "felicitaciones")
        ) and not d.get("evidencia"):
            self.add_error("evidencia", "Indica la referencia de la autorización.")
        for key, pattern in (
            ("curp", r"[A-ZÑ]{4}[0-9]{6}[HMX][A-Z]{5}[0-9A-Z][0-9]"),
            ("rfc", r"[A-ZÑ&]{4}[0-9]{6}[0-9A-Z]{3}"),
        ):
            if d.get(key):
                d[key] = d[key].upper()
                if not re.fullmatch(pattern, d[key]):
                    self.add_error(
                        key,
                        "Verifica el formato del documento. Puedes dejarlo en blanco.",
                    )
                elif (
                    d.get("identidad_revisada")
                    and d.get("nacimiento")
                    and d[key][4:10] != d["nacimiento"].strftime("%y%m%d")
                ):
                    self.add_error(key, "La fecha no coincide con el nacimiento.")
        if d.get("identidad_revisada") and not (d.get("curp") or d.get("rfc")):
            self.add_error("identidad_revisada", "No hay identificadores para cotejar.")
        return d


class SeccionForm(forms.Form):
    municipio = forms.CharField(max_length=90, initial="Mérida")
    numero = forms.IntegerField(label="Sección electoral", min_value=1, max_value=99999)
    equipo = forms.ModelChoiceField(Equipo.objects.all(), label="Distrito local")
    fuente = forms.CharField(max_length=250, label="Documento de referencia y fecha")


class ResultadoForm(forms.Form):
    token = forms.UUIDField(widget=forms.HiddenInput)
    revision = forms.IntegerField(widget=forms.HiddenInput)
    resultado = forms.ChoiceField(
        choices=[(k, v) for k, v in Llamada.Resultado.choices if k != "reagendada"]
    )
    nota = forms.CharField(
        label="Nota de la llamada",
        max_length=300,
        required=False,
        widget=forms.Textarea(attrs={"rows": 2}),
    )


class UbicacionForm(forms.ModelForm):
    class Meta:
        model = Reunion
        fields = ["latitud", "longitud"]

    def clean(self):
        d = super().clean()
        for key, maximo in (("latitud", 90), ("longitud", 180)):
            if d.get(key) is None or abs(d[key]) > maximo:
                self.add_error(
                    key, "Escribe un valor entre −%d y %d." % (maximo, maximo)
                )
        return d


class AsistenciaForm(forms.ModelForm):
    class Meta:
        model = Contacto
        fields = [
            "nombres",
            "paterno",
            "materno",
            "celular",
            "municipio",
            "seccion",
            "direccion",
            "interes",
        ]

    def clean_nombres(self):
        valor = self.cleaned_data["nombres"]
        if not valor:
            raise forms.ValidationError("Escribe el nombre.")
        return valor

    def clean_celular(self):
        valor = self.cleaned_data["celular"]
        if valor and not telefono(valor):
            raise forms.ValidationError("Indica diez dígitos.")
        return telefono(valor)


class MensajeForm(forms.ModelForm):
    class Meta:
        model = Plantilla
        fields = ["texto"]
        widgets = {"texto": forms.Textarea(attrs={"rows": 3})}

    def clean_texto(self):
        t = self.cleaned_data["texto"]
        if "{" in t.replace("{nombre}", "") or "}" in t.replace("{nombre}", ""):
            raise forms.ValidationError("La única variable permitida es {nombre}.")
        return t
