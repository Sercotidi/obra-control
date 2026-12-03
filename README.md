# 🏗️ ObraControl

**Aplicación web y API para la gestión de contratos de obra, actividades y cortes de cobro.**

Desarrollada con **FastAPI, SQLModel, Jinja2 y Bulma** para la materia de Desarrollo de Software (profesor SIGMOTOA).

[![FastAPI](https://img.shields.io/badge/FastAPI-005571?style=for-the-badge&logo=fastapi)](https://fastapi.tiangolo.com/)
[![SQLModel](https://img.shields.io/badge/SQLModel-FF6B6B?style=for-the-badge)](https://sqlmodel.tiangolo.com/)
[![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org/)
[![Bulma](https://img.shields.io/badge/Bulma-00D1B2?style=for-the-badge&logo=bulma&logoColor=white)](https://bulma.io/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Cloudinary](https://img.shields.io/badge/Cloudinary-3448C5?style=for-the-badge&logo=cloudinary&logoColor=white)](https://cloudinary.com/)
[![Chart.js](https://img.shields.io/badge/Chart.js-FF6384?style=for-the-badge&logo=chartdotjs&logoColor=white)](https://www.chartjs.org/)

---

## 📋 Ficha del proyecto

| Campo | Detalle |
|---|---|
| **Título** | ObraControl: gestión de contratos de obra, actividades y cortes de cobro |
| **Tema** | Control de la ejecución y el cobro de contratos con subcontratistas en la construcción |
| **Objetivo** | Permitir a una constructora registrar sus contratos, el avance de cada actividad y los cortes de cobro, aplicando las reglas del negocio para no pagar más de lo pactado y detectar precios por encima del mercado |
| **Repo GitHub** | https://github.com/Sercotidi/obra-control |
| **URL despliegue** | https://obra-control-3euq.onrender.com/ |
| **Documento técnico** | [`docs/Documento_Tecnico.docx`](docs/Documento_Tecnico.docx) |

## 🎯 ¿Qué hace?

Permite a una constructora administrar sus contratos con subcontratistas, registrar las actividades ejecutadas y gestionar los cortes de cobro por los trabajos realizados, ya sea desde **páginas web** o desde la **API**.

| 📑 Contratos | 🧱 Actividades | 💰 Cortes |
|---|---|---|
| Datos y valores de la obra | Cantidades y precios | Solicitudes de cobro, estados y soportes |

### ✨ Características

- 🖥️ **Interfaz web** con plantillas Jinja2 y Bulma (inicio, lista, detalle y formularios).
- 📡 **API REST** separada en `/api` con documentación automática en `/docs`.
- 🔎 **Buscador** en la barra de navegación: por número de contrato, obra, cliente, contratista o actividad, con filtro de activos.
- 📊 **Reportes y gráficas** (`/reportes`): indicadores, avance por contrato, cortes por estado, cobro por mes y contratistas (Chart.js).
- 📎 **Soportes de cortes:** acta o foto (JPG, PNG o PDF, máx. 5 MB) guardada en **Cloudinary**, con vista previa en la web.
- 🔗 **Relación N:M:** cada corte indica qué actividades cobra (tabla `corte_actividad`).
- ✏️ **Edición web:** editar contratos y actividades (registrar avance), desactivar actividades y cortes, cambiar el estado de un corte.
- ✅ **Validación doble:** el navegador avisa al instante debajo de cada campo y el servidor vuelve a validar todo.
- 🗄️ **Base de datos remota:** PostgreSQL en producción, SQLite en desarrollo.
- 🧪 **Datos de ejemplo realistas** con `python -m app.seed`.
- 🔍 **Hallazgos con dataset:** compara el precio de cada actividad con `data/precios_referencia.csv` y marca posibles sobrecostos.
- 🤝 **Negociación de contenido:** las mismas rutas responden HTML al navegador y JSON a otros clientes (`Accept: application/json` o `?formato=json`).
- 📈 **Avance del contrato:** avance de obra (ejecutado) y avance cobrado (cortes aprobados).
- 🕒 **Fechas de registro:** cada registro guarda cuándo se creó y cuándo se actualizó.
- 📚 **Borrado lógico:** los registros se desactivan y quedan en el histórico.
- ⚙️ **Configuración con `.env`:** se puede cambiar la base de datos sin tocar el código.
- 🚧 **Página 404 propia** para la web y errores en JSON para la API.

## 🚀 Versiones del proyecto

| Versión | Nombre | Descripción | Estado |
|---|---|---|---|
| **v1.0.0** | 📡 **API** | CRUD de contratos, actividades y cortes con SQLModel + SQLite | ✅ Completado |
| **v2.0.0** | 🖥️ **Web** | Páginas con Jinja2 + Bulma, soportes, fechas de registro y `.env` | ✅ Completado |
| **v2.1.0** | 📊 **Reportes y edición** | Reportes con gráficas, búsqueda completa, edición web, relación N:M, PostgreSQL y Cloudinary | ✅ **Actual** |
| **v3.0.0** | 👥 **Usuarios** | Inicio de sesión y roles (residente, interventor) | 💡 Futuro |

## 🏗️ Arquitectura

```mermaid
graph TB
    A[👤 Usuario] --> B[🌐 FastAPI]
    B --> C[🖥️ Páginas web<br/>routers/web.py]
    B --> D[📡 API /api<br/>contratos · actividades · cortes]
    B --> R[📊 Reportes<br/>routers/reportes.py]
    C --> E[🎨 Templates Jinja2 + Bulma + Chart.js]
    R --> E
    C --> D
    D --> F[🗃️ SQLModel]
    R --> F
    F --> G[(PostgreSQL remoto<br/>SQLite en desarrollo)]
    D --> H[📎 utils/archivos.py]
    H --> I[☁️ Cloudinary<br/>carpeta soportes/ en desarrollo]
```

**¿Por qué esta arquitectura?**

- **Routers separados por recurso:** cada archivo tiene una sola responsabilidad (API de contratos, actividades, cortes; web; reportes).
- **Reglas en un solo lugar:** las funciones `revisar_datos` de cada router de la API se reutilizan desde la web, así una regla se cambia una vez y aplica en ambos lados.
- **Configuración por variables de entorno:** el mismo código funciona con SQLite y carpeta local (desarrollo y pruebas) o con PostgreSQL y Cloudinary (producción).
- **Borrado lógico:** nada se borra de verdad, se marca `activo = false` para conservar el histórico de la obra.

Las páginas web reutilizan las mismas reglas de negocio de la API (las funciones `revisar_datos`), así no se repite la lógica.

## 🧩 Diagrama de clases

```mermaid
classDiagram
    class Contrato {
        +int id
        +str numero_contrato
        +str nombre_obra
        +str empresa_cliente
        +str nombre_contratista
        +date fecha_inicio
        +date fecha_fin
        +int valor_contrato
        +bool activo
        +list~Actividad~ actividades
        +list~Corte~ cortes
    }
    class Actividad {
        +int id
        +int contrato_id
        +str nombre_actividad
        +str unidad_medida
        +float cantidad_contratada
        +int precio_unitario
        +float cantidad_ejecutada
        +bool activo
        +valor_contratado() float
        +valor_ejecutado() float
    }
    class Corte {
        +int id
        +int contrato_id
        +int numero_corte
        +date fecha_corte
        +int valor_bruto
        +EstadoCorte estado
        +str observaciones
        +str soporte_path
        +bool activo
        +list~Actividad~ actividades
    }
    class CorteActividad {
        +int corte_id
        +int actividad_id
    }
    class EstadoCorte {
        <<enumeration>>
        presentado
        aprobado
        rechazado
    }
    Contrato "1" --> "*" Actividad : tiene
    Contrato "1" --> "*" Corte : tiene
    Corte "*" -- "*" Actividad : cobra
    CorteActividad .. Corte
    CorteActividad .. Actividad
    Corte --> EstadoCorte
```

## 🔄 Diagrama de actividades: registrar un corte de cobro

```mermaid
flowchart TD
    A([Inicio]) --> B[El usuario abre el contrato y pulsa Registrar corte]
    B --> C[Llena el formulario: número, fecha, valor, actividades y soporte]
    C --> D{¿Pasa la validación del navegador?}
    D -- No --> C
    D -- Sí --> E[POST /contratos/id/cortes/nuevo]
    E --> F{¿Contrato activo, número no repetido, fecha válida<br/>y suma de cortes ≤ valor del contrato?}
    F -- No --> G[Se muestra el error en español sin perder lo escrito] --> C
    F -- Sí --> H{¿Hay soporte?}
    H -- Sí --> I{¿JPG/PNG/PDF real y ≤ 5 MB?}
    I -- No --> G
    I -- Sí --> J[Se sube a Cloudinary]
    H -- No --> K[Se guarda el corte y su relación con las actividades]
    J --> K
    K --> L[Se redirige al detalle con el avance actualizado]
    L --> M{¿El interventor aprueba?}
    M -- Aprobado --> N[El corte queda bloqueado y suma al avance cobrado]
    M -- Rechazado --> O[No cuenta dentro de lo cobrado]
    N --> P([Fin])
    O --> P
```

## ☁️ Diagrama de despliegue

```mermaid
flowchart LR
    U[💻📱 Navegador o cliente API] -- HTTPS --> R
    subgraph Render
        R[Web Service<br/>uvicorn + FastAPI]
    end
    R -- SQL / psycopg2 --> DB[(PostgreSQL<br/>servidor remoto)]
    R -- HTTPS API --> CL[☁️ Cloudinary<br/>soportes de cortes]
    U -- CDN --> CDN[jsDelivr<br/>Bulma · MDI · Chart.js]
    GH[GitHub<br/>repositorio] -- auto deploy --> R
```

## 🚀 Instalación y ejecución

```bash
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Linux/Mac
pip install -r requirements.txt
uvicorn app.main:app --reload
```

**Opcional:** copiar `.env.example` como `.env`. Si no existe el `.env`, se usa SQLite (`control.db`) y los soportes se guardan en `soportes/`.

Para cargar datos de ejemplo realistas (4 contratos, 9 actividades y 8 cortes):

```bash
python -m app.seed
```

### ⚙️ Variables de entorno

| Variable | Para qué sirve | Ejemplo |
|---|---|---|
| `DATABASE_URL` | Base de datos (PostgreSQL remoto en producción) | `postgresql://usuario:clave@host:5432/obracontrol` |
| `CLOUDINARY_URL` | Guardar los soportes en Cloudinary | `cloudinary://api_key:api_secret@cloud_name` |
| `CARGAR_DATOS_DEMO` | Cargar los datos de ejemplo al iniciar si la base está vacía | `true` |

### 🔗 Accesos

| Recurso | En línea (Render) | En tu computador |
|---|---|---|
| 🖥️ Página web | https://obra-control-3euq.onrender.com/ | http://127.0.0.1:8000/ |
| 📘 Documentación de la API | https://obra-control-3euq.onrender.com/docs | http://127.0.0.1:8000/docs |
| 📊 Reportes | https://obra-control-3euq.onrender.com/reportes | http://127.0.0.1:8000/reportes |
| 🗄️ Base de datos visual | https://obra-control-3euq.onrender.com/base-de-datos | http://127.0.0.1:8000/base-de-datos |
| 🧪 Pruebas automáticas | — | `python -m pytest -q` |

## 📂 Estructura del proyecto

```text
ObraControl/
├── app/
│   ├── main.py              # Inicio de la app, manejo de errores y archivos estáticos
│   ├── database.py          # Conexión (lee DATABASE_URL del .env)
│   ├── models.py            # Modelos de datos y relaciones (1:N y N:M)
│   ├── seed.py              # Datos de ejemplo
│   ├── routers/
│   │   ├── contratos.py     # API /api/contratos
│   │   ├── actividades.py   # API /api/actividades
│   │   ├── cortes.py        # API /api/cortes (+ subir soporte)
│   │   ├── web.py           # Páginas web
│   │   ├── reportes.py      # Dashboard /reportes y /api/reportes/resumen
│   │   └── vista.py         # Vista rápida de las tablas
│   ├── templates/
│   │   ├── base.html        # Plantilla base
│   │   ├── inicio.html
│   │   ├── buscar.html      # Resultados de búsqueda
│   │   ├── reportes.html    # Dashboard con gráficas
│   │   ├── base_de_datos.html
│   │   ├── 404.html
│   │   ├── includes/        # navbar, footer, tarjeta de contrato y errores
│   │   ├── contratos/       # lista, detalle y formulario (nuevo / editar)
│   │   ├── actividades/     # formulario (nueva / editar)
│   │   └── cortes/          # formulario con soporte
│   └── utils/
│       ├── terminos.py      # Enums y listas fijas (estados, unidades)
│       ├── archivos.py      # Validar y guardar soportes (Cloudinary o local)
│       ├── formularios.py   # Mensajes de error en español
│       ├── negociacion.py   # Responder HTML o JSON según el cliente
│       └── referencias.py   # Comparar precios con el dataset de referencia
├── data/
│   └── precios_referencia.csv  # Dataset de precios unitarios de referencia
├── docs/
│   └── Documento_Tecnico.docx  # Documento técnico con imágenes
├── soportes/                # Archivos subidos (no se suben a Git)
├── tests/
│   ├── README.md            # Qué cubren las pruebas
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
    CORTE ||--o{ CORTE_ACTIVIDAD : cobra
    ACTIVIDAD ||--o{ CORTE_ACTIVIDAD : "se cobra en"
    CORTE_ACTIVIDAD {
        int corte_id PK, FK
        int actividad_id PK, FK
    }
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

**Relaciones:**

- **Contrato 1:N Actividad** y **Contrato 1:N Corte:** todo lo que se ejecuta y se cobra pertenece a un contrato.
- **Corte N:M Actividad:** un corte cobra varias actividades y una actividad se cobra en varios cortes (uno por mes, por ejemplo). Por eso existe la tabla intermedia `corte_actividad`.

En SQLModel se declaran con `Relationship(...)` y `link_model=CorteActividad`, así desde un contrato se llega a `contrato.actividades` y desde un corte a `corte.actividades`.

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
| `PATCH` | `/api/contratos/{id}/activar` | Reactivar contrato |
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
| `PATCH` | `/api/cortes/{id}/estado` | Cambiar estado del corte |
| `GET` | `/api/cortes/{id}/actividades` | Actividades cobradas en el corte (N:M) |
| `PUT` | `/api/cortes/{id}/actividades` | Asignar actividades al corte (N:M) |
| `DELETE` | `/api/cortes/{id}` | Desactivar corte |
| `POST` | `/api/cortes/{id}/soporte` | Subir acta o foto del corte |
| `GET` | `/api/reportes/resumen` | Indicadores, estadísticas y hallazgos de precios |

### 🤝 Negociación de contenido

Las páginas `/`, `/contratos`, `/contratos/{id}`, `/contratos/buscar` y `/reportes` responden según el cliente:

```bash
curl https://obra-control-3euq.onrender.com/contratos/1                                # HTML (navegador)
curl -H "Accept: application/json" https://obra-control-3euq.onrender.com/contratos/1  # JSON
curl "https://obra-control-3euq.onrender.com/reportes?formato=json"                    # JSON
```

Los errores también se negocian: el navegador ve la página 404 y un cliente JSON recibe `{"detail": ...}`.

## 🖥️ Páginas web

| Ruta | Descripción |
|---|---|
| `/` | Inicio con el resumen de registros activos |
| `/contratos` | Lista de contratos (activos o todos) |
| `/contratos/nuevo` | Formulario de nuevo contrato |
| `/contratos/{id}` | Detalle: actividades, cortes, soportes y avance |
| `/contratos/{id}/editar` | Editar contrato |
| `/contratos/{id}/actividades/nueva` | Formulario de actividad |
| `/contratos/{id}/actividades/{id}/editar` | Editar actividad / registrar avance |
| `/contratos/{id}/cortes/nuevo` | Formulario de corte con actividades y soporte |
| `/contratos/buscar?q=...` | Buscador por número, obra, cliente, contratista o actividad |
| `/reportes` | Dashboard con indicadores, gráficas y hallazgos de precios |
| `/base-de-datos` | Ver las tablas tal como están en la base |

## ⚙️ Reglas de negocio

- 📚 **Histórico:** los registros se desactivan sin borrar su historial.
- 🔒 **Protección:** no se eliminan contratos con cortes activos ni actividades con avance ejecutado o incluidas en un corte.
- ✅ **Cortes aprobados:** no se pueden modificar ni eliminar.
- 🔢 **Validación:** no se repiten números de contrato ni números de corte dentro del mismo contrato.
- 📏 **Cantidades:** lo ejecutado no puede superar lo contratado.
- 💵 **Valores:** la suma de los cortes (sin contar los rechazados) no puede superar el valor del contrato.
- 🧮 **Presupuesto:** la suma de las actividades (cantidad × precio) no puede superar el valor del contrato, y al editar un contrato su valor no puede quedar por debajo de lo pactado o cobrado.
- 📅 **Fechas:** la fecha de fin no puede ser anterior a la de inicio, y un corte no puede ser anterior al inicio del contrato.
- 🧩 **N:M:** un corte solo puede cobrar actividades activas de su mismo contrato.
- 🔗 **Integridad:** actividades y cortes requieren contratos existentes y activos.
- 📎 **Soportes:** solo JPG, PNG o PDF de máximo 5 MB, y se revisa el contenido real del archivo (no solo la extensión).

Las mismas reglas aplican en la web: el navegador avisa debajo de cada campo antes de enviar, y si el servidor encuentra un problema el formulario muestra los mensajes en español sin perder lo que se escribió.

## 🔍 Hallazgos: dataset de precios de referencia

El archivo `data/precios_referencia.csv` tiene precios unitarios de referencia por actividad y unidad. En `/reportes` se compara el precio pactado de cada actividad contra esa referencia y se marca **Revisar** si lo supera en más de 10%, junto con el posible sobrecosto (diferencia × cantidad contratada).

> Los valores del CSV son de ejemplo (mock) con el mismo formato de las listas de precios unitarios que publican las entidades públicas. Se pueden reemplazar por un dataset de datos abiertos sin cambiar el código.

## ⚠️ Manejo de errores

| Código | Significado |
|---|---|
| `404` | Registro no encontrado (en la web se muestra una página 404) |
| `409` | Conflicto con una regla de negocio |
| `422` | Datos inválidos o inconsistentes |
| `502` | No se pudo subir el soporte al almacenamiento externo |

## 🌐 Despliegue

La aplicación está publicada en **Render**: https://obra-control-3euq.onrender.com/

En Render se configuran las variables `DATABASE_URL` (PostgreSQL de Render u otro servidor), `CLOUDINARY_URL` y, la primera vez, `CARGAR_DATOS_DEMO=true`. Comando de inicio:

```bash
uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

> ⏳ Al estar en el plan gratuito, el servidor se apaga cuando no se usa. La primera carga puede tardar alrededor de un minuto mientras se enciende.

---

**🛠️ Tecnologías:** Python · FastAPI · SQLModel · PostgreSQL · SQLite · Cloudinary · Jinja2 · Bulma · Chart.js · Pytest · Render
