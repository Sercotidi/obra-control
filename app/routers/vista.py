from datetime import datetime
from enum import Enum

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from sqlmodel import Session, select

from app.database import get_session, nombre_motor
from app.models import Actividad, Contrato, Corte, CorteActividad
from app.routers.web import fecha_hora, templates

router = APIRouter(tags=["Ver base de datos"])


def mostrar(valor):
    """Valor legible para la tabla (sin 'None' ni 'EstadoCorte.aprobado')."""
    if valor is None:
        return "—"
    if isinstance(valor, Enum):
        return valor.value
    if isinstance(valor, datetime):
        return fecha_hora(valor)
    return valor


def tabla(titulo: str, modelo, session: Session) -> dict:
    columnas = list(modelo.model_fields.keys())
    if "id" in columnas:
        columnas = ["id"] + [c for c in columnas if c != "id"]
    consulta = select(modelo).order_by(*[getattr(modelo, c) for c in columnas[:2]])
    filas = [{c: mostrar(getattr(fila, c)) for c in columnas} for fila in session.exec(consulta).all()]
    return {"titulo": titulo, "columnas": columnas, "filas": filas}


@router.get("/base-de-datos", response_class=HTMLResponse, include_in_schema=False)
def ver_base_de_datos(request: Request, session: Session = Depends(get_session)):
    tablas = [
        tabla("Tabla contrato", Contrato, session),
        tabla("Tabla actividad", Actividad, session),
        tabla("Tabla corte", Corte, session),
        tabla("Tabla corte_actividad (relación N:M)", CorteActividad, session),
    ]
    return templates.TemplateResponse(request, "base_de_datos.html", {"tablas": tablas, "motor": nombre_motor()})
