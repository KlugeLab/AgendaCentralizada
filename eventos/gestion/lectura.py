"""Transcripción local de imágenes. Sin almacenamiento de originales ni salida a la red."""

import io
import os
import shutil
import subprocess
import warnings
from pathlib import Path
from threading import Lock

from PIL import Image, ImageOps

_PDF_LOCK = Lock()


def paginas(archivo):
    if not archivo or not archivo.size or archivo.size > 8_000_000:
        raise ValueError("Elige un PDF, JPG o PNG de hasta 8 MB.")
    contenido = archivo.read()
    if contenido.startswith(b"%PDF"):
        import pypdfium2 as pdfium

        with _PDF_LOCK, pdfium.PdfDocument(contenido) as doc:
            if not 1 <= len(doc) <= 4:
                raise ValueError("Sube hasta cuatro páginas por archivo.")
            for pagina in doc:
                w, h = pagina.get_size()
                if min(w, h) <= 0 or max(w, h) > 6000:
                    raise ValueError("Revisa el tamaño de página.")
                bitmap = pagina.render(scale=min(3, 3200 / max(w, h)))
                yield bitmap.to_pil().convert("L")
                bitmap.close()
                pagina.close()
    else:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(contenido), formats=("PNG", "JPEG")) as imagen:
                if imagen.width * imagen.height > 20000000:
                    raise ValueError("Reduce la imagen a 20 megapíxeles o menos.")
                imagen.thumbnail((3200, 3200))
                yield ImageOps.exif_transpose(imagen).convert("L")


def transcribir(archivo):
    exe = os.environ.get("TESSERACT_CMD") or shutil.which("tesseract")
    if not exe and os.name == "nt":
        exe = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    if not exe or not Path(exe).is_file():
        raise ValueError("Instala Tesseract local o captura los nombres a mano.")
    try:
        idiomas = subprocess.check_output(
            [exe, "--list-langs"], timeout=5, stderr=subprocess.DEVNULL
        ).splitlines()
        idioma = "spa" if b"spa" in idiomas else "eng"
        partes = []
        for pagina in paginas(archivo):
            buffer = io.BytesIO()
            ImageOps.autocontrast(pagina).save(buffer, format="PNG")
            salida = subprocess.run(
                [exe, "stdin", "stdout", "-l", idioma, "--psm", "6"],
                input=buffer.getvalue(),
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                timeout=35,
                check=True,
            )
            partes.append(salida.stdout.decode("utf8", errors="replace").strip())
        resultado = "\n".join(partes).strip()
        if resultado:
            return resultado[:25000]
    except Exception as exc:
        raise ValueError(
            "No se pudo procesar el escaneo. Revisa formato, resolución y la instalación de Tesseract."
        ) from exc
    raise ValueError(
        "No se detectó texto. Prueba con una imagen más nítida o captura la lista a mano."
    )
