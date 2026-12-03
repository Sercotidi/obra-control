"""Manejo de los soportes (acta o foto) de los cortes.

Si existe la variable de entorno CLOUDINARY_URL, los archivos se suben a
Cloudinary (almacenamiento externo) y se guarda la URL pública. Si no existe,
se guardan en la carpeta local soportes/ (útil para desarrollo y pruebas).
"""
import os
import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile

CARPETA_SOPORTES = Path("soportes")
CARPETA_SOPORTES.mkdir(exist_ok=True)

EXTENSIONES_PERMITIDAS = {".jpg", ".jpeg", ".png", ".pdf"}
EXTENSIONES_IMAGEN = {".jpg", ".jpeg", ".png"}
TAMANO_MAXIMO = 5 * 1024 * 1024  # 5 MB

# Primeros bytes de cada tipo de archivo: así se revisa que el contenido sea real
# y no solo que el nombre termine en .pdf o .png
FIRMAS = {
    ".pdf": [b"%PDF"],
    ".png": [b"\x89PNG\r\n\x1a\n"],
    ".jpg": [b"\xff\xd8\xff"],
    ".jpeg": [b"\xff\xd8\xff"],
}


def usa_almacenamiento_externo() -> bool:
    return bool(os.getenv("CLOUDINARY_URL"))


def revisar_extension(nombre_archivo: str) -> str:
    extension = Path(nombre_archivo or "").suffix.lower()
    if extension not in EXTENSIONES_PERMITIDAS:
        raise HTTPException(status_code=422, detail="Solo se permiten archivos JPG, PNG o PDF")
    return extension


def leer_soporte(archivo: UploadFile) -> tuple[bytes, str]:
    """Lee el archivo subido y valida extensión, tamaño y contenido."""
    extension = revisar_extension(archivo.filename)
    contenido = archivo.file.read(TAMANO_MAXIMO + 1)
    if not contenido:
        raise HTTPException(status_code=422, detail="El archivo está vacío")
    if len(contenido) > TAMANO_MAXIMO:
        raise HTTPException(status_code=422, detail="El archivo supera el tamaño máximo de 5 MB")
    if not any(contenido.startswith(firma) for firma in FIRMAS[extension]):
        raise HTTPException(status_code=422, detail="El contenido del archivo no corresponde a un JPG, PNG o PDF válido")
    return contenido, extension


def guardar_soporte(contenido: bytes, extension: str, corte_id: int) -> str:
    """Guarda el soporte y devuelve la URL con la que se puede ver."""
    nombre = f"corte_{corte_id}_{uuid.uuid4().hex[:8]}"

    if usa_almacenamiento_externo():
        import cloudinary.uploader  # se importa solo si se usa Cloudinary

        # Las imágenes se suben como "image" y los PDF como "raw" (archivo sin transformar)
        es_foto = extension in EXTENSIONES_IMAGEN
        try:
            resultado = cloudinary.uploader.upload(
                contenido,
                folder="obracontrol/soportes",
                public_id=nombre if es_foto else f"{nombre}{extension}",
                resource_type="image" if es_foto else "raw",
            )
        except Exception as error:  # noqa: BLE001 - cualquier fallo del servicio externo se informa igual
            raise HTTPException(status_code=502, detail=f"No se pudo subir el soporte: {error}") from error
        return resultado["secure_url"]

    with open(CARPETA_SOPORTES / f"{nombre}{extension}", "wb") as destino:
        destino.write(contenido)
    return f"/soportes/{nombre}{extension}"


def es_imagen(ruta: str | None) -> bool:
    return bool(ruta) and Path(ruta.split("?")[0]).suffix.lower() in EXTENSIONES_IMAGEN
