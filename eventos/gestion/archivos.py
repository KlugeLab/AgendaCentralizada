import io
import warnings

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.db import transaction
from PIL import Image, ImageOps


def almacen():
    return FileSystemStorage(
        location=settings.FOTOS_PRIVADAS,
        file_permissions_mode=0o600,
        directory_permissions_mode=0o700,
    )


def retirar_archivo(sender, instance, using, **kwargs):
    nombre = instance.archivo
    disco = almacen()
    transaction.on_commit(lambda: disco.delete(nombre), using=using, robust=True)


def preparar_foto(archivo):
    """Verifica el contenido, orienta los píxeles y guarda una nueva imagen sin EXIF."""
    if not archivo or not 0 < archivo.size <= 16_000_000:
        raise ValueError("Cada foto debe ocupar entre 1 byte y 16 MB.")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(archivo, formats=("JPEG", "PNG", "WEBP")) as original:
                if original.width * original.height > 20_000_000 or getattr(
                    original, "is_animated", False
                ):
                    raise ValueError(
                        "Se requiere una imagen fija. Reduce la resolución y vuelve a intentarlo."
                    )
                original.thumbnail((2304, 2304))
                original.load()
                orientada = ImageOps.exif_transpose(original)
                limpia = Image.new("RGB", orientada.size, "white")
                if orientada.mode in ("RGBA", "LA") or "transparency" in orientada.info:
                    pixels = orientada.convert("RGBA")
                    limpia.paste(pixels, mask=pixels.getchannel("A"))
                else:
                    limpia.paste(orientada.convert("RGB"))
                for calidad in (89, 78, 65, 50):
                    buffer = io.BytesIO()
                    limpia.save(buffer, "JPEG", quality=calidad)
                    if buffer.tell() <= 2_000_000:
                        return buffer.getvalue()
    except (
        OSError,
        SyntaxError,
        Image.DecompressionBombWarning,
        Image.DecompressionBombError,
        TypeError,
        OverflowError,
    ) as e:
        raise ValueError(
            "No se pudo leer la foto. Utiliza una imagen JPG, PNG o WebP válida."
        ) from e
    raise ValueError("Reduce el tamaño de la fotografía antes de enviarla.")
