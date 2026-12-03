import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlmodel import Session
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.database import crear_tablas, engine
from app.routers import actividades, contratos, cortes, reportes, vista, web
from app.seed import cargar_datos_demo
from app.utils.archivos import CARPETA_SOPORTES
from app.utils.negociacion import prefiere_json


@asynccontextmanager
async def lifespan(app: FastAPI):
    crear_tablas()
    if os.getenv("CARGAR_DATOS_DEMO", "false").lower() == "true":
        with Session(engine) as session:
            cargar_datos_demo(session)
    yield


app = FastAPI(
    title="ObraControl",
    description="API para gestionar contratos de obra, sus actividades y los cortes de cobro. "
                "Incluye reglas de negocio, soportes de cortes y reportes.",
    version="2.1.0",
    lifespan=lifespan,
)

app.mount("/soportes", StaticFiles(directory=CARPETA_SOPORTES), name="soportes")

app.include_router(web.router)
app.include_router(contratos.router)
app.include_router(actividades.router)
app.include_router(cortes.router)
app.include_router(reportes.router)
app.include_router(vista.router)


@app.exception_handler(StarletteHTTPException)
async def manejar_errores(request: Request, exc: StarletteHTTPException):
    # Negociación de contenido: HTML para el navegador, JSON para la API y otros clientes
    es_api = request.url.path.startswith("/api") or prefiere_json(request)
    if exc.status_code == 404 and not es_api:
        return web.templates.TemplateResponse(request, "404.html", {"detalle": exc.detail}, status_code=404)
    return JSONResponse(
        status_code=exc.status_code,
        content={"mensaje": "Algo falló en la solicitud", "detail": exc.detail, "ruta": request.url.path},
    )
