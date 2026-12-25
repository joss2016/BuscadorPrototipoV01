# Documentación técnica

**Proyecto:** Prototipo de búsqueda de trabajos de grado
**Sistema:** Comparación de los métodos Booleano, TF-IDF y BM25
**Versión documentada:** PrototipoBuscador_Spritv1.0
**Fecha:** 14/12/2026

---

## 1. Propósito y alcance

El prototipo implementa y compara tres modelos de recuperación de información
sobre un repositorio de trabajos de grado de la Carrera de Informática de la
UMSA. Permite registrar trabajos (desde Excel, PDF o formulario), buscar con
los tres métodos sobre el mismo índice, evaluar la relevancia de los
resultados y contrastar estadísticamente el desempeño.

---

## 2. Arquitectura en capas

El código se organiza en cuatro capas dentro de `apps/`:

| Capa | Paquetes | Responsabilidad |
|---|---|---|
| Presentación | `apps/web` | Rutas Flask, plantillas HTML (Jinja2) y recursos estáticos. |
| Negocio | `apps/busqueda`, `apps/documentos`, `apps/evaluacion`, `apps/usuarios` | Motores, gestión documental, métricas y usuarios. |
| Datos | `apps/db` | Conexión a PostgreSQL (`psycopg2`, SQL parametrizado). |
| Almacenamiento | `storage/` | `pdf/` (archivos subidos) e `importaciones/` (temporales). |

Diagramas relacionados: `Plantuml/11_componentes.puml`,
`Plantuml/17_paquetes.puml`, `Plantuml/12_despliegue.puml`.

---

## 3. Módulos principales

### 3.1. Búsqueda (`apps/busqueda`)

- **`preprocesamiento.py`**: normalización (NFD, sin tildes, minúsculas,
  conserva guiones), tokenización, stopwords, stemming ligero y construcción
  del texto combinado. Es idéntico para los tres métodos.
- **`base.py`**: clase abstracta `MotorBusqueda`, índice invertido compartido y
  `obtener_posting_compatible()` (término literal + variantes por prefijo y
  primeros 4 caracteres).
- **`booleano.py`**: `MotorBooleano`. Analiza operadores (AND/OR/NOT, `y/o/no`,
  `+ | - && ||`), evalúa la expresión y aplica respaldo **AND → OR** cuando el
  operador elegido no devuelve resultados y no hay operadores explícitos.
  Ordena por coincidencias, cobertura e id. Registra el operador aplicado.
- **`tfidf.py`**: `MotorTFIDF`. TF relativa `f/|d|`, IDF suavizado
  `ln((N+1)/(df+1))+1`, similitud coseno.
- **`bm25.py`**: `MotorBM25`. `k1=1.5`, `b=0.75`, IDF con `+1` dentro del log.
- **`comparador.py`**: ejecuta los tres motores con el mismo índice y devuelve
  resultados, parámetros y tiempos.

### 3.2. Documentos (`apps/documentos`)

- **`repositorio_documentos.py`**: lectura/escritura de documentos y personas,
  cálculo de campos derivados, sincronización de personas por identidad,
  fusión de datos y protección de duplicados.
- **`duplicados.py`**: detección por hash SHA-256, código de biblioteca y
  huella de metadatos; estado de completitud y campos faltantes.
- **`precarga_formulario.py`**: valida el PDF, extrae e identifica metadatos,
  fusiona con el registro existente y devuelve los valores previos por campo.
- **`importacion_excel.py`**: importación masiva con mapeo de cabeceras
  sinónimas, detección de duplicados y completado sin sobrescribir.
- **`metadatos_pdf.py`**, **`extraccion_pdf.py`**, **`validacion_pdf.py`**:
  lectura de PDF con PyMuPDF e identificación heurística de título, autor,
  tutor, tipo de trabajo, año, resumen, palabras clave, etc.
- **`nombres.py`**: normalización y separación de nombres de personas.

### 3.3. Evaluación (`apps/evaluacion`)

- **`repositorio_evaluacion.py`**: registro de consultas, resultados y juicios.
- **`metricas.py`**: precisión, recall, F1; casos no calculables (None).
- **`estadistica.py`**: Friedman, Wilcoxon por pares y ajuste de Holm.

### 3.4. Usuarios (`apps/usuarios`)

- **`repositorio_usuarios.py`**: registro de usuarios registrados o anónimos,
  inicio y cierre de sesión.

### 3.5. Presentación (`apps/web`)

- `app.py`: fábrica de la aplicación Flask.
- `routes_usuarios.py`: `/ingreso`, `/salir`.
- `routes_busqueda.py`: `/busqueda` (GET/POST), `/documento/<id>`.
- `routes_documentos.py`: listado, alta, precarga, guardar, editar, modificar,
  eliminar, visor de PDF e importación.
- `routes_evaluacion.py`: `/evaluacion/relevancia` (JSON),
  `/evaluacion/consulta/<id>` y `/evaluacion/metricas`.

---

## 4. Catálogo de rutas HTTP

| Método | Ruta | Módulo | Descripción |
|---|---|---|---|
| GET | `/ingreso` | usuarios | Formulario de ingreso. |
| POST | `/ingreso` | usuarios | Registra usuario (o anónimo) e inicia sesión. |
| GET | `/salir` | usuarios | Cierra la sesión. |
| GET/POST | `/busqueda` | búsqueda | Consulta y resultados en tres columnas. |
| GET | `/documento/<id>` | búsqueda | Detalle de un trabajo de grado. |
| GET | `/documentos/` | documentos | Listado de trabajos. |
| GET | `/documentos/nuevo` | documentos | Formulario vacío. |
| POST | `/documentos/precargar` | documentos | Sube PDF y devuelve formulario precargado. |
| POST | `/documentos/guardar` | documentos | Inserta un trabajo nuevo. |
| GET | `/documentos/<id>/editar` | documentos | Formulario con datos del trabajo. |
| POST | `/documentos/<id>/guardar` | documentos | Actualiza el trabajo. |
| POST | `/documentos/<id>/eliminar` | documentos | Elimina si no hay evidencia experimental. |
| GET | `/documentos/<id>/archivo` | documentos | Sirve el PDF para visualización. |
| GET | `/documentos/importar` | documentos | Formulario de importación Excel. |
| POST | `/documentos/importar` | documentos | Procesa el archivo Excel. |
| POST | `/evaluacion/relevancia` | evaluación | Guarda un juicio (JSON). |
| GET | `/evaluacion/consulta/<id>` | evaluación | Métricas de una consulta. |
| GET | `/evaluacion/metricas` | evaluación | Panel general de métricas. |

---

## 5. Reglas de negocio clave

1. **Detección de duplicados.** Tres señales en orden de fuerza: hash SHA-256
   (definitiva), código de biblioteca (fuerte) y huella de metadatos (solo
   advierte). Si el trabajo existe, el formulario se abre en modo edición.
2. **Carga desde PDF de un trabajo existente.** El formulario muestra en los
   cuadros de texto lo extraído del PDF y, debajo de cada etiqueta, el valor
   registrado antes (`previos`). Se muestra un único mensaje.
3. **Personas.** Al guardar, la persona se actualiza por `id_persona`, luego
   por nombre registrado y luego por nombre escrito; solo se crea si no existe.
   Un cambio de formato del nombre (apellidos primero → nombres primero) no
   duplica.
4. **Completitud.** `INCOMPLETO` (sin PDF), `EN_REVISION` (con PDF y datos
   obligatorios incompletos), `COMPLETO` (con PDF y obligatorios).
5. **Búsqueda Booleana.** Respaldos AND→OR sin operadores explícitos; nunca
   hay documentos repetidos; los de AND van primero.
6. **Evaluación.** Juicio por (consulta, documento, usuario), independiente del
   método; umbral por defecto 7; métricas no calculables devuelven NULL.
7. **Estadística.** Friedman sobre ≥5 consultas; Wilcoxon solo si Friedman es
   significativo; ajuste de Holm-Bonferroni en las 3 comparaciones.
8. **Evidencia experimental.** No se elimina un documento con resultados de
   búsqueda o juicios asociados (`ON DELETE RESTRICT`).

---

## 6. Modelo de datos

Ver `diccionario_de_datos.md` y el diagrama `13_entidad_relacion`
(PlantUML, Mermaid, draw.io, XMI/ENT y HackerDraw).

---

## 7. Verificación

Suites automatizadas en `tools/`:

| Script | Cobertura |
|---|---|
| `probar_motores.py` | Fórmulas y comportamiento de los tres motores. |
| `probar_importacion.py` | Importación Excel, duplicados y personas. |
| `probar_evaluacion.py` | Métricas, juicios, Friedman, Wilcoxon, Holm. |
| `probar_carga.py` | Flujo completo de carga, modificación y búsqueda. |

---

## 8. Diagramas generados

| N.º | Diagrama | PlantUML | Mermaid | Notas |
|---|---|---|---|---|
| 01 | Casos de uso | `01_casos_de_uso.puml` | `01_casos_de_uso.mmd` | También draw.io y Excalidraw. |
| 02 | Clases | `02_diagrama_de_clases.puml` | `02_diagrama_de_clases.mmd` | |
| 03 | Secuencia búsqueda comparativa | `03_secuencia_busqueda_comparativa.puml` | `03_...mmd` | |
| 04 | Secuencia carga PDF | `04_secuencia_carga_pdf.puml` | `04_...mmd` | |
| 05 | Secuencia guardar documento | `05_secuencia_guardar_documento.puml` | `05_...mmd` | |
| 06 | Secuencia evaluación y métricas | `06_secuencia_evaluacion_metricas.puml` | `06_...mmd` | |
| 07 | Actividad búsqueda booleana | `07_actividad_busqueda_booleana.puml` | `07_...mmd` | |
| 08 | Actividad carga documento | `08_actividad_carga_documento.puml` | `08_...mmd` | |
| 09 | Actividad importación Excel | `09_actividad_importacion_excel.puml` | `09_...mmd` | |
| 10 | Actividad evaluación estadística | `10_actividad_evaluacion_estadistica.puml` | `10_...mmd` | |
| 11 | Componentes | `11_componentes.puml` | `11_...mmd` | |
| 12 | Despliegue | `12_despliegue.puml` | `12_...mmd` | |
| 13 | Entidad-Relación | `13_entidad_relacion.puml` | `13_...mmd` | También draw.io, ENT y Excalidraw. |
| 14 | Estados del documento | `14_estados_documento.puml` | `14_...mmd` | |
| 15 | Actividad preprocesamiento | `15_actividad_preprocesamiento.puml` | `15_...mmd` | |
| 16 | Interfaces (pantallas y rutas) | `16_interfaces.puml` | `16_...mmd` | |
| 17 | Paquetes | `17_paquetes.puml` | `17_...mmd` | |

Además:

- `xmi/01_casos_de_uso.xmi` y `xmi/02_diagrama_de_clases.xmi` (intercambio UML).
- `visio/13_entidad_relacion.ent` (ENT de SQL Server Profiler / Visual Paradigm).
- `drawio/01_casos_de_uso.drawio` y `drawio/13_entidad_relacion.drawio`.
- `HackerDraw/01_casos_de_uso.excalidraw` (Excalidraw / HackerDraw).
