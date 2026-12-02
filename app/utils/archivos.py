import shutil
import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile

CARPETA_SOPORTES = Path("soportes")
EXTENSIONES_PERMITIDAS = {".jpg", ".jpeg", ".png", ".pdf"}

CARPETA_SOPORTES.mkdir(exist_ok=True)


def revisar_extension(nombre_archivo: str) -> str:
    extension = Path(nombre_archivo).suffix.lower()
    if extension not in EXTENSIONES_PERMITIDAS:
        raise HTTPException(status_code=422, detail="Solo se permiten archivos JPG, PNG o PDF")
    return extension


def guardar_soporte(archivo: UploadFile, corte_id: int) -> str:
    extension = revisar_extension(archivo.filename)

    nombre = f"corte_{corte_id}_{uuid.uuid4().hex[:8]}{extension}"
    with open(CARPETA_SOPORTES / nombre, "wb") as destino:
        shutil.copyfileobj(archivo.file, destino)

    return f"/soportes/{nombre}"
