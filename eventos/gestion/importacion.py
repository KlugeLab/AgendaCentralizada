"""Lectura acotada de CSV y Open XML. Los números se leen sin aplicar estilos de Excel."""

import csv
import hashlib
import io
import json
import posixpath
import re
from zipfile import ZipFile

from defusedxml import ElementTree as XML
from django.db import transaction

from ..models import Contacto, Seccion
from .datos import entero, fecha, normalizar, separar, telefono

CABECERAS = {
    "NOMBRE COMPLETO": "nombre",
    "NOMBRE": "nombres",
    "NOMBRES": "nombres",
    "NOMBRE(S)": "nombres",
    "APELLIDO PATERNO": "paterno",
    "PRIMER APELLIDO": "paterno",
    "APELLIDO MATERNO": "materno",
    "SEGUNDO APELLIDO": "materno",
    "CELULAR (10 DIGITOS)": "celular",
    "TELEFONO": "celular",
    "CELULAR": "celular",
    "DIRECCION": "direccion",
    "SECCION ELECTORAL": "seccion",
    "SECCION": "seccion",
    "MUNICIPIO": "municipio",
    "FECHA DE NACIMIENTO": "nacimiento",
    "NACIMIENTO": "nacimiento",
    "FECHA DE REGISTRO": "ingreso",
    "REGISTRADO POR": "por",
    "DISTRITO": "distrito",
    "INTERES": "interes",
    "INTERESADO": "interes",
    "CURP": "curp",
    "RFC": "rfc",
    "NO.": "folio",
}
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"


def columna(ref):
    n = 0
    for letra in re.match("[A-Z]+", ref).group():
        n = n * 26 + ord(letra) - 64
    return n - 1


def leer_xlsx(contenido):
    with ZipFile(io.BytesIO(contenido)) as z:
        if len(z.infolist()) > 500 or sum(f.file_size for f in z.infolist()) > 40000000:
            raise ValueError("El Excel descomprimido excede el límite permitido.")
        libro = XML.fromstring(z.read("xl/workbook.xml"))
        propiedades = libro.find(NS + "workbookPr")
        fecha1904 = propiedades is not None and propiedades.get("date1904") in (
            "1",
            "true",
        )
        rutas = {
            r.get("Id"): posixpath.normpath(
                posixpath.join("xl", r.get("Target"))
            ).lstrip("/")
            for r in XML.fromstring(z.read("xl/_rels/workbook.xml.rels"))
        }
        textos = []
        if "xl/sharedStrings.xml" in z.namelist():
            textos = [
                "".join(t.text or "" for t in si.iter(NS + "t"))
                for si in XML.fromstring(z.read("xl/sharedStrings.xml"))
            ]
        for hoja in libro.iter(NS + "sheet"):
            ruta = rutas[hoja.get(REL)]
            if not ruta.startswith("xl/worksheets/"):
                continue
            with z.open(ruta) as archivo:
                for _, row in XML.iterparse(archivo, events=("end",)):
                    if row.tag != NS + "row":
                        continue
                    datos = {}
                    for celda in row.iter(NS + "c"):
                        indice = columna(celda.get("r"))
                        if indice > 79:
                            continue
                        valor = celda.findtext(NS + "v", "")
                        tipo = celda.get("t", "n")
                        if tipo == "s" and valor:
                            valor = textos[int(valor)]
                        elif tipo == "inlineStr":
                            valor = "".join(t.text or "" for t in celda.iter(NS + "t"))
                        elif tipo == "n" and valor:
                            valor = entero(valor) or valor
                        if valor.strip():
                            datos[indice] = valor.strip()[:1000]
                    if datos:
                        yield hoja.get("name"), int(row.get("r")), datos, fecha1904
                    row.clear()


def leer_csv(contenido):
    try:
        texto = contenido.decode("utf-8-sig")
    except UnicodeDecodeError:
        texto = contenido.decode("cp1252")
    try:
        delimitador = csv.Sniffer().sniff(texto[:4096], delimiters=",;\t").delimiter
    except csv.Error:
        delimitador = max(",;\t", key=texto.splitlines()[0].count)
    for i, fila in enumerate(csv.reader(io.StringIO(texto), delimiter=delimitador), 1):
        yield (
            "CSV",
            i,
            {
                j: valor.strip()[:1000]
                for j, valor in enumerate(fila[:80])
                if valor.strip()
            },
            False,
        )


def procesar(archivo):
    if archivo.size > 8000000:
        raise ValueError("El archivo debe pesar menos de 8 MB.")
    contenido = archivo.read()
    if not contenido:
        raise ValueError("El archivo está vacío.")
    extension = archivo.name.lower().split(".")[-1]
    if extension not in ("xlsx", "csv"):
        raise ValueError("Usa un archivo .xlsx o .csv.")
    lector = leer_xlsx if extension == "xlsx" else leer_csv
    zonas = {
        (z.municipio, z.numero): z.equipo
        for z in Seccion.objects.select_related("equipo")
    }
    filas = []
    encabezados = {}
    ignoradas = 0
    for hoja, numero, datos, sistema in lector(contenido):
        if not datos:
            continue
        if hoja not in encabezados:
            claves = {
                i: CABECERAS.get(normalizar(v).replace("_", " "))
                for i, v in datos.items()
            }
            if any(k in ("nombre", "nombres") for k in claves.values()):
                encabezados[hoja] = {i: k for i, k in claves.items() if k}
            continue
        raw = {k: datos.get(i, "") for i, k in encabezados[hoja].items()}
        if not any(
            raw.get(k)
            for k in ("nombre", "nombres", "paterno", "materno", "celular", "direccion")
        ):
            ignoradas += 1
            continue
        if len(filas) >= 10000:
            raise ValueError("Divide la carga en lotes de hasta 10,000 filas.")
        # La pestaña prevalece sobre cualquier marca secundaria.
        titulo = normalizar(hoja)
        interes = {"AMIGAS (NO)": "no", "AMIGAS NO": "no", "AMIGAS SI": "si"}.get(
            titulo,
            {"SI": "si", "NO": "no"}.get(normalizar(raw.get("interes")), "pendiente"),
        )
        completo = raw.get("nombre", "")
        nombres, a, b = (
            separar(completo)
            if completo
            else [raw.get(k, "") for k in ("nombres", "paterno", "materno")]
        )
        tel = telefono(raw.get("celular", ""))
        sec = entero(raw.get("seccion", ""))
        seccion = int(sec) if sec and len(sec) <= 5 else None
        municipio = raw.get("municipio", "")
        distrito = zonas.get((normalizar(municipio), seccion))
        nacimiento = fecha(raw.get("nacimiento"), sistema)
        ingreso = fecha(raw.get("ingreso"), sistema)
        problemas = []
        if not tel:
            problemas.append("Revisar celular")
        if not raw.get("direccion"):
            problemas.append("Falta dirección")
        if not distrito:
            problemas.append("Revisar sección y municipio")
        if raw.get("distrito") and distrito:
            declarado = re.sub(r"^(DISTRITO|D)\s*", "", normalizar(raw["distrito"]))
            if entero(declarado) != entero(re.sub(r"\D", "", distrito.nombre)):
                problemas.append("Distrito de origen distinto del catálogo")
        if raw.get("nacimiento") and not nacimiento:
            problemas.append("Revisar nacimiento")
        if completo:
            problemas.append("Cotejar separación del nombre")
        referencia = hashlib.sha256(
            json.dumps(
                [titulo, numero, raw], sort_keys=True, ensure_ascii=False
            ).encode()
        ).hexdigest()
        filas.append(
            Contacto(
                nombres=nombres[:100],
                paterno=a[:80],
                materno=b[:80],
                celular=tel,
                direccion=raw.get("direccion", "")[:250],
                municipio=municipio[:90],
                seccion=seccion,
                equipo=distrito,
                nacimiento=nacimiento,
                ingreso=ingreso,
                interes=interes,
                origen=f"{hoja} · fila {numero}",
                original=raw,
                referencia=referencia,
                observaciones=". ".join(problemas),
                curp=raw.get("curp", "").upper()[:18],
                rfc=raw.get("rfc", "").upper()[:13],
            )
        )
    if not filas:
        raise ValueError(
            "Se requiere al menos una fila con encabezado Nombre completo o Nombres."
        )
    return filas, ignoradas, hashlib.sha256(contenido).hexdigest()


def resumen(filas, ignoradas):
    return {
        "total": len(filas),
        "si": sum(c.interes == "si" for c in filas),
        "no": sum(c.interes == "no" for c in filas),
        "sin_distrito": sum(not c.equipo_id for c in filas),
        "diferencias": sum("distinto del catálogo" in c.observaciones for c in filas),
        "sin_telefono": sum(not c.celular for c in filas),
        "ignoradas": ignoradas,
    }


@transaction.atomic
def guardar(filas, usuario):
    existentes = set(
        Contacto.objects.filter(referencia__isnull=False).values_list(
            "referencia", flat=True
        )
    )
    nuevos = []
    telefonos = set(
        Contacto.objects.exclude(celular="").values_list("celular", flat=True)
    )
    for c in filas:
        if c.referencia in existentes:
            continue
        if c.celular and c.celular in telefonos:
            c.observaciones += ". Teléfono repetido. Revisar antes de validar."
        if c.celular:
            telefonos.add(c.celular)
        c.por = usuario
        nuevos.append(c)
        existentes.add(c.referencia)
    Contacto.objects.bulk_create(nuevos, batch_size=100)
    return len(nuevos)
