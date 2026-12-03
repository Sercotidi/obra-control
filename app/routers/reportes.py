"""Reportes y estadísticas del sistema (dashboard HTML y API JSON)."""
from collections import defaultdict

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from sqlmodel import Session, select

from app.database import get_session
from app.models import Actividad, Contrato, Corte
from app.routers.web import templates
from app.utils.negociacion import prefiere_json, responder_json
from app.utils.referencias import TOLERANCIA, comparar_precios
from app.utils.terminos import EstadoCorte

router = APIRouter(tags=["Reportes"])


def calcular_reporte(session: Session) -> dict:
    """Calcula los indicadores a partir de los registros activos."""
    contratos = session.exec(select(Contrato).where(Contrato.activo == True)  # noqa: E712
                             .order_by(Contrato.numero_contrato)).all()
    ids = {c.id for c in contratos}
    actividades = [a for a in session.exec(select(Actividad).where(Actividad.activo == True)).all()  # noqa: E712
                   if a.contrato_id in ids]
    cortes = [c for c in session.exec(select(Corte).where(Corte.activo == True)).all()  # noqa: E712
              if c.contrato_id in ids]

    por_contrato = []
    for contrato in contratos:
        ejecutado = sum(a.valor_ejecutado for a in actividades if a.contrato_id == contrato.id)
        aprobado = sum(c.valor_bruto for c in cortes
                       if c.contrato_id == contrato.id and c.estado == EstadoCorte.aprobado)
        por_contrato.append({
            "id": contrato.id, "numero": contrato.numero_contrato, "obra": contrato.nombre_obra,
            "contratista": contrato.nombre_contratista, "valor": contrato.valor_contrato,
            "ejecutado": ejecutado, "aprobado": aprobado,
            "avance_obra": round(ejecutado * 100 / contrato.valor_contrato, 1),
            "avance_cobro": round(aprobado * 100 / contrato.valor_contrato, 1),
        })

    estados = {e.value: {"cantidad": 0, "valor": 0} for e in EstadoCorte}
    por_mes = defaultdict(int)
    for corte in cortes:
        estados[corte.estado.value]["cantidad"] += 1
        estados[corte.estado.value]["valor"] += corte.valor_bruto
        if corte.estado == EstadoCorte.aprobado:
            por_mes[corte.fecha_corte.strftime("%Y-%m")] += corte.valor_bruto

    contratistas = defaultdict(lambda: {"contratos": 0, "valor": 0})
    for contrato in contratos:
        contratistas[contrato.nombre_contratista]["contratos"] += 1
        contratistas[contrato.nombre_contratista]["valor"] += contrato.valor_contrato

    total_contratado = sum(c.valor_contrato for c in contratos)
    total_ejecutado = sum(f["ejecutado"] for f in por_contrato)
    total_aprobado = sum(f["aprobado"] for f in por_contrato)
    hallazgos = comparar_precios(actividades)
    numeros = {c.id: c.numero_contrato for c in contratos}
    for h in hallazgos:
        h["contrato"] = numeros.get(h["contrato_id"])

    return {
        "hallazgos": hallazgos,
        "tolerancia": TOLERANCIA,
        "totales": {
            "contratos": len(contratos), "actividades": len(actividades), "cortes": len(cortes),
            "contratado": total_contratado, "ejecutado": total_ejecutado, "aprobado": total_aprobado,
            "pendiente_cobro": max(total_ejecutado - total_aprobado, 0),
            "avance_obra": round(total_ejecutado * 100 / total_contratado, 1) if total_contratado else 0,
            "avance_cobro": round(total_aprobado * 100 / total_contratado, 1) if total_contratado else 0,
            "alertas_precio": sum(1 for h in hallazgos if h["alerta"]),
            "posible_sobrecosto": sum(h["sobrecosto"] for h in hallazgos if h["alerta"]),
        },
        "por_contrato": por_contrato,
        "cortes_por_estado": estados,
        "aprobado_por_mes": dict(sorted(por_mes.items())),
        "contratistas": sorted(({"nombre": n, **d} for n, d in contratistas.items()),
                               key=lambda f: f["valor"], reverse=True),
    }


@router.get("/api/reportes/resumen")
def reporte_json(session: Session = Depends(get_session)):
    """Indicadores generales: valores contratados, ejecutados, cobrados y cortes por estado."""
    return calcular_reporte(session)


@router.get("/reportes", response_class=HTMLResponse, include_in_schema=False)
def reporte_html(request: Request, session: Session = Depends(get_session)):
    reporte = calcular_reporte(session)
    if prefiere_json(request):
        return responder_json(reporte)
    return templates.TemplateResponse(request, "reportes.html", {"reporte": reporte})
