# 🧪 Pruebas de ObraControl

Las pruebas usan **pytest** y el `TestClient` de FastAPI. Cada prueba crea su propia base SQLite temporal,
así nunca se toca la base real.

```bash
python -m pytest -q
```

## ¿Qué se prueba?

| Tema | Pruebas |
|---|---|
| CRUD de la API | Contratos, actividades y cortes: crear, consultar, filtrar, actualizar y desactivar |
| Errores | `404` si no existe, `409` si se rompe una regla, `422` si los datos son inválidos |
| Reglas de negocio | Números repetidos, ejecutado ≤ contratado, suma de cortes y de actividades ≤ valor del contrato, fechas, cortes aprobados |
| Relación N:M | Asignar actividades a un corte y bloquear actividades de otro contrato |
| Soportes | Extensión, contenido real del archivo y tamaño máximo (5 MB) |
| Páginas web | Formularios, errores en español, edición, buscador, página 404 y base de datos visual |
| Reportes | Carga de datos de ejemplo, dashboard `/reportes` y hallazgos contra precios de referencia |
| Negociación de contenido | La misma ruta responde HTML o JSON según el encabezado `Accept` |
