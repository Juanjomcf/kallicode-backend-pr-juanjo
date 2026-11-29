"""Recodifica capturas de demostración con límites aptos para el servicio gratuito."""

from io import BytesIO

from kallicode_core.errors import AppError
from PIL import Image

FORMATOS = {"image/png": "PNG", "image/jpeg": "JPEG"}
MAX_BYTES = 2 * 1024 * 1024
MAX_PIXELES = 4_000_000


def recodificar(contenido: bytes, tipo: str) -> bytes:
    formato = FORMATOS[tipo]
    salida = BytesIO()
    try:
        with Image.open(BytesIO(contenido), formats=[formato]) as original:
            if (
                original.width * original.height > MAX_PIXELES
                or getattr(original, "n_frames", 1) != 1
            ):
                raise ValueError("Dimensiones o cantidad de fotogramas fuera de límite")
            modo = "RGBA" if formato == "PNG" else "RGB"
            with original.convert(modo) as convertida:
                convertida.info.clear()
                convertida.save(salida, format=formato)
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as exc:
        raise AppError(
            "IMAGEN_DEMO_INVALIDA",
            415,
            "Elige una captura PNG o JPEG válida de hasta 4 megapíxeles.",
        ) from exc

    if salida.tell() > MAX_BYTES:
        raise AppError("IMAGEN_DEMO_GRANDE", 413, "La captura procesada supera los 2 MB.")
    return salida.getvalue()
