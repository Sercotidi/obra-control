from typing import Optional

from fastapi import APIRouter, Body, Depends, File, HTTPException, UploadFile
from sqlmodel import Session, select

from app.database import get_session, obtener_o_404
from app.models import Actividad, Contrato, Corte, CorteBase, ahora
from app.utils.archivos import guardar_soporte, leer_soporte
from app.utils.terminos import EstadoCorte

router = APIRouter(prefix="/api/cortes", tags=["Cortes"])


def revisar_datos(datos: CorteBase, session: Session, id_actual: Optional[int] = None):
    """Reglas de negocio de un corte (se usan igual en la API y en la web)."""
    contrato = obtener_o_404(session, Contrato, datos.contrato_id)
    if not contrato.activo:
        raise HTTPException(status_code=409, detail="El contrato está inactivo")
    if datos.fecha_corte < contrato.fecha_inicio:
        raise HTTPException(status_code=422, detail="La fecha del corte no puede ser anterior al inicio del contrato")
    if datos.valor_bruto > contrato.valor_contrato:
        raise HTTPException(status_code=409, detail="El corte no puede valer más que el contrato")

    otros = session.exec(select(Corte).where(Corte.contrato_id == datos.contrato_id,
                                             Corte.activo == True)).all()  # noqa: E712
    otros = [c for c in otros if c.id != id_actual]
    if any(c.numero_corte == datos.numero_corte for c in otros):
        raise HTTPException(status_code=409, detail="Ya existe ese número de corte en el contrato")

    # Regla: la suma de los cortes (sin contar los rechazados) no puede superar el valor del contrato
    if datos.estado != EstadoCorte.rechazado:
        cobrado = sum(c.valor_bruto for c in otros if c.estado != EstadoCorte.rechazado)
        if cobrado + datos.valor_bruto > contrato.valor_contrato:
            disponible = max(contrato.valor_contrato - cobrado, 0)
            raise HTTPException(status_code=409, detail=f"Los cortes superan el valor del contrato. "
                                                        f"Saldo disponible: {disponible:,.0f}".replace(",", "."))


def revisar_actividades(corte: Corte, actividades_ids: list[int], session: Session) -> list[Actividad]:
    """Valida que las actividades cobradas en el corte sean del mismo contrato y estén activas."""
    lista = []
    for actividad_id in dict.fromkeys(actividades_ids):
        actividad = obtener_o_404(session, Actividad, actividad_id)
        if actividad.contrato_id != corte.contrato_id:
            raise HTTPException(status_code=409, detail=f"La actividad {actividad_id} no pertenece al contrato del corte")
        if not actividad.activo:
            raise HTTPException(status_code=409, detail=f"La actividad {actividad_id} está inactiva")
        lista.append(actividad)
    return lista


@router.post("", response_model=Corte, status_code=201)
def crear_corte(datos: CorteBase, session: Session = Depends(get_session)):
    revisar_datos(datos, session)
    corte = Corte(**datos.model_dump())
    session.add(corte)
    session.commit()
    session.refresh(corte)
    return corte


@router.get("", response_model=list[Corte])
def listar_cortes(contrato_id: Optional[int] = None, estado: Optional[EstadoCorte] = None,
                  activo: Optional[bool] = None, session: Session = Depends(get_session)):
    consulta = select(Corte)
    if contrato_id is not None:
        consulta = consulta.where(Corte.contrato_id == contrato_id)
    if estado:
        consulta = consulta.where(Corte.estado == estado)
    if activo is not None:
        consulta = consulta.where(Corte.activo == activo)
    return session.exec(consulta).all()


@router.get("/{corte_id}", response_model=Corte)
def obtener_corte(corte_id: int, session: Session = Depends(get_session)):
    return obtener_o_404(session, Corte, corte_id)


@router.put("/{corte_id}", response_model=Corte)
def actualizar_corte(corte_id: int, datos: CorteBase, session: Session = Depends(get_session)):
    corte = obtener_o_404(session, Corte, corte_id)
    # Regla: un corte aprobado no se modifica ni se elimina
    if corte.estado == EstadoCorte.aprobado:
        raise HTTPException(status_code=409, detail="Un corte aprobado no se puede modificar")
    revisar_datos(datos, session, id_actual=corte_id)
    for campo, valor in datos.model_dump().items():
        setattr(corte, campo, valor)
    corte.actualizado_en = ahora()
    session.add(corte)
    session.commit()
    session.refresh(corte)
    return corte


@router.patch("/{corte_id}/estado", response_model=Corte)
def cambiar_estado(corte_id: int, estado: EstadoCorte, session: Session = Depends(get_session)):
    corte = obtener_o_404(session, Corte, corte_id)
    # Regla: un corte aprobado no se modifica
    if corte.estado == EstadoCorte.aprobado:
        raise HTTPException(status_code=409, detail="Un corte aprobado no se puede modificar")
    revisar_datos(CorteBase(**{**corte.model_dump(include=set(CorteBase.model_fields)), "estado": estado}),
                  session, id_actual=corte_id)
    corte.estado = estado
    corte.actualizado_en = ahora()
    session.add(corte)
    session.commit()
    session.refresh(corte)
    return corte


@router.get("/{corte_id}/actividades", response_model=list[Actividad])
def actividades_del_corte(corte_id: int, session: Session = Depends(get_session)):
    """Relación N:M: actividades que se cobran en el corte."""
    return obtener_o_404(session, Corte, corte_id).actividades


@router.put("/{corte_id}/actividades", response_model=list[Actividad])
def asignar_actividades(corte_id: int, actividades_ids: list[int] = Body(..., examples=[[1, 2]]),
                        session: Session = Depends(get_session)):
    """Reemplaza la lista de actividades que se cobran en el corte."""
    corte = obtener_o_404(session, Corte, corte_id)
    if corte.estado == EstadoCorte.aprobado:
        raise HTTPException(status_code=409, detail="Un corte aprobado no se puede modificar")
    corte.actividades = revisar_actividades(corte, actividades_ids, session)
    corte.actualizado_en = ahora()
    session.add(corte)
    session.commit()
    session.refresh(corte)
    return corte.actividades


@router.delete("/{corte_id}")
def eliminar_corte(corte_id: int, session: Session = Depends(get_session)):
    corte = obtener_o_404(session, Corte, corte_id)
    if corte.estado == EstadoCorte.aprobado:
        raise HTTPException(status_code=409, detail="No se puede eliminar un corte aprobado")
    corte.activo = False
    corte.actualizado_en = ahora()
    session.add(corte)
    session.commit()
    return {"mensaje": f"Corte {corte_id} eliminado (queda en el histórico)"}


@router.post("/{corte_id}/soporte", response_model=Corte)
def subir_soporte(corte_id: int, archivo: UploadFile = File(...), session: Session = Depends(get_session)):
    corte = obtener_o_404(session, Corte, corte_id)
    contenido, extension = leer_soporte(archivo)
    corte.soporte_path = guardar_soporte(contenido, extension, corte_id)
    corte.actualizado_en = ahora()
    session.add(corte)
    session.commit()
    session.refresh(corte)
    return corte
