from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from app.database import get_session, obtener_o_404
from app.models import Actividad, ActividadBase, Contrato, ahora

router = APIRouter(prefix="/api/actividades", tags=["Actividades"])


def revisar_datos(datos: ActividadBase, session: Session, id_actual: Optional[int] = None):
    """Reglas de negocio de una actividad (se usan igual en la API y en la web)."""
    contrato = obtener_o_404(session, Contrato, datos.contrato_id)
    if not contrato.activo:
        raise HTTPException(status_code=409, detail="El contrato está inactivo")
    if datos.cantidad_ejecutada > datos.cantidad_contratada:
        raise HTTPException(status_code=422, detail="cantidad_ejecutada no puede superar cantidad_contratada")

    # Regla: la suma de las actividades no puede superar el valor del contrato
    otras = session.exec(select(Actividad).where(Actividad.contrato_id == datos.contrato_id,
                                                 Actividad.activo == True)).all()  # noqa: E712
    pactado = sum(a.valor_contratado for a in otras if a.id != id_actual)
    if pactado + datos.cantidad_contratada * datos.precio_unitario > contrato.valor_contrato:
        disponible = max(contrato.valor_contrato - pactado, 0)
        raise HTTPException(status_code=409, detail=f"Las actividades superan el valor del contrato. "
                                                    f"Saldo disponible: {disponible:,.0f}".replace(",", "."))


@router.post("", response_model=Actividad, status_code=201)
def crear_actividad(datos: ActividadBase, session: Session = Depends(get_session)):
    revisar_datos(datos, session)
    actividad = Actividad(**datos.model_dump())
    session.add(actividad)
    session.commit()
    session.refresh(actividad)
    return actividad


@router.get("", response_model=list[Actividad])
def listar_actividades(contrato_id: Optional[int] = None, nombre_actividad: Optional[str] = None,
                       activo: Optional[bool] = None, session: Session = Depends(get_session)):
    consulta = select(Actividad)
    if contrato_id is not None:
        consulta = consulta.where(Actividad.contrato_id == contrato_id)
    if nombre_actividad:
        consulta = consulta.where(Actividad.nombre_actividad.contains(nombre_actividad))
    if activo is not None:
        consulta = consulta.where(Actividad.activo == activo)
    return session.exec(consulta).all()


@router.get("/{actividad_id}", response_model=Actividad)
def obtener_actividad(actividad_id: int, session: Session = Depends(get_session)):
    return obtener_o_404(session, Actividad, actividad_id)


@router.put("/{actividad_id}", response_model=Actividad)
def actualizar_actividad(actividad_id: int, datos: ActividadBase, session: Session = Depends(get_session)):
    actividad = obtener_o_404(session, Actividad, actividad_id)
    revisar_datos(datos, session, id_actual=actividad_id)
    for campo, valor in datos.model_dump().items():
        setattr(actividad, campo, valor)
    actividad.actualizado_en = ahora()
    session.add(actividad)
    session.commit()
    session.refresh(actividad)
    return actividad


@router.delete("/{actividad_id}")
def eliminar_actividad(actividad_id: int, session: Session = Depends(get_session)):
    actividad = obtener_o_404(session, Actividad, actividad_id)
    # Regla: no se elimina una actividad con avance ejecutado ni una que ya se cobró en un corte
    if actividad.cantidad_ejecutada > 0:
        raise HTTPException(status_code=409, detail="No se puede eliminar: la actividad ya tiene avance ejecutado")
    if any(c.activo for c in actividad.cortes):
        raise HTTPException(status_code=409, detail="No se puede eliminar: la actividad está incluida en un corte")
    actividad.activo = False
    actividad.actualizado_en = ahora()
    session.add(actividad)
    session.commit()
    return {"mensaje": f"Actividad {actividad_id} eliminada (queda en el histórico)"}