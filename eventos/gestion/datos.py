"""Normalización local. Las propuestas no sustituyen un documento de identidad."""

import re
import unicodedata
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation

from django.utils import timezone

from ..models import Seccion


def normalizar(valor):
    texto = unicodedata.normalize("NFD", str(valor or "").upper())
    return " ".join("".join(x for x in texto if not unicodedata.combining(x)).split())


def buscar_seccion(municipio, numero):
    if not numero or not municipio:
        return None
    return (
        Seccion.objects.select_related("equipo")
        .filter(municipio=normalizar(municipio), numero=numero)
        .first()
    )


def entero(valor):
    try:
        n = Decimal(str(valor).strip())
        if n.is_finite() and 0 < n <= 9999999999999 and n == int(n):
            return str(int(n))
    except (InvalidOperation, ValueError, OverflowError):
        pass
    return ""


def telefono(valor):
    limpio = re.sub(r"[\s()\-]", "", str(valor or ""))
    if re.fullmatch(r"\+?52\d{10}", limpio):
        limpio = limpio[-10:]
    return limpio if re.fullmatch(r"[0-9]{10}", limpio) else ""


def fecha(valor, sistema1904=False):
    texto = str(valor or "").strip()
    if not texto:
        return None
    for formato in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d %H:%M:%S"):
        try:
            valor_fecha = datetime.strptime(texto, formato).date()
            break
        except ValueError:
            continue
    else:
        dias = int(entero(texto) or 0)
        if not 3000 <= dias <= 90000:
            return None
        base = date(1904, 1, 1) if sistema1904 else date(1899, 12, 30)
        valor_fecha = base + timedelta(days=dias)
    if date(1900, 1, 1) <= valor_fecha <= timezone.localdate():
        return valor_fecha
    return None


def separar(completo):
    """Parte de nombre(s) + dos apellidos. Se conserva la cadena para revisión."""
    if "," in completo:
        apellidos, nombre = completo.split(",", 1)
        partes = apellidos.split(maxsplit=1)
        return nombre.strip(), (partes or [""])[0], partes[1] if len(partes) > 1 else ""
    partes = completo.split()
    if len(partes) < 3:
        return (partes + ["", ""])[:3]
    return " ".join(partes[:-2]), partes[-2], partes[-1]


def propuestas(contacto):
    """Solo posiciones justificables. RFC y CURP pueden diferir por reglas especiales."""

    def iniciales(valor):
        return [
            v
            for v in normalizar(valor.upper().replace("Ñ", "~"))
            .replace("~", "Ñ")
            .split()
            if v not in {"DE", "DEL", "LAS", "LA", "LOS", "Y", "DA", "VON", "VAN"}
        ]

    nombre, a, b = [
        iniciales(x) for x in (contacto.nombres, contacto.paterno, contacto.materno)
    ]
    if len(nombre) > 1 and nombre[0] in {"JOSE", "MARIA", "J.", "MA.", "MA"}:
        nombre = nombre[1:]
    apellido = a[0] if a else ""
    inicio = (apellido[:1] or "?") + next(
        (c for c in apellido[1:] if c in "AEIOU"), "?"
    )
    base = inicio + (b[0][:1] if b else "?") + (nombre[0][:1] if nombre else "?")
    if not b or len(apellido) < 3 or "Ñ" in contacto.paterno.upper():
        rfc = "????"
    else:
        rfc = base
    fecha_corta = (
        contacto.nacimiento.strftime("%y%m%d") if contacto.nacimiento else "??????"
    )

    def consonante(partes):
        if not partes:
            return "?"
        letra = next((x for x in partes[0][1:] if x in "BCDFGHJKLMNÑPQRSTVWXYZ"), "X")
        return "X" if letra == "Ñ" else letra

    internas = "".join(consonante(t) for t in (a, b, nombre))
    # No se infiere el sexo, la entidad de nacimiento ni las claves asignadas.
    curp = base.replace("Ñ", "X") + fecha_corta + "???" + internas + "??"
    return {"curp": curp, "rfc": rfc + fecha_corta + "???"}
