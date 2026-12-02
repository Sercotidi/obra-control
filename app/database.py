import os

from dotenv import load_dotenv
from fastapi import HTTPException
from sqlmodel import Session, SQLModel, create_engine

load_dotenv()

# Si no existe el .env, se usa SQLite
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///control.db")

opciones = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=opciones)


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
