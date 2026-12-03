import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine

from app.database import get_session
from app.main import app

CONTRATO = {"numero_contrato": "C-001", "nombre_obra": "Campus FUCS", "empresa_cliente": "Cliente SA",
            "nombre_contratista": "Muros Ltda", "fecha_inicio": "2026-01-01", "fecha_fin": "2026-12-31",
            "valor_contrato": 5000000}
ACTIVIDAD = {"contrato_id": 1, "nombre_actividad": "Muro", "unidad_medida": "und",
             "cantidad_contratada": 5, "precio_unitario": 1000000}
CORTE = {"contrato_id": 1, "numero_corte": 1, "fecha_corte": "2026-03-01", "valor_bruto": 2000000}
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 20


@pytest.fixture
def client(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'prueba.db'}", connect_args={"check_same_thread": False})
    SQLModel.metadata.create_all(engine)

    def sesion_de_prueba():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = sesion_de_prueba
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_crud_contrato(client):
    r = client.post("/api/contratos", json=CONTRATO)
    assert r.status_code == 201 and r.json()["id"] == 1 and r.json()["activo"] is True
    assert client.get("/api/contratos/1").json()["numero_contrato"] == "C-001"
    r = client.put("/api/contratos/1", json={**CONTRATO, "nombre_obra": "Campus nuevo"})
    assert r.json()["nombre_obra"] == "Campus nuevo"
    assert client.delete("/api/contratos/1").status_code == 200


def test_id_que_no_existe_da_404(client):
    assert client.get("/api/contratos/99").status_code == 404
    assert client.put("/api/contratos/99", json=CONTRATO).status_code == 404
    assert client.delete("/api/contratos/99").status_code == 404
    assert client.get("/api/actividades/99").status_code == 404
    assert client.get("/api/cortes/99").status_code == 404
    assert client.get("/api/contratos").status_code == 200


def test_datos_invalidos_dan_422(client):
    assert client.post("/api/contratos", json={**CONTRATO, "valor_contrato": -5}).status_code == 422
    assert client.post("/api/contratos", json={**CONTRATO, "fecha_fin": "2020-01-01"}).status_code == 422


def test_numero_de_contrato_repetido_da_409(client):
    client.post("/api/contratos", json=CONTRATO)
    assert client.post("/api/contratos", json=CONTRATO).status_code == 409


def test_filtros_de_contratos(client):
    client.post("/api/contratos", json=CONTRATO)
    client.post("/api/contratos", json={**CONTRATO, "numero_contrato": "C-002", "nombre_contratista": "Pisos SAS"})
    assert len(client.get("/api/contratos").json()) == 2
    assert len(client.get("/api/contratos", params={"nombre_contratista": "Pisos"}).json()) == 1


def test_busqueda_por_numero_de_contrato(client):
    client.post("/api/contratos", json=CONTRATO)
    assert client.get("/api/contratos/numero/C-001").json()["nombre_obra"] == "Campus FUCS"
    assert client.get("/api/contratos/numero/ZZZ").status_code == 404


def test_historico_con_campo_activo(client):
    client.post("/api/contratos", json=CONTRATO)
    client.delete("/api/contratos/1")
    assert client.get("/api/contratos", params={"activo": True}).json() == []
    inactivos = client.get("/api/contratos", params={"activo": False}).json()
    assert len(inactivos) == 1 and inactivos[0]["activo"] is False
    assert client.get("/api/contratos/1").status_code == 200


def test_crud_actividad_y_filtros(client):
    assert client.post("/api/actividades", json=ACTIVIDAD).status_code == 404
    client.post("/api/contratos", json=CONTRATO)
    assert client.post("/api/actividades", json=ACTIVIDAD).status_code == 201
    assert client.get("/api/actividades/1").json()["nombre_actividad"] == "Muro"
    assert len(client.get("/api/actividades", params={"contrato_id": 1}).json()) == 1
    assert len(client.get("/api/actividades", params={"nombre_actividad": "Piso"}).json()) == 0
    r = client.put("/api/actividades/1", json={**ACTIVIDAD, "cantidad_ejecutada": 2})
    assert r.json()["cantidad_ejecutada"] == 2


def test_actividad_ejecutada_no_supera_contratada(client):
    client.post("/api/contratos", json=CONTRATO)
    assert client.post("/api/actividades", json={**ACTIVIDAD, "cantidad_ejecutada": 9}).status_code == 422


def test_no_elimina_actividad_con_avance(client):
    client.post("/api/contratos", json=CONTRATO)
    client.post("/api/actividades", json={**ACTIVIDAD, "cantidad_ejecutada": 2})
    assert client.delete("/api/actividades/1").status_code == 409


def test_elimina_actividad_sin_avance(client):
    client.post("/api/contratos", json=CONTRATO)
    client.post("/api/actividades", json=ACTIVIDAD)
    assert client.delete("/api/actividades/1").status_code == 200
    assert client.get("/api/actividades/1").json()["activo"] is False


def test_crud_corte_y_filtros(client):
    client.post("/api/contratos", json=CONTRATO)
    assert client.post("/api/cortes", json=CORTE).json()["estado"] == "presentado"
    assert client.post("/api/cortes", json=CORTE).status_code == 409
    assert client.post("/api/cortes", json={**CORTE, "numero_corte": 2, "valor_bruto": 99999999}).status_code == 409
    client.put("/api/cortes/1", json={**CORTE, "estado": "aprobado"})
    assert len(client.get("/api/cortes", params={"estado": "aprobado"}).json()) == 1
    assert client.get("/api/cortes", params={"estado": "rechazado"}).json() == []
    assert client.get("/api/cortes", params={"estado": "inventado"}).status_code == 422


def test_reglas_de_cortes_aprobados(client):
    client.post("/api/contratos", json=CONTRATO)
    client.post("/api/cortes", json={**CORTE, "estado": "aprobado"})
    assert client.put("/api/cortes/1", json=CORTE).status_code == 409
    assert client.delete("/api/cortes/1").status_code == 409


def test_no_elimina_contrato_con_cortes_activos(client):
    client.post("/api/contratos", json=CONTRATO)
    client.post("/api/cortes", json=CORTE)
    assert client.delete("/api/contratos/1").status_code == 409
    client.delete("/api/cortes/1")
    assert client.delete("/api/contratos/1").status_code == 200


def test_pagina_que_muestra_la_base_de_datos(client):
    client.post("/api/contratos", json=CONTRATO)
    r = client.get("/base-de-datos")
    assert r.status_code == 200
    assert "Muros Ltda" in r.text and "Tabla contrato (1 registros)" in r.text


def test_guarda_fecha_de_creacion_y_actualizacion(client):
    r = client.post("/api/contratos", json=CONTRATO)
    assert r.json()["creado_en"] is not None and r.json()["actualizado_en"] is None
    r = client.put("/api/contratos/1", json={**CONTRATO, "nombre_obra": "Campus nuevo"})
    assert r.json()["actualizado_en"] is not None


def test_subir_soporte_de_corte(client):
    client.post("/api/contratos", json=CONTRATO)
    client.post("/api/cortes", json=CORTE)
    r = client.post("/api/cortes/1/soporte", files={"archivo": ("acta.pdf", b"%PDF-prueba", "application/pdf")})
    assert r.status_code == 200 and r.json()["soporte_path"].startswith("/soportes/corte_1_")
    assert client.get(r.json()["soporte_path"]).status_code == 200
    malo = client.post("/api/cortes/1/soporte", files={"archivo": ("virus.exe", b"x", "application/octet-stream")})
    assert malo.status_code == 422


def test_paginas_web_cargan(client):
    assert "ObraControl" in client.get("/").text
    assert client.get("/contratos").status_code == 200
    assert client.get("/contratos/nuevo").status_code == 200


def test_crear_contrato_desde_formulario(client):
    r = client.post("/contratos/nuevo", data=CONTRATO, follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/contratos/1"
    detalle = client.get("/contratos/1")
    assert "Campus FUCS" in detalle.text and "$\u00a05.000.000" in detalle.text


def test_formulario_muestra_errores(client):
    r = client.post("/contratos/nuevo", data={**CONTRATO, "fecha_fin": "2020-01-01"})
    assert r.status_code == 422 and "fecha_fin no puede ser anterior" in r.text


def test_actividad_y_corte_desde_formulario(client):
    client.post("/contratos/nuevo", data=CONTRATO)
    datos_actividad = {k: v for k, v in ACTIVIDAD.items() if k != "contrato_id"}
    assert client.post("/contratos/1/actividades/nueva", data=datos_actividad, follow_redirects=False).status_code == 303
    datos_corte = {k: v for k, v in CORTE.items() if k != "contrato_id"}
    r = client.post("/contratos/1/cortes/nuevo", data={**datos_corte, "estado": "aprobado", "actividades_ids": [1]},
                    files={"soporte": ("acta.png", PNG, "image/png")}, follow_redirects=False)
    assert r.status_code == 303
    detalle = client.get("/contratos/1").text
    assert "Muro" in detalle and "aprobado" in detalle and "40%" in detalle
    assert [a["id"] for a in client.get("/api/cortes/1/actividades").json()] == [1]


def test_buscador_y_pagina_404(client):
    client.post("/api/contratos", json=CONTRATO)
    r = client.get("/contratos/buscar", params={"q": "C-001"}, follow_redirects=False)
    assert r.headers["location"] == "/contratos/1"
    no_existe = client.get("/contratos/buscar", params={"q": "ZZZ"})
    assert no_existe.status_code == 200 and "No encontramos resultados" in no_existe.text
    assert client.get("/contratos/999").status_code == 404 and "No encontramos" in client.get("/contratos/999").text
    assert client.get("/api/contratos/99").json()["detail"] == "Contrato 99 no existe"


def test_desactivar_desde_la_web_respeta_reglas(client):
    client.post("/api/contratos", json=CONTRATO)
    client.post("/api/cortes", json=CORTE)
    r = client.post("/contratos/1/desactivar")
    assert "cortes activos" in r.text
    client.delete("/api/cortes/1")
    client.post("/contratos/1/desactivar")
    assert client.get("/api/contratos/1").json()["activo"] is False


def test_busqueda_parcial_por_obra_contratista_y_actividad(client):
    client.post("/api/contratos", json=CONTRATO)
    client.post("/api/contratos", json={**CONTRATO, "numero_contrato": "C-002", "nombre_obra": "Hospital Norte",
                                        "nombre_contratista": "Pisos SAS"})
    client.post("/api/actividades", json={**ACTIVIDAD, "contrato_id": 2, "nombre_actividad": "Enchape de baños"})
    r = client.get("/contratos/buscar", params={"q": "hospital"})
    assert r.status_code == 200 and "Hospital Norte" in r.text and "Campus FUCS" not in r.text
    assert "Pisos SAS" in client.get("/contratos/buscar", params={"q": "pisos"}).text
    assert "Enchape de baños" in client.get("/contratos/buscar", params={"q": "enchape"}).text


def test_suma_de_cortes_no_supera_el_contrato(client):
    client.post("/api/contratos", json=CONTRATO)
    assert client.post("/api/cortes", json={**CORTE, "valor_bruto": 4000000}).status_code == 201
    r = client.post("/api/cortes", json={**CORTE, "numero_corte": 2, "valor_bruto": 1500000})
    assert r.status_code == 409 and "Saldo disponible: 1.000.000" in r.json()["detail"]
    # Un corte rechazado no cuenta dentro de lo cobrado
    assert client.post("/api/cortes", json={**CORTE, "numero_corte": 2, "valor_bruto": 1500000,
                                            "estado": "rechazado"}).status_code == 201
    assert client.patch("/api/cortes/2/estado", params={"estado": "presentado"}).status_code == 409


def test_fecha_de_corte_antes_del_contrato_da_422(client):
    client.post("/api/contratos", json=CONTRATO)
    assert client.post("/api/cortes", json={**CORTE, "fecha_corte": "2025-12-01"}).status_code == 422


def test_actividades_no_superan_el_valor_del_contrato(client):
    client.post("/api/contratos", json=CONTRATO)
    assert client.post("/api/actividades", json={**ACTIVIDAD, "cantidad_contratada": 6}).status_code == 409
    assert client.post("/api/actividades", json=ACTIVIDAD).status_code == 201
    # Al editar, la misma actividad no cuenta dos veces
    assert client.put("/api/actividades/1", json={**ACTIVIDAD, "cantidad_ejecutada": 1}).status_code == 200
    # El contrato no puede quedar valiendo menos que sus actividades
    assert client.put("/api/contratos/1", json={**CONTRATO, "valor_contrato": 1000}).status_code == 409


def test_relacion_muchos_a_muchos_entre_cortes_y_actividades(client):
    client.post("/api/contratos", json=CONTRATO)
    client.post("/api/contratos", json={**CONTRATO, "numero_contrato": "C-002"})
    client.post("/api/actividades", json={**ACTIVIDAD, "cantidad_contratada": 2})
    client.post("/api/actividades", json={**ACTIVIDAD, "cantidad_contratada": 2, "nombre_actividad": "Piso"})
    client.post("/api/actividades", json={**ACTIVIDAD, "contrato_id": 2})
    client.post("/api/cortes", json=CORTE)
    client.post("/api/cortes", json={**CORTE, "numero_corte": 2, "valor_bruto": 1000000})
    assert len(client.put("/api/cortes/1/actividades", json=[1, 2]).json()) == 2
    assert len(client.put("/api/cortes/2/actividades", json=[1]).json()) == 1
    # Una actividad de otro contrato no se puede cobrar en este corte
    assert client.put("/api/cortes/1/actividades", json=[3]).status_code == 409
    # Una actividad incluida en un corte no se puede eliminar
    assert client.delete("/api/actividades/1").status_code == 409


def test_soporte_valida_contenido_y_tamano(client):
    client.post("/api/contratos", json=CONTRATO)
    client.post("/api/cortes", json=CORTE)
    falso = client.post("/api/cortes/1/soporte", files={"archivo": ("foto.png", b"no soy imagen", "image/png")})
    assert falso.status_code == 422
    grande = client.post("/api/cortes/1/soporte",
                         files={"archivo": ("acta.pdf", b"%PDF" + b"0" * (5 * 1024 * 1024), "application/pdf")})
    assert grande.status_code == 422
    assert client.post("/api/cortes/1/soporte", files={"archivo": ("foto.png", PNG, "image/png")}).status_code == 200
    assert "soporte-miniatura" in client.get("/contratos/1").text


def test_formularios_muestran_errores_en_espanol(client):
    r = client.post("/contratos/nuevo", data={**CONTRATO, "nombre_obra": "AB"})
    assert r.status_code == 422 and "Nombre de la obra: debe tener al menos 3 caracteres" in r.text


def test_editar_contrato_y_actividad_desde_la_web(client):
    client.post("/api/contratos", json=CONTRATO)
    client.post("/api/actividades", json=ACTIVIDAD)
    assert client.get("/contratos/1/editar").status_code == 200
    r = client.post("/contratos/1/editar", data={**CONTRATO, "nombre_obra": "Campus editado"}, follow_redirects=False)
    assert r.status_code == 303 and client.get("/api/contratos/1").json()["nombre_obra"] == "Campus editado"
    datos = {k: v for k, v in ACTIVIDAD.items() if k != "contrato_id"}
    r = client.post("/contratos/1/actividades/1/editar", data={**datos, "cantidad_ejecutada": 3}, follow_redirects=False)
    assert r.status_code == 303 and client.get("/api/actividades/1").json()["cantidad_ejecutada"] == 3
    r = client.post("/contratos/1/actividades/1/editar", data={**datos, "cantidad_ejecutada": 9})
    assert r.status_code == 422 and "no puede superar" in r.text


def test_reportes_con_datos_de_ejemplo(client):
    from app.database import get_session
    from app.seed import cargar_datos_demo

    sesion = next(app.dependency_overrides[get_session]())
    assert cargar_datos_demo(sesion) is True
    assert cargar_datos_demo(sesion) is False  # no duplica si ya hay datos
    resumen = client.get("/api/reportes/resumen").json()
    assert resumen["totales"]["contratos"] == 4 and resumen["cortes_por_estado"]["aprobado"]["cantidad"] == 4
    pagina = client.get("/reportes")
    assert pagina.status_code == 200 and "grafica-contratos" in pagina.text and "OC-2026-001" in pagina.text


def test_negociacion_de_contenido_html_o_json(client):
    client.post("/api/contratos", json=CONTRATO)
    html = client.get("/contratos/1", headers={"Accept": "text/html"})
    assert html.headers["content-type"].startswith("text/html")
    datos = client.get("/contratos/1", headers={"Accept": "application/json"})
    assert datos.headers["content-type"] == "application/json" and datos.json()["contrato"]["numero_contrato"] == "C-001"
    assert client.get("/contratos", params={"formato": "json"}).json()[0]["id"] == 1
    assert "totales" in client.get("/reportes", headers={"Accept": "application/json"}).json()
    no_existe = client.get("/contratos/99", headers={"Accept": "application/json"})
    assert no_existe.status_code == 404 and no_existe.json()["detail"] == "Contrato 99 no existe"


def test_hallazgos_contra_precios_de_referencia(client):
    from app.database import get_session
    from app.seed import cargar_datos_demo

    cargar_datos_demo(next(app.dependency_overrides[get_session]()))
    reporte = client.get("/api/reportes/resumen").json()
    muro = next(h for h in reporte["hallazgos"] if h["actividad"].startswith("Muro en bloque"))
    assert muro["precio_referencia"] == 34000 and muro["alerta"] is True
    assert reporte["totales"]["alertas_precio"] >= 1
    assert "Hallazgos" in client.get("/reportes").text
