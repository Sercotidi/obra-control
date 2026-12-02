from enum import Enum


class EstadoCorte(str, Enum):
    presentado = "presentado"
    aprobado = "aprobado"
    rechazado = "rechazado"


UNIDADES_MEDIDA = ["m2", "m3", "ml", "und", "kg", "gl"]

COLOR_ESTADO = {
    "presentado": "is-warning",
    "aprobado": "is-success",
    "rechazado": "is-danger",
}
