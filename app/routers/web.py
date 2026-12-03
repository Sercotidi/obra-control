from datetime import date
from pathlib import Path
from typing import Optional
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError
from sqlmodel import Session, or_, select

from app.database import get_session, obtener_o_404
from app.models import HORA_COLOMBIA, Actividad, ActividadBase, Contrato, ContratoBase, Corte, CorteBase, ahora
from app.routers import actividades, contratos, cortes
from app.utils.archivos import es_imagen, guardar_soporte, leer_soporte
from app.utils.formularios import mensaje_de_error
from app.utils.negociacion import prefiere_json, responder_json
from app.utils.terminos import COLOR_ESTADO, UNIDADES_MEDIDA, EstadoCorte

router = APIRouter(tags=["Web"], include_in_schema=False)

templates = Jinja2Templates(directory=Path(__file__).parent.parent / "templates")


# ----------------------------- Filtros de Jinja2 -----------------------------

def pesos(valor) -> str:
    # Formato colombiano ($ 1.250.000) con espacio que no se parte en dos líneas
    return "$\u00a0" + f"{valor:,.0f}".replace(",", ".")


def fecha_hora(valor) -> str:
    if valor.tzinfo is not None:
        valor = valor.astimezone(HORA_COLOMBIA)
    return valor.strftime("%d/%m/%Y %H:%M")


def numero(valor) -> str:
    # 28000 -> 28.000 y 12.5 -> 12,5
    if float(valor).is_integer():
        return f"{int(valor):,}".replace(",", ".")
    return f"{valor:,.2f}".rstrip("0").replace(",", "_").replace(".", ",").replace("_", ".")


templates.env.filters["pesos"] = pesos
templates.env.filters["fecha_hora"] = fecha_hora
templates.env.filters["numero"] = numero
templates.env.filters["es_imagen"] = es_imagen
templates.env.globals["COLOR_ESTADO"] = COLOR_ESTADO


def volver_con_error(contrato_id: int, error: HTTPException) -> RedirectResponse:
    return RedirectResponse(f"/contratos/{contrato_id}?error={quote(str(error.detail))}", status_code=303)


def activos(session: Session, modelo, **filtros):
    consulta = select(modelo).where(modelo.activo == True)  # noqa: E712
    for campo, valor in filtros.items():
        consulta = consulta.where(getattr(modelo, campo) == valor)
    return session.exec(consulta).all()


# --------------------------------- Inicio ------------------------------------

@router.get("/", response_class=HTMLResponse)
def inicio(request: Request, session: Session = Depends(get_session)):
    lista_contratos = activos(session, Contrato)
    lista_cortes = activos(session, Corte)
    resumen = {
        "contratos": len(lista_contratos),
        "actividades": len(activos(session, Actividad)),
        "cortes": len(lista_cortes),
        "valor_contratado": sum(c.valor_contrato for c in lista_contratos),
        "por_aprobar": sum(1 for c in lista_cortes if c.estado == EstadoCorte.presentado),
    }
    if prefiere_json(request):
        return responder_json(resumen)
    return templates.TemplateResponse(request, "inicio.html", {"resumen": resumen})


# -------------------------------- Contratos ----------------------------------

@router.get("/contratos", response_class=HTMLResponse)
def lista_contratos(request: Request, ver: str = "activos", session: Session = Depends(get_session)):
    consulta = select(Contrato).order_by(Contrato.numero_contrato)
    if ver == "activos":
        consulta = consulta.where(Contrato.activo == True)  # noqa: E712
    lista = session.exec(consulta).all()
    if prefiere_json(request):
        return responder_json(lista)
    return templates.TemplateResponse(request, "contratos/lista.html", {"contratos": lista, "ver": ver})


@router.get("/contratos/nuevo", response_class=HTMLResponse)
def formulario_contrato(request: Request):
    return templates.TemplateResponse(request, "contratos/nuevo.html", {"datos": {}})


def datos_contrato(numero_contrato, nombre_obra, empresa_cliente, nombre_contratista, fecha_inicio, fecha_fin,
                   valor_contrato) -> dict:
    return {"numero_contrato": numero_contrato.strip(), "nombre_obra": nombre_obra.strip(),
            "empresa_cliente": empresa_cliente.strip(), "nombre_contratista": nombre_contratista.strip(),
            "fecha_inicio": fecha_inicio, "fecha_fin": fecha_fin, "valor_contrato": valor_contrato}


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
    datos = datos_contrato(numero_contrato, nombre_obra, empresa_cliente, nombre_contratista, fecha_inicio,
                           fecha_fin, valor_contrato)
    try:
        validado = ContratoBase(**datos)
        contratos.revisar_datos(validado, session)
    except (ValidationError, HTTPException) as error:
        return templates.TemplateResponse(request, "contratos/nuevo.html",
                                          {"datos": datos, "errores": mensaje_de_error(error)}, status_code=422)
    contrato = Contrato(**validado.model_dump())
    session.add(contrato)
    session.commit()
    session.refresh(contrato)
    return RedirectResponse(f"/contratos/{contrato.id}", status_code=303)


@router.get("/contratos/buscar", response_class=HTMLResponse)
def buscar(request: Request, q: str = "", ver: str = "todos", session: Session = Depends(get_session)):
    """Buscador de la barra de navegación.

    Si el texto es exactamente un número de contrato, abre ese contrato.
    Si no, muestra los contratos y actividades que contienen el texto.
    """
    texto = q.strip()
    exacto = session.exec(select(Contrato).where(Contrato.numero_contrato == texto)).first() if texto else None
    if exacto is not None and not prefiere_json(request):
        return RedirectResponse(f"/contratos/{exacto.id}", status_code=303)

    encontrados, actividades_encontradas = [], []
    if texto:
        patron = f"%{texto}%"
        consulta = select(Contrato).where(or_(
            Contrato.numero_contrato.ilike(patron), Contrato.nombre_obra.ilike(patron),
            Contrato.empresa_cliente.ilike(patron), Contrato.nombre_contratista.ilike(patron),
        )).order_by(Contrato.numero_contrato)
        consulta_act = select(Actividad).where(Actividad.nombre_actividad.ilike(patron),
                                               Actividad.activo == True)  # noqa: E712
        if ver == "activos":
            consulta = consulta.where(Contrato.activo == True)  # noqa: E712
        encontrados = session.exec(consulta).all()
        actividades_encontradas = session.exec(consulta_act).all()

    if prefiere_json(request):
        return responder_json({"q": texto, "contratos": encontrados, "actividades": actividades_encontradas})
    return templates.TemplateResponse(request, "buscar.html", {
        "q": texto, "ver": ver, "contratos": encontrados, "actividades": actividades_encontradas,
    })


@router.get("/contratos/{contrato_id}", response_class=HTMLResponse)
def detalle_contrato(request: Request, contrato_id: int, error: Optional[str] = None,
                     session: Session = Depends(get_session)):
    contrato = obtener_o_404(session, Contrato, contrato_id)
    lista_actividades = activos(session, Actividad, contrato_id=contrato_id)
    lista_cortes = sorted(activos(session, Corte, contrato_id=contrato_id), key=lambda c: c.numero_corte)

    # El avance cobrado se calcula solo con los cortes aprobados
    valor_ejecutado = sum(a.valor_ejecutado for a in lista_actividades)
    valor_aprobado = sum(c.valor_bruto for c in lista_cortes if c.estado == EstadoCorte.aprobado)
    avance = round(valor_aprobado * 100 / contrato.valor_contrato) if contrato.valor_contrato else 0
    avance_obra = round(valor_ejecutado * 100 / contrato.valor_contrato) if contrato.valor_contrato else 0

    if prefiere_json(request):
        return responder_json({
            "contrato": contrato, "actividades": lista_actividades,
            "cortes": [{**c.model_dump(), "actividades_ids": [a.id for a in c.actividades]} for c in lista_cortes],
            "valor_ejecutado": valor_ejecutado, "valor_aprobado": valor_aprobado,
            "avance_obra": avance_obra, "avance_cobro": avance,
        })
    return templates.TemplateResponse(request, "contratos/detalle.html", {
        "contrato": contrato, "actividades": lista_actividades, "cortes": lista_cortes,
        "valor_ejecutado": valor_ejecutado, "valor_aprobado": valor_aprobado, "avance": avance,
        "avance_obra": avance_obra, "error": error, "estados": list(EstadoCorte),
    })


@router.get("/contratos/{contrato_id}/editar", response_class=HTMLResponse)
def formulario_editar_contrato(request: Request, contrato_id: int, session: Session = Depends(get_session)):
    contrato = obtener_o_404(session, Contrato, contrato_id)
    return templates.TemplateResponse(request, "contratos/nuevo.html", {"datos": contrato.model_dump(),
                                                                        "contrato": contrato})


@router.post("/contratos/{contrato_id}/editar", response_class=HTMLResponse)
def guardar_edicion_contrato(
    request: Request,
    contrato_id: int,
    numero_contrato: str = Form(...),
    nombre_obra: str = Form(...),
    empresa_cliente: str = Form(...),
    nombre_contratista: str = Form(...),
    fecha_inicio: date = Form(...),
    fecha_fin: date = Form(...),
    valor_contrato: int = Form(...),
    session: Session = Depends(get_session),
):
    contrato = obtener_o_404(session, Contrato, contrato_id)
    datos = datos_contrato(numero_contrato, nombre_obra, empresa_cliente, nombre_contratista, fecha_inicio,
                           fecha_fin, valor_contrato)
    try:
        validado = ContratoBase(**datos, activo=contrato.activo)
        contratos.actualizar_contrato(contrato_id, validado, session)
    except (ValidationError, HTTPException) as error:
        return templates.TemplateResponse(request, "contratos/nuevo.html", {
            "datos": datos, "contrato": contrato, "errores": mensaje_de_error(error)}, status_code=422)
    return RedirectResponse(f"/contratos/{contrato_id}", status_code=303)


@router.post("/contratos/{contrato_id}/desactivar")
def desactivar_contrato(contrato_id: int, session: Session = Depends(get_session)):
    try:
        contratos.eliminar_contrato(contrato_id, session)
    except HTTPException as error:
        if error.status_code == 404:
            raise
        return volver_con_error(contrato_id, error)
    return RedirectResponse("/contratos", status_code=303)


@router.post("/contratos/{contrato_id}/activar")
def activar_contrato(contrato_id: int, session: Session = Depends(get_session)):
    contratos.activar_contrato(contrato_id, session)
    return RedirectResponse(f"/contratos/{contrato_id}", status_code=303)


# -------------------------------- Actividades --------------------------------

def actividad_del_contrato(session: Session, contrato_id: int, actividad_id: int) -> Actividad:
    actividad = obtener_o_404(session, Actividad, actividad_id)
    if actividad.contrato_id != contrato_id:
        raise HTTPException(status_code=404, detail=f"Actividad {actividad_id} no existe en este contrato")
    return actividad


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
    datos = {"contrato_id": contrato_id, "nombre_actividad": nombre_actividad.strip(), "unidad_medida": unidad_medida,
             "cantidad_contratada": cantidad_contratada, "precio_unitario": precio_unitario,
             "cantidad_ejecutada": cantidad_ejecutada}
    try:
        if unidad_medida not in UNIDADES_MEDIDA:
            raise HTTPException(status_code=422, detail="Unidad de medida no válida")
        validado = ActividadBase(**datos)
        actividades.revisar_datos(validado, session)
    except (ValidationError, HTTPException) as error:
        return templates.TemplateResponse(request, "actividades/nueva.html", {
            "contrato": contrato, "unidades": UNIDADES_MEDIDA, "datos": datos, "errores": mensaje_de_error(error),
        }, status_code=422)
    session.add(Actividad(**validado.model_dump()))
    session.commit()
    return RedirectResponse(f"/contratos/{contrato_id}", status_code=303)


@router.get("/contratos/{contrato_id}/actividades/{actividad_id}/editar", response_class=HTMLResponse)
def formulario_editar_actividad(request: Request, contrato_id: int, actividad_id: int,
                                session: Session = Depends(get_session)):
    contrato = obtener_o_404(session, Contrato, contrato_id)
    actividad = actividad_del_contrato(session, contrato_id, actividad_id)
    return templates.TemplateResponse(request, "actividades/nueva.html", {
        "contrato": contrato, "actividad": actividad, "unidades": UNIDADES_MEDIDA, "datos": actividad.model_dump()})


@router.post("/contratos/{contrato_id}/actividades/{actividad_id}/editar", response_class=HTMLResponse)
def guardar_edicion_actividad(
    request: Request,
    contrato_id: int,
    actividad_id: int,
    nombre_actividad: str = Form(...),
    unidad_medida: str = Form(...),
    cantidad_contratada: float = Form(...),
    precio_unitario: int = Form(...),
    cantidad_ejecutada: float = Form(0),
    session: Session = Depends(get_session),
):
    contrato = obtener_o_404(session, Contrato, contrato_id)
    actividad = actividad_del_contrato(session, contrato_id, actividad_id)
    datos = {"contrato_id": contrato_id, "nombre_actividad": nombre_actividad.strip(), "unidad_medida": unidad_medida,
             "cantidad_contratada": cantidad_contratada, "precio_unitario": precio_unitario,
             "cantidad_ejecutada": cantidad_ejecutada}
    try:
        if unidad_medida not in UNIDADES_MEDIDA:
            raise HTTPException(status_code=422, detail="Unidad de medida no válida")
        actividades.actualizar_actividad(actividad_id, ActividadBase(**datos), session)
    except (ValidationError, HTTPException) as error:
        return templates.TemplateResponse(request, "actividades/nueva.html", {
            "contrato": contrato, "actividad": actividad, "unidades": UNIDADES_MEDIDA, "datos": datos,
            "errores": mensaje_de_error(error)}, status_code=422)
    return RedirectResponse(f"/contratos/{contrato_id}", status_code=303)


@router.post("/contratos/{contrato_id}/actividades/{actividad_id}/desactivar")
def desactivar_actividad(contrato_id: int, actividad_id: int, session: Session = Depends(get_session)):
    actividad_del_contrato(session, contrato_id, actividad_id)
    try:
        actividades.eliminar_actividad(actividad_id, session)
    except HTTPException as error:
        return volver_con_error(contrato_id, error)
    return RedirectResponse(f"/contratos/{contrato_id}", status_code=303)


# ---------------------------------- Cortes -----------------------------------

def corte_del_contrato(session: Session, contrato_id: int, corte_id: int) -> Corte:
    corte = obtener_o_404(session, Corte, corte_id)
    if corte.contrato_id != contrato_id:
        raise HTTPException(status_code=404, detail=f"Corte {corte_id} no existe en este contrato")
    return corte


def contexto_corte(session: Session, contrato: Contrato, datos: dict, errores=None) -> dict:
    siguiente = max((c.numero_corte for c in activos(session, Corte, contrato_id=contrato.id)), default=0) + 1
    return {"contrato": contrato, "estados": list(EstadoCorte), "datos": datos, "errores": errores,
            "actividades": activos(session, Actividad, contrato_id=contrato.id), "siguiente": siguiente}


@router.get("/contratos/{contrato_id}/cortes/nuevo", response_class=HTMLResponse)
def formulario_corte(request: Request, contrato_id: int, session: Session = Depends(get_session)):
    contrato = obtener_o_404(session, Contrato, contrato_id)
    return templates.TemplateResponse(request, "cortes/nuevo.html", contexto_corte(session, contrato, {}))


@router.post("/contratos/{contrato_id}/cortes/nuevo", response_class=HTMLResponse)
def guardar_corte(
    request: Request,
    contrato_id: int,
    numero_corte: int = Form(...),
    fecha_corte: date = Form(...),
    valor_bruto: int = Form(...),
    estado: EstadoCorte = Form(EstadoCorte.presentado),
    observaciones: Optional[str] = Form(None),
    actividades_ids: list[int] = Form([]),
    soporte: Optional[UploadFile] = File(None),
    session: Session = Depends(get_session),
):
    contrato = obtener_o_404(session, Contrato, contrato_id)
    datos = {"contrato_id": contrato_id, "numero_corte": numero_corte, "fecha_corte": fecha_corte,
             "valor_bruto": valor_bruto, "estado": estado, "observaciones": (observaciones or "").strip() or None}
    try:
        validado = CorteBase(**datos)
        cortes.revisar_datos(validado, session)
        archivo = leer_soporte(soporte) if soporte is not None and soporte.filename else None
        corte = Corte(**validado.model_dump())
        corte.actividades = cortes.revisar_actividades(corte, actividades_ids, session)
    except (ValidationError, HTTPException) as error:
        session.rollback()
        return templates.TemplateResponse(request, "cortes/nuevo.html", contexto_corte(
            session, contrato, {**datos, "actividades_ids": actividades_ids}, mensaje_de_error(error)),
            status_code=422)

    session.add(corte)
    session.commit()
    session.refresh(corte)

    if archivo is not None:
        corte.soporte_path = guardar_soporte(*archivo, corte.id)
        session.add(corte)
        session.commit()

    return RedirectResponse(f"/contratos/{contrato_id}", status_code=303)


@router.post("/contratos/{contrato_id}/cortes/{corte_id}/estado")
def cambiar_estado_corte(contrato_id: int, corte_id: int, estado: EstadoCorte = Form(...),
                         session: Session = Depends(get_session)):
    corte_del_contrato(session, contrato_id, corte_id)
    try:
        cortes.cambiar_estado(corte_id, estado, session)
    except HTTPException as error:
        return volver_con_error(contrato_id, error)
    return RedirectResponse(f"/contratos/{contrato_id}", status_code=303)


@router.post("/contratos/{contrato_id}/cortes/{corte_id}/soporte")
def subir_soporte_corte(contrato_id: int, corte_id: int, soporte: UploadFile = File(...),
                        session: Session = Depends(get_session)):
    corte = corte_del_contrato(session, contrato_id, corte_id)
    try:
        contenido, extension = leer_soporte(soporte)
        corte.soporte_path = guardar_soporte(contenido, extension, corte_id)
    except HTTPException as error:
        return volver_con_error(contrato_id, error)
    corte.actualizado_en = ahora()
    session.add(corte)
    session.commit()
    return RedirectResponse(f"/contratos/{contrato_id}", status_code=303)


@router.post("/contratos/{contrato_id}/cortes/{corte_id}/desactivar")
def desactivar_corte(contrato_id: int, corte_id: int, session: Session = Depends(get_session)):
    corte_del_contrato(session, contrato_id, corte_id)
    try:
        cortes.eliminar_corte(corte_id, session)
    except HTTPException as error:
        return volver_con_error(contrato_id, error)
    return RedirectResponse(f"/contratos/{contrato_id}", status_code=303)
