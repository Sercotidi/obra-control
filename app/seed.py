"""Datos de ejemplo realistas para demostrar el sistema.

Uso:  python -m app.seed
También se cargan solos al iniciar si CARGAR_DATOS_DEMO=true y la base está vacía.
"""
from datetime import date

from sqlmodel import Session, select

from app.models import Actividad, Contrato, Corte
from app.utils.terminos import EstadoCorte

CONTRATOS = [
    {
        "contrato": dict(numero_contrato="OC-2026-001", nombre_obra="Torre Residencial Mirador de Suba",
                         empresa_cliente="Constructora Bolívar S.A.", nombre_contratista="Estructuras Andinas S.A.S.",
                         fecha_inicio=date(2026, 2, 2), fecha_fin=date(2026, 11, 30), valor_contrato=480_000_000),
        "actividades": [
            dict(nombre_actividad="Concreto para placas de entrepiso", unidad_medida="m3",
                 cantidad_contratada=520, precio_unitario=480_000, cantidad_ejecutada=390),
            dict(nombre_actividad="Acero de refuerzo 60.000 PSI", unidad_medida="kg",
                 cantidad_contratada=28_000, precio_unitario=5_200, cantidad_ejecutada=21_500),
            dict(nombre_actividad="Formaleta para columnas", unidad_medida="m2",
                 cantidad_contratada=1_800, precio_unitario=32_000, cantidad_ejecutada=1_250),
        ],
        "cortes": [
            dict(numero_corte=1, fecha_corte=date(2026, 3, 31), valor_bruto=95_000_000, estado=EstadoCorte.aprobado,
                 observaciones="Placas de los pisos 1 a 4", actividades=[0, 1]),
            dict(numero_corte=2, fecha_corte=date(2026, 5, 29), valor_bruto=110_000_000, estado=EstadoCorte.aprobado,
                 observaciones="Placas de los pisos 5 a 9 y columnas", actividades=[0, 1, 2]),
            dict(numero_corte=3, fecha_corte=date(2026, 7, 31), valor_bruto=88_000_000,
                 estado=EstadoCorte.presentado, observaciones="Pendiente revisión de interventoría",
                 actividades=[0, 2]),
        ],
    },
    {
        "contrato": dict(numero_contrato="OC-2026-002", nombre_obra="Centro Comercial Plaza Fontibón",
                         empresa_cliente="Amarilo S.A.S.", nombre_contratista="Mampostería y Acabados Ltda.",
                         fecha_inicio=date(2026, 3, 16), fecha_fin=date(2026, 12, 18), valor_contrato=185_000_000),
        "actividades": [
            dict(nombre_actividad="Muro en bloque de arcilla N.º 5", unidad_medida="m2",
                 cantidad_contratada=3_200, precio_unitario=38_500, cantidad_ejecutada=2_100),
            dict(nombre_actividad="Pañete liso sobre muros", unidad_medida="m2",
                 cantidad_contratada=2_400, precio_unitario=19_000, cantidad_ejecutada=900),
        ],
        "cortes": [
            dict(numero_corte=1, fecha_corte=date(2026, 5, 15), valor_bruto=48_000_000, estado=EstadoCorte.aprobado,
                 observaciones="Mampostería del sótano y primer piso", actividades=[0]),
            dict(numero_corte=2, fecha_corte=date(2026, 7, 15), valor_bruto=41_000_000,
                 estado=EstadoCorte.rechazado, observaciones="Cantidades de pañete sin verificar", actividades=[1]),
            dict(numero_corte=3, fecha_corte=date(2026, 8, 14), valor_bruto=36_500_000,
                 estado=EstadoCorte.presentado, observaciones="Se corrigieron las cantidades", actividades=[0, 1]),
        ],
    },
    {
        "contrato": dict(numero_contrato="OC-2026-003", nombre_obra="Colegio Distrital La Esperanza",
                         empresa_cliente="Secretaría de Educación de Bogotá",
                         nombre_contratista="Instalaciones Eléctricas del Centro S.A.S.",
                         fecha_inicio=date(2026, 4, 6), fecha_fin=date(2026, 10, 30), valor_contrato=96_000_000),
        "actividades": [
            dict(nombre_actividad="Salida eléctrica para tomacorriente", unidad_medida="und",
                 cantidad_contratada=640, precio_unitario=85_000, cantidad_ejecutada=410),
            dict(nombre_actividad="Tablero de distribución trifásico", unidad_medida="und",
                 cantidad_contratada=6, precio_unitario=3_900_000, cantidad_ejecutada=4),
        ],
        "cortes": [
            dict(numero_corte=1, fecha_corte=date(2026, 6, 30), valor_bruto=32_000_000, estado=EstadoCorte.aprobado,
                 observaciones="Bloques A y B", actividades=[0, 1]),
        ],
    },
    {
        "contrato": dict(numero_contrato="OC-2026-004", nombre_obra="Parque Industrial Siberia Etapa II",
                         empresa_cliente="Grupo Inmobiliario Prados S.A.",
                         nombre_contratista="Pisos Industriales de Colombia S.A.S.",
                         fecha_inicio=date(2026, 6, 1), fecha_fin=date(2027, 2, 26), valor_contrato=310_000_000),
        "actividades": [
            dict(nombre_actividad="Piso en concreto endurecido", unidad_medida="m2",
                 cantidad_contratada=6_500, precio_unitario=36_000, cantidad_ejecutada=1_900),
            dict(nombre_actividad="Junta de dilatación con sello", unidad_medida="ml",
                 cantidad_contratada=2_200, precio_unitario=18_500, cantidad_ejecutada=600),
        ],
        "cortes": [
            dict(numero_corte=1, fecha_corte=date(2026, 8, 31), valor_bruto=62_000_000,
                 estado=EstadoCorte.presentado, observaciones="Nave 1 terminada", actividades=[0, 1]),
        ],
    },
]


def cargar_datos_demo(session: Session) -> bool:
    """Carga los datos de ejemplo solo si no hay contratos. Devuelve True si cargó algo."""
    if session.exec(select(Contrato)).first() is not None:
        return False
    for bloque in CONTRATOS:
        contrato = Contrato(**bloque["contrato"])
        actividades = [Actividad(**a, contrato=contrato) for a in bloque["actividades"]]
        for datos in bloque["cortes"]:
            campos = {k: v for k, v in datos.items() if k != "actividades"}
            Corte(**campos, contrato=contrato, actividades=[actividades[i] for i in datos["actividades"]])
        session.add(contrato)
    session.commit()
    return True


if __name__ == "__main__":
    from app.database import crear_tablas, engine

    crear_tablas()
    with Session(engine) as sesion:
        print("Datos de ejemplo cargados" if cargar_datos_demo(sesion) else "La base ya tiene datos, no se cargó nada")
