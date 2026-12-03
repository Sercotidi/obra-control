import os

from dotenv import load_dotenv
from fastapi import HTTPException
from sqlmodel import Session, SQLModel, create_engine

load_dotenv()

# Si no existe el .env, se usa SQLite local. En el despliegue se usa PostgreSQL remoto.
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///control.db")

# Render y otros proveedores entregan la URL como postgres://, pero SQLAlchemy necesita postgresql://
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

ES_SQLITE = DATABASE_URL.startswith("sqlite")
opciones = {"check_same_thread": False} if ES_SQLITE else {}

# pool_pre_ping revisa que la conexión siga viva antes de usarla (importante con una BD remota)
engine = create_engine(DATABASE_URL, connect_args=opciones, pool_pre_ping=not ES_SQLITE)


def nombre_motor() -> str:
    return "SQLite (local)" if ES_SQLITE else f"{engine.dialect.name} (servidor remoto)"


def crear_tablas():
    SQLModel.metadata.create_all(engine)


def get_session():
    with Session(engine) as session:
        yield session


def obtener_o_404(session: Session, modelo, id_: int):
    fila = session.get(modelo, id_)
    if fila is None:
        raise HTTPException(status_code=404, detail=f"{modelo.__name__} {id_} no existe")
    return fila
