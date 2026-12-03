"""Mensajes de error en español para los formularios web."""
from fastapi import HTTPException
from pydantic import ValidationError

NOMBRES_CAMPOS = {
    "numero_contrato": "Número de contrato",
    "nombre_obra": "Nombre de la obra",
    "empresa_cliente": "Empresa cliente",
    "nombre_contratista": "Contratista",
    "fecha_inicio": "Fecha de inicio",
    "fecha_fin": "Fecha de fin",
    "valor_contrato": "Valor del contrato",
    "nombre_actividad": "Nombre de la actividad",
    "unidad_medida": "Unidad",
    "cantidad_contratada": "Cantidad contratada",
    "cantidad_ejecutada": "Cantidad ejecutada",
    "precio_unitario": "Precio unitario",
    "numero_corte": "Número de corte",
    "fecha_corte": "Fecha del corte",
    "valor_bruto": "Valor bruto",
    "estado": "Estado",
    "observaciones": "Observaciones",
}


def _traducir(error: dict) -> str:
    contexto = error.get("ctx", {})
    tipo = error["type"]
    if tipo == "string_too_short":
        return f"debe tener al menos {contexto.get('min_length')} caracteres"
    if tipo == "string_too_long":
        return f"no puede tener más de {contexto.get('max_length')} caracteres"
    if tipo == "greater_than":
        return f"debe ser mayor que {contexto.get('gt')}"
    if tipo == "greater_than_equal":
        return f"debe ser mayor o igual a {contexto.get('ge')}"
    if tipo == "missing":
        return "es obligatorio"
    if tipo == "enum":
        return "no es una opción válida"
    return error["msg"]


def mensaje_de_error(error) -> list[str]:
    """Convierte un error de validación o de regla de negocio en una lista de mensajes."""
    if isinstance(error, HTTPException):
        return [error.detail]
    if isinstance(error, ValidationError):
        return [f"{NOMBRES_CAMPOS.get(e['loc'][-1], e['loc'][-1])}: {_traducir(e)}" for e in error.errors()]
    return [str(error)]
