# 🏗️ ObraControl

**Aplicación web y API para la gestión de contratos de obra, actividades y cortes de cobro.**

Desarrollada con **FastAPI, SQLModel, Jinja2 y Bulma** para la materia de Desarrollo de Software (profesor SIGMOTOA).

[![FastAPI](https://img.shields.io/badge/FastAPI-005571?style=for-the-badge&logo=fastapi)](https://fastapi.tiangolo.com/)
[![SQLModel](https://img.shields.io/badge/SQLModel-FF6B6B?style=for-the-badge)](https://sqlmodel.tiangolo.com/)
[![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org/)
[![Bulma](https://img.shields.io/badge/Bulma-00D1B2?style=for-the-badge&logo=bulma&logoColor=white)](https://bulma.io/)
[![SQLite](https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white)](https://sqlite.org/)

---

## 🎯 ¿Qué hace?

Permite a una constructora administrar sus contratos con subcontratistas, registrar las actividades ejecutadas y gestionar los cortes de cobro por los trabajos realizados, ya sea desde **páginas web** o desde la **API**.

| 📑 Contratos | 🧱 Actividades | 💰 Cortes |
|---|---|---|
| Datos y valores de la obra | Cantidades y precios | Solicitudes de cobro, estados y soportes |

### ✨ Características

- 🖥️ **Interfaz web** con plantillas Jinja2 y Bulma (inicio, lista, detalle y formularios).
- 📡 **API REST** separada en `/api` con documentación automática en `/docs`.
- 🔎 **Buscador** de contratos por número en la barra de navegación.
- 📎 **Soportes de cortes:** se puede subir el acta o foto (JPG, PNG o PDF).
- 📊 **Avance del contrato:** valor ejecutado, cortes aprobados y porcentaje cobrado.
- 🕒 **Fechas de registro:** cada registro guarda cuándo se creó y cuándo se actualizó.
- 📚 **Borrado lógico:** los registros se desactivan y quedan en el histórico.
- ⚙️ **Configuración con `.env`:** se puede cambiar la base de datos sin tocar el código.
- 🚧 **Página 404 propia** para la web y errores en JSON para la API.

## 🚀 Versiones del proyecto

| Versión | Nombre | Descripción | Estado |
|---|---|---|---|
| **v1.0.0** | 📡 **API** | CRUD de contratos, actividades y cortes con SQLModel + SQLite | ✅ Completado |
| **v2.0.0** | 🖥️ **Web** | Páginas con Jinja2 + Bulma, soportes, fechas de registro y `.env` | ✅ **Actual** |
| **v2.1.0** | ✏️ **Edición web** | Editar actividades y cambiar estado de cortes desde la página | 💡 Futuro |
| **v3.0.0** | 👥 **Usuarios** | Inicio de sesión y roles (residente, interventor) | 💡 Futuro |

## 🏗️ Arquitectura

```mermaid
graph TB
    A[👤 Usuario] --> B[🌐 FastAPI]
    B --> C[🖥️ Páginas web<br/>routers/web.py]
    B --> D[📡 API /api<br/>contratos · actividades · cortes]
    C --> E[🎨 Templates Jinja2 + Bulma]
    C --> D
    D --> F[🗃️ SQLModel]
    F --> G[(SQLite control.db)]
    B --> H[📎 Carpeta soportes/]
```

Las páginas web reutilizan las mismas reglas de negocio de la API (las funciones `revisar_datos`), así no se repite la lógica.

## 🚀 Instalación y ejecución

```bash
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Linux/Mac
pip install -r requirements.txt
uvicorn app.main:app --reload
```

**Opcional:** copiar `.env.example` como `.env` para cambiar la base de datos. Si no existe el `.env`, se usa SQLite (`control.db`).

### 🔗 Accesos

| Recurso | En línea (Render) | En tu computador |
|---|---|---|
| 🖥️ Página web | https://obra-control-3euq.onrender.com/ | http://127.0.0.1:8000/ |
| 📘 Documentación de la API | https://obra-control-3euq.onrender.com/docs | http://127.0.0.1:8000/docs |
| 🗄️ Base de datos visual | https://obra-control-3euq.onrender.com/base-de-datos | http://127.0.0.1:8000/base-de-datos |
| 🧪 Pruebas automáticas | — | `python -m pytest -q` |

## 📂 Estructura del proyecto

```text
ObraControl/
├── app/
│   ├── main.py              # Inicio de la app, manejo de errores y archivos estáticos
│   ├── database.py          # Conexión (lee DATABASE_URL del .env)
│   ├── models.py            # Modelos de datos
│   ├── routers/
│   │   ├── contratos.py     # API /api/contratos
│   │   ├── actividades.py   # API /api/actividades
│   │   ├── cortes.py        # API /api/cortes (+ subir soporte)
│   │   ├── web.py           # Páginas web
│   │   └── vista.py         # Vista rápida de las tablas
│   ├── templates/
│   │   ├── base.html        # Plantilla base
│   │   ├── inicio.html
│   │   ├── 404.html
│   │   ├── includes/        # navbar, footer y tarjeta de contrato
│   │   ├── contratos/       # lista, detalle y formulario
│   │   ├── actividades/     # formulario
│   │   └── cortes/          # formulario con soporte
│   └── utils/
│       ├── terminos.py      # Enums y listas fijas (estados, unidades)
│       └── archivos.py      # Guardar soportes de los cortes
├── soportes/                # Archivos subidos (no se suben a Git)
├── tests/
│   └── test_api.py          # Pruebas de la API y de la web
├── .env.example
├── requirements.txt
└── README.md
```

## 🗃️ Modelos de datos

```mermaid
erDiagram
    CONTRATO ||--o{ ACTIVIDAD : tiene
    CONTRATO ||--o{ CORTE : tiene
    CONTRATO {
        int id PK
        string numero_contrato
        string nombre_obra
        string empresa_cliente
        string nombre_contratista
        date fecha_inicio
        date fecha_fin
        int valor_contrato
        bool activo
        datetime creado_en
        datetime actualizado_en
    }
    ACTIVIDAD {
        int id PK
        int contrato_id FK
        string nombre_actividad
        string unidad_medida
        float cantidad_contratada
        int precio_unitario
        float cantidad_ejecutada
        bool activo
        datetime creado_en
        datetime actualizado_en
    }
    CORTE {
        int id PK
        int contrato_id FK
        int numero_corte
        date fecha_corte
        int valor_bruto
        string estado
        string observaciones
        string soporte_path
        bool activo
        datetime creado_en
        datetime actualizado_en
    }
```

| Estado del corte | Color en la web |
|---|---|
| `presentado` | 🟡 Amarillo |
| `aprobado` | 🟢 Verde |
| `rechazado` | 🔴 Rojo |

Unidades de medida del formulario: `m2` · `m3` · `ml` · `und` · `kg` · `gl`.

## 🔌 Endpoints de la API

| Método | Ruta | Función |
|---|---|---|
| `POST` | `/api/contratos` | Crear contrato |
| `GET` | `/api/contratos` | Listar y filtrar |
| `GET` | `/api/contratos/{id}` | Consultar contrato |
| `GET` | `/api/contratos/numero/{numero}` | Buscar por número |
| `PUT` | `/api/contratos/{id}` | Actualizar contrato |
| `DELETE` | `/api/contratos/{id}` | Desactivar contrato |
| `POST` | `/api/actividades` | Crear actividad |
| `GET` | `/api/actividades` | Listar y filtrar |
| `GET` | `/api/actividades/{id}` | Consultar actividad |
| `PUT` | `/api/actividades/{id}` | Actualizar actividad |
| `DELETE` | `/api/actividades/{id}` | Desactivar actividad |
| `POST` | `/api/cortes` | Crear corte |
| `GET` | `/api/cortes` | Listar y filtrar |
| `GET` | `/api/cortes/{id}` | Consultar corte |
| `PUT` | `/api/cortes/{id}` | Actualizar corte |
| `DELETE` | `/api/cortes/{id}` | Desactivar corte |
| `POST` | `/api/cortes/{id}/soporte` | Subir acta o foto del corte |

## 🖥️ Páginas web

| Ruta | Descripción |
|---|---|
| `/` | Inicio con el resumen de registros activos |
| `/contratos` | Lista de contratos (activos o todos) |
| `/contratos/nuevo` | Formulario de nuevo contrato |
| `/contratos/{id}` | Detalle: actividades, cortes y avance |
| `/contratos/{id}/actividades/nueva` | Formulario de actividad |
| `/contratos/{id}/cortes/nuevo` | Formulario de corte con soporte |
| `/contratos/buscar?q=...` | Buscador por número de contrato |
| `/base-de-datos` | Ver las tablas tal como están en la base |

## ⚙️ Reglas de negocio

- 📚 **Histórico:** los registros se desactivan sin borrar su historial.
- 🔒 **Protección:** no se eliminan contratos con cortes activos ni actividades con avance ejecutado.
- ✅ **Cortes aprobados:** no se pueden modificar ni eliminar.
- 🔢 **Validación:** no se repiten números de contrato ni números de corte dentro del mismo contrato.
- 📏 **Cantidades:** lo ejecutado no puede superar lo contratado.
- 💵 **Valores:** un corte no puede superar el valor del contrato.
- 🔗 **Integridad:** actividades y cortes requieren contratos existentes y activos.
- 📎 **Soportes:** solo se aceptan archivos JPG, PNG o PDF.

Las mismas reglas aplican en la web: si algo no cumple, el formulario muestra el mensaje en rojo sin perder lo que se escribió.

## ⚠️ Manejo de errores

| Código | Significado |
|---|---|
| `404` | Registro no encontrado (en la web se muestra una página 404) |
| `409` | Conflicto con una regla de negocio |
| `422` | Datos inválidos o inconsistentes |

## 🌐 Despliegue

La aplicación está publicada en **Render**: https://obra-control-3euq.onrender.com/

> ⏳ Al estar en el plan gratuito, el servidor se apaga cuando no se usa. La primera carga puede tardar alrededor de un minuto mientras se enciende.

---

**🛠️ Tecnologías:** Python · FastAPI · SQLModel · SQLite · Jinja2 · Bulma · Pytest · Render
