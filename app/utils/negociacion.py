"""Negociación de contenido: la misma ruta responde HTML a un navegador y JSON a otro cliente.

Un navegador envía "Accept: text/html". Un cliente como curl, Postman o una app
móvil puede pedir "Accept: application/json" (o agregar ?formato=json a la URL)
y recibe los mismos datos en JSON.
"""
from fastapi import Request
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse


def prefiere_json(request: Request) -> bool:
    if request.query_params.get("formato") == "json":
        return True
    accept = request.headers.get("accept", "")
    return "application/json" in accept and "text/html" not in accept


def responder_json(datos, status_code: int = 200) -> JSONResponse:
    return JSONResponse(jsonable_encoder(datos), status_code=status_code)
