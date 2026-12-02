from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.database import crear_tablas
from app.routers import actividades, contratos, cortes, vista, web
from app.utils.archivos import CARPETA_SOPORTES


@asynccontextmanager
async def lifespan(app: FastAPI):
    crear_tablas()
    yield


app = FastAPI(
    title="ObraControl",
    description="Contratos, actividades y cortes de obra",
    version="2.0.0",
    lifespan=lifespan,
)

app.mount("/soportes", StaticFiles(directory=CARPETA_SOPORTES), name="soportes")

app.include_router(web.router)
app.include_router(contratos.router)
app.include_router(actividades.router)
app.include_router(cortes.router)
app.include_router(vista.router)


@app.exception_handler(StarletteHTTPException)
async def manejar_errores(request: Request, exc: StarletteHTTPException):
    es_api = request.url.path.startswith("/api")
    if exc.status_code == 404 and not es_api:
        return web.templates.TemplateResponse(request, "404.html", {"detalle": exc.detail}, status_code=404)
    return JSONResponse(
        status_code=exc.status_code,
        content={"mensaje": "Algo falló en la solicitud", "detail": exc.detail, "ruta": request.url.path},
    )
