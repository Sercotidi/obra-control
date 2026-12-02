from datetime import date, datetime, timedelta, timezone
from typing import Optional

from sqlmodel import Field, SQLModel

from app.utils.terminos import EstadoCorte

# Hora de Colombia (UTC-5)
HORA_COLOMBIA = timezone(timedelta(hours=-5))


def ahora() -> datetime:
    return datetime.now(HORA_COLOMBIA)


class ContratoBase(SQLModel):
    numero_contrato: str = Field(min_length=1, max_length=30)
    nombre_obra: str = Field(min_length=3, max_length=80)
    empresa_cliente: str = Field(min_length=2, max_length=80)
    nombre_contratista: str = Field(min_length=2, max_length=80)
    fecha_inicio: date
    fecha_fin: date
    valor_contrato: int = Field(gt=0)
    activo: bool = True


class Contrato(ContratoBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    creado_en: datetime = Field(default_factory=ahora)
    actualizado_en: Optional[datetime] = None


class ActividadBase(SQLModel):
    contrato_id: int = Field(foreign_key="contrato.id")
    nombre_actividad: str = Field(min_length=2, max_length=80)
    unidad_medida: str = Field(min_length=1, max_length=20)
    cantidad_contratada: float = Field(gt=0)
    precio_unitario: int = Field(gt=0)
    cantidad_ejecutada: float = Field(default=0, ge=0)
    activo: bool = True


class Actividad(ActividadBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    creado_en: datetime = Field(default_factory=ahora)
    actualizado_en: Optional[datetime] = None


class CorteBase(SQLModel):
    contrato_id: int = Field(foreign_key="contrato.id")
    numero_corte: int = Field(ge=1)
    fecha_corte: date
    valor_bruto: int = Field(gt=0)
    estado: EstadoCorte = EstadoCorte.presentado
    observaciones: Optional[str] = Field(default=None, max_length=300)
    activo: bool = True


class Corte(CorteBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    soporte_path: Optional[str] = None
    creado_en: datetime = Field(default_factory=ahora)
    actualizado_en: Optional[datetime] = None
