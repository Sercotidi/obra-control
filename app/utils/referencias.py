"""Dataset de precios unitarios de referencia (data/precios_referencia.csv).

Se usa para comparar el precio pactado de cada actividad contra un precio de
referencia del mercado y así encontrar posibles sobrecostos (hallazgos).

Nota: los valores del CSV son datos de ejemplo (mock) con el mismo formato que
las listas de precios unitarios publicadas por entidades públicas. Se pueden
reemplazar por un dataset de datos abiertos sin cambiar el código.
"""
import csv
from functools import lru_cache
from pathlib import Path

ARCHIVO = Path(__file__).resolve().parent.parent.parent / "data" / "precios_referencia.csv"
TOLERANCIA = 10  # % por encima de la referencia a partir del cual se marca una alerta


@lru_cache
def cargar_referencias() -> list[dict]:
    if not ARCHIVO.exists():
        return []
    with open(ARCHIVO, encoding="utf-8") as f:
        return [{**fila, "precio_referencia": int(fila["precio_referencia"])} for fila in csv.DictReader(f)]


def buscar_referencia(nombre_actividad: str, unidad: str) -> dict | None:
    """Busca la referencia con la misma unidad cuya palabra clave aparezca en el nombre."""
    nombre = nombre_actividad.lower()
    for ref in cargar_referencias():
        if ref["unidad"] == unidad and ref["palabra_clave"] in nombre:
            return ref
    return None


def comparar_precios(actividades) -> list[dict]:
    """Hallazgos: diferencia porcentual entre el precio pactado y el de referencia."""
    hallazgos = []
    for a in actividades:
        ref = buscar_referencia(a.nombre_actividad, a.unidad_medida)
        if ref is None:
            continue
        diferencia = round((a.precio_unitario - ref["precio_referencia"]) * 100 / ref["precio_referencia"], 1)
        hallazgos.append({
            "actividad": a.nombre_actividad, "contrato_id": a.contrato_id, "unidad": a.unidad_medida,
            "precio_pactado": a.precio_unitario, "precio_referencia": ref["precio_referencia"],
            "diferencia": diferencia, "alerta": diferencia > TOLERANCIA,
            "sobrecosto": max(a.precio_unitario - ref["precio_referencia"], 0) * a.cantidad_contratada,
        })
    return sorted(hallazgos, key=lambda h: h["diferencia"], reverse=True)
