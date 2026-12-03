from datetime import date
from pathlib import Path
from typing import Optional
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError
from sqlmodel import Session, select

from app.database import get_session, obtener_o_404
from app.models import HORA_COLOMBIA, Actividad, ActividadBase, Contrato, ContratoBase, Corte, CorteBase
from app.routers import actividades, contratos, cortes
from app.utils.archivos import guardar_soporte, revisar_extension
from app.utils.terminos import COLOR_ESTADO, UNIDADES_MEDIDA, EstadoCorte

router = APIRouter(tags=["Web"])

templates = Jinja2Templates(directory=Path(__file__).parent.parent / "templates")


def pesos(valor) -> str:
    return "$ " + f"{valor:,.0f}".replace(",", ".")


def fecha_hora(valor) -> str:
    if valor.tzinfo is not None:
        valor = valor.astimezone(HORA_COLOMBIA)
    return valor.strftime("%d/%m/%Y %H:%M")


def numero(valor) -> str:
    return f"{valor:g}"


templates.env.filters["pesos"] = pesos
templates.env.filters["fecha_hora"] = fecha_hora
templates.env.filters["numero"] = numero
templates.env.globals["COLOR_ESTADO"] = COLOR_ESTADO


def mensaje_de_error(error) -> str:
    if isinstance(error, HTTPException):
        return error.detail
    campos = [f"{e['loc'][-1]}: {e['msg']}" for e in error.errors()]
    return "Revisa los datos -> " + "; ".join(campos)


@router.get("/", response_class=HTMLResponse)
def inicio(request: Request, session: Session = Depends(get_session)):
    resumen = {
        "contratos": len(session.exec(select(Contrato).where(Contrato.activo == True)).all()),  # noqa: E712
        "actividades": len(session.exec(select(Actividad).where(Actividad.activo == True)).all()),  # noqa: E712
        "cortes": len(session.exec(select(Corte).where(Corte.activo == True)).all()),  # noqa: E712
    }
    return templates.TemplateResponse(request, "inicio.html", {"resumen": resumen})


@router.get("/contratos", response_class=HTMLResponse)
def lista_contratos(request: Request, ver: str = "activos", session: Session = Depends(get_session)):
    consulta = select(Contrato)
    if ver == "activos":
        consulta = consulta.where(Contrato.activo == True)  # noqa: E712
    lista = session.exec(consulta).all()
    return templates.TemplateResponse(request, "contratos/lista.html", {"contratos": lista, "ver": ver})


@router.get("/contratos/nuevo", response_class=HTMLResponse)
def formulario_contrato(request: Request):
    return templates.TemplateResponse(request, "contratos/nuevo.html", {"datos": {}})


@router.post("/contratos/nuevo", response_class=HTMLResponse)
def guardar_contrato(
    request: Request,
    numero_contrato: str = Form(...),
    nombre_obra: str = Form(...),
    empresa_cliente: str = Form(...),
    nombre_contratista: str = Form(...),
    fecha_inicio: date = Form(...),
    fecha_fin: date = Form(...),
    valor_contrato: int = Form(...),
    session: Session = Depends(get_session),
):
    datos = {"numero_contrato": numero_contrato, "nombre_obra": nombre_obra, "empresa_cliente": empresa_cliente,
             "nombre_contratista": nombre_contratista, "fecha_inicio": fecha_inicio, "fecha_fin": fecha_fin,
             "valor_contrato": valor_contrato}
    try:
        validado = ContratoBase(**datos)
        contratos.revisar_datos(validado, session)
    except (ValidationError, HTTPException) as error:
        return templates.TemplateResponse(request, "contratos/nuevo.html",
                                          {"datos": datos, "error": mensaje_de_error(error)}, status_code=422)
    contrato = Contrato(**validado.model_dump())
    session.add(contrato)
    session.commit()
    session.refresh(contrato)
    return RedirectResponse(f"/contratos/{contrato.id}", status_code=303)


@router.get("/contratos/buscar")
def buscar_contrato(q: str, session: Session = Depends(get_session)):
    contrato = session.exec(select(Contrato).where(Contrato.numero_contrato == q.strip())).first()
    if contrato is None:
        raise HTTPException(status_code=404, detail=f"No encontramos el contrato {q}")
    return RedirectResponse(f"/contratos/{contrato.id}", status_code=303)


@router.get("/contratos/{contrato_id}", response_class=HTMLResponse)
def detalle_contrato(request: Request, contrato_id: int, error: Optional[str] = None,
                     session: Session = Depends(get_session)):
    contrato = obtener_o_404(session, Contrato, contrato_id)
    lista_actividades = session.exec(select(Actividad).where(Actividad.contrato_id == contrato_id,
                                                             Actividad.activo == True)).all()  # noqa: E712
    lista_cortes = session.exec(select(Corte).where(Corte.contrato_id == contrato_id,
                                                    Corte.activo == True)).all()  # noqa: E712

    # Regla: el avance se calcula con los cortes aprobados
    valor_ejecutado = sum(a.cantidad_ejecutada * a.precio_unitario for a in lista_actividades)
    valor_aprobado = sum(c.valor_bruto for c in lista_cortes if c.estado == EstadoCorte.aprobado)
    avance = round(valor_aprobado * 100 / contrato.valor_contrato) if contrato.valor_contrato else 0

    return templates.TemplateResponse(request, "contratos/detalle.html", {
        "contrato": contrato, "actividades": lista_actividades, "cortes": lista_cortes,
        "valor_ejecutado": valor_ejecutado, "valor_aprobado": valor_aprobado, "avance": avance, "error": error,
        "estados": list(EstadoCorte),
    })


@router.post("/contratos/{contrato_id}/desactivar")
def desactivar_contrato(contrato_id: int, session: Session = Depends(get_session)):
    try:
        contratos.eliminar_contrato(contrato_id, session)
    except HTTPException as error:
        if error.status_code == 404:
            raise
        return RedirectResponse(f"/contratos/{contrato_id}?error={quote(error.detail)}", status_code=303)
    return RedirectResponse("/contratos", status_code=303)


@router.post("/contratos/{contrato_id}/activar")
def activar_contrato(contrato_id: int, session: Session = Depends(get_session)):
    contratos.activar_contrato(contrato_id, session)
    return RedirectResponse(f"/contratos/{contrato_id}", status_code=303)


@router.post("/contratos/{contrato_id}/cortes/{corte_id}/estado")
def cambiar_estado_corte(contrato_id: int, corte_id: int, estado: EstadoCorte = Form(...),
                         session: Session = Depends(get_session)):
    corte = obtener_o_404(session, Corte, corte_id)
    if corte.contrato_id != contrato_id:
        raise HTTPException(status_code=404, detail=f"Corte {corte_id} no existe en este contrato")
    try:
        cortes.cambiar_estado(corte_id, estado, session)
    except HTTPException as error:
        return RedirectResponse(f"/contratos/{contrato_id}?error={quote(error.detail)}", status_code=303)
    return RedirectResponse(f"/contratos/{contrato_id}", status_code=303)


@router.get("/contratos/{contrato_id}/actividades/nueva", response_class=HTMLResponse)
def formulario_actividad(request: Request, contrato_id: int, session: Session = Depends(get_session)):
    contrato = obtener_o_404(session, Contrato, contrato_id)
    return templates.TemplateResponse(request, "actividades/nueva.html",
                                      {"contrato": contrato, "unidades": UNIDADES_MEDIDA, "datos": {}})


@router.post("/contratos/{contrato_id}/actividades/nueva", response_class=HTMLResponse)
def guardar_actividad(
    request: Request,
    contrato_id: int,
    nombre_actividad: str = Form(...),
    unidad_medida: str = Form(...),
    cantidad_contratada: float = Form(...),
    precio_unitario: int = Form(...),
    cantidad_ejecutada: float = Form(0),
    session: Session = Depends(get_session),
):
    contrato = obtener_o_404(session, Contrato, contrato_id)
    datos = {"contrato_id": contrato_id, "nombre_actividad": nombre_actividad, "unidad_medida": unidad_medida,
             "cantidad_contratada": cantidad_contratada, "precio_unitario": precio_unitario,
             "cantidad_ejecutada": cantidad_ejecutada}
    try:
        validado = ActividadBase(**datos)
        actividades.revisar_datos(validado, session)
    except (ValidationError, HTTPException) as error:
        return templates.TemplateResponse(request, "actividades/nueva.html", {
            "contrato": contrato, "unidades": UNIDADES_MEDIDA, "datos": datos, "error": mensaje_de_error(error),
        }, status_code=422)
    session.add(Actividad(**validado.model_dump()))
    session.commit()
    return RedirectResponse(f"/contratos/{contrato_id}", status_code=303)


@router.get("/contratos/{contrato_id}/cortes/nuevo", response_class=HTMLResponse)
def formulario_corte(request: Request, contrato_id: int, session: Session = Depends(get_session)):
    contrato = obtener_o_404(session, Contrato, contrato_id)
    return templates.TemplateResponse(request, "cortes/nuevo.html",
                                      {"contrato": contrato, "estados": list(EstadoCorte), "datos": {}})


@router.post("/contratos/{contrato_id}/cortes/nuevo", response_class=HTMLResponse)
def guardar_corte(
    request: Request,
    contrato_id: int,
    numero_corte: int = Form(...),
    fecha_corte: date = Form(...),
    valor_bruto: int = Form(...),
    estado: EstadoCorte = Form(EstadoCorte.presentado),
    observaciones: Optional[str] = Form(None),
    soporte: Optional[UploadFile] = File(None),
    session: Session = Depends(get_session),
):
    contrato = obtener_o_404(session, Contrato, contrato_id)
    datos = {"contrato_id": contrato_id, "numero_corte": numero_corte, "fecha_corte": fecha_corte,
             "valor_bruto": valor_bruto, "estado": estado, "observaciones": observaciones or None}
    try:
        validado = CorteBase(**datos)
        cortes.revisar_datos(validado, session)
        if soporte is not None and soporte.filename:
            revisar_extension(soporte.filename)
    except (ValidationError, HTTPException) as error:
        return templates.TemplateResponse(request, "cortes/nuevo.html", {
            "contrato": contrato, "estados": list(EstadoCorte), "datos": datos, "error": mensaje_de_error(error),
        }, status_code=422)

    corte = Corte(**validado.model_dump())
    session.add(corte)
    session.commit()
    session.refresh(corte)

    if soporte is not None and soporte.filename:
        corte.soporte_path = guardar_soporte(soporte, corte.id)
        session.add(corte)
        session.commit()

    return RedirectResponse(f"/contratos/{contrato_id}", status_code=303)
