# Diccionario de datos

**Proyecto:** Prototipo de búsqueda de trabajos de grado
**Sistema:** Comparación de los métodos Booleano, TF-IDF y BM25
**Versión documentada:** PrototipoBuscador_Spritv1.0
**Base de datos:** PostgreSQL — `tesis_busquedav01`
**Fecha:** 14/12/2026

Este documento describe el modelo físico real de la base de datos: tablas,
columnas, tipos, restricciones, claves e índices. Se generó a partir del
esquema vigente en el servidor PostgreSQL del prototipo.

---

## 1. Resumen de tablas

| Tabla | Propósito | Registros típicos |
|---|---|---|
| `documentos` | Trabajos de grado del repositorio | Uno por trabajo (Excel, PDF o manual) |
| `personas` | Catálogo de personas (autor, tutor, asesor, revisor) | Reutilizada entre trabajos |
| `documento_personas` | Relación documento-persona con rol y orden | N por documento |
| `usuarios` | Usuarios registrados o anónimos | Uno por sesión de trabajo |
| `sesiones_usuario` | Sesiones de ingreso | N por usuario |
| `consultas` | Consultas de búsqueda registradas | N por experimento |
| `resultados_busqueda` | Resultados de cada método por consulta | Hasta 10 por método |
| `juicios_relevancia` | Evaluación 1–10 de un documento para una consulta | Por (consulta, documento, usuario) |
| `metricas_evaluacion` | Precisión, recall y F1 por consulta y método | Hasta 3 por consulta |
| `importaciones_excel` | Auditoría de importaciones masivas | N por importación |

---

## 2. Tabla `documentos`

Almacena cada trabajo de grado con sus datos originales, normalizados,
de control de duplicados y de búsqueda.

| Columna | Tipo | Nulo | Restricción / descripción |
|---|---|---|---|
| `id_documento` | BIGSERIAL | NO | PK. Identificador interno. |
| `titulo_original` | VARCHAR(1000) | NO | Título tal como aparece en el documento. |
| `titulo_normalizado` | VARCHAR(1000) | SÍ | Título normalizado (minúsculas, sin tildes). |
| `tipo_trabajo_original` | VARCHAR(150) | SÍ | Ej.: Tesis de Grado, Proyecto de Grado. |
| `tipo_trabajo_normalizado` | VARCHAR(150) | SÍ | Versión normalizada (ej.: TESIS). |
| `nivel_academico` | VARCHAR(20) | SÍ | CHECK: `PREGRADO`, `POSTGRADO`. |
| `programa_postgrado_original` | VARCHAR(300) | SÍ | Nombre del programa (solo postgrado). |
| `programa_postgrado_normalizado` | VARCHAR(300) | SÍ | Versión normalizada. |
| `programa_version_original` | VARCHAR(100) | SÍ | Versión del programa. |
| `programa_gestion_original` | VARCHAR(100) | SÍ | Gestión del programa. |
| `programa_paralelo_original` | VARCHAR(100) | SÍ | Paralelo del programa. |
| `anio_publicacion` | SMALLINT | SÍ | CHECK: entre 1979 y 2100. |
| `resumen_original` | TEXT | SÍ | Resumen en español. |
| `resumen_normalizado` | TEXT | SÍ | Resumen normalizado. |
| `palabras_clave_original` | VARCHAR(1000) | SÍ | Palabras clave separadas por coma. |
| `palabras_clave_normalizadas` | VARCHAR(1000) | SÍ | Palabras clave normalizadas. |
| `abstract_original` | TEXT | SÍ | Abstract en inglés. |
| `abstract_normalizado` | TEXT | SÍ | Abstract normalizado. |
| `keywords_original` | VARCHAR(1000) | SÍ | Key words en inglés. |
| `keywords_normalizadas` | VARCHAR(1000) | SÍ | Key words normalizadas. |
| `objetivo_general_original` | TEXT | SÍ | Objetivo general (Nivel 2). |
| `objetivo_general_normalizado` | TEXT | SÍ | Versión normalizada. |
| `hipotesis_original` | TEXT | SÍ | Hipótesis (Nivel 2). |
| `hipotesis_normalizada` | TEXT | SÍ | Versión normalizada. |
| `resultados_original` | TEXT | SÍ | Resultados (Nivel 2). |
| `resultados_normalizados` | TEXT | SÍ | Versión normalizada. |
| `conclusiones_original` | TEXT | SÍ | Conclusiones (Nivel 2). |
| `conclusiones_normalizados` | TEXT | SÍ | Versión normalizada. |
| `texto_busqueda_combinado` | TEXT | SÍ | Concatenación normalizada en orden de prioridad. |
| `nombre_archivo_original` | VARCHAR(300) | SÍ | Nombre original del archivo. |
| `ruta_archivo` | VARCHAR(500) | SÍ | Ruta del PDF en `storage/pdf/`. |
| `codigo_biblioteca_original` | VARCHAR(200) | SÍ | Código asignado por la biblioteca (T.3131). UNIQUE parcial. |
| `codigo_biblioteca_normalizado` | VARCHAR(200) | SÍ | Código normalizado (`t 3131`). UNIQUE parcial. |
| `hash_sha256` | CHAR(64) | SÍ | SHA-256 del PDF. UNIQUE parcial. |
| `huella_metadatos` | CHAR(64) | SÍ | SHA-256 de título+autor+año. Índice no único. |
| `estado_registro` | VARCHAR(20) | NO | CHECK: `PENDIENTE`, `PROCESADO`, `OBSERVADO`, `ERROR`. |
| `estado_completitud` | VARCHAR(20) | NO | CHECK: `COMPLETO`, `INCOMPLETO`, `EN_REVISION`. |
| `origen_registro` | VARCHAR(20) | NO | CHECK: `MANUAL`, `PDF`, `EXCEL`. |
| `finalidad_academica_original` | VARCHAR(500) | SÍ | Texto de "Para optar...". |
| `ubicacion_original` | VARCHAR(200) | SÍ | Ej.: LA PAZ - BOLIVIA. |
| `requiere_revision_manual` | BOOLEAN | NO | Marca de revisión manual. |
| `observaciones_procesamiento` | TEXT | SÍ | Observaciones de la extracción. |
| `fecha_registro` | TIMESTAMPTZ | NO | Fecha de creación. |
| `fecha_hora_ultima_actualizacion` | TIMESTAMPTZ | SÍ | Última modificación. |
| `id_importacion` | BIGINT | SÍ | FK a `importaciones_excel`. |

**Restricciones e índices notables**

- `uq_documentos_hash_sha256`: índice único parcial sobre `hash_sha256`
  (solo cuando no es NULL).
- `uq_documentos_codigo_biblioteca`: índice único parcial sobre
  `codigo_biblioteca_normalizado` (solo cuando no es NULL).
- `chk_documentos_anio`: `anio_publicacion` entre 1979 y 2100.
- `chk_documentos_estado_registro`, `chk_documentos_estado_completitud`,
  `chk_documentos_origen_registro`.

---

## 3. Tabla `personas`

Catálogo de personas reutilizadas entre trabajos.

| Columna | Tipo | Nulo | Restricción / descripción |
|---|---|---|---|
| `id_persona` | BIGSERIAL | NO | PK. |
| `nombre_completo` | VARCHAR(300) | NO | Nombre tal como se registró. |
| `nombre_normalizado` | VARCHAR(300) | SÍ | Minúsculas, sin tildes. Índice. |
| `fecha_registro` | TIMESTAMPTZ | NO | Fecha de creación. |

**Regla de reutilización:** al guardar un documento, cada persona se busca
primero por `id_persona` (campo oculto del formulario), luego por el nombre
registrado normalizado y luego por el nombre escrito normalizado. Solo si
nada coincide se crea una persona nueva.

---

## 4. Tabla `documento_personas`

Relación N:M entre documentos y personas, con rol.

| Columna | Tipo | Nulo | Restricción / descripción |
|---|---|---|---|
| `id_documento_persona` | BIGSERIAL | NO | PK. |
| `id_documento` | BIGINT | NO | FK a `documentos` (ON DELETE CASCADE). |
| `id_persona` | BIGINT | NO | FK a `personas`. |
| `rol` | VARCHAR(20) | NO | CHECK: `AUTOR`, `TUTOR`, `ASESOR`, `REVISOR`. |
| `designacion_original` | VARCHAR(150) | SÍ | Ej.: Lic., Ing., M.Sc. |
| `orden` | SMALLINT | NO | Orden de aparición. |

**Restricción:** `uq_documento_un_autor` impide más de un `AUTOR` por
documento.

---

## 5. Tabla `usuarios`

| Columna | Tipo | Nulo | Restricción / descripción |
|---|---|---|---|
| `id_usuario` | BIGSERIAL | NO | PK. |
| `tipo_usuario` | VARCHAR(20) | NO | CHECK: `REGISTRADO`, `ANONIMO`. |
| `nombre_visible` | VARCHAR(150) | NO | Nombre mostrado en la cabecera. |
| `correo_electronico` | VARCHAR(150) | SÍ | Opcional. |
| `numero_celular` | VARCHAR(30) | SÍ | Opcional. |
| `fecha_registro` | TIMESTAMPTZ | NO | Fecha de ingreso. |

---

## 6. Tabla `sesiones_usuario`

| Columna | Tipo | Nulo | Restricción / descripción |
|---|---|---|---|
| `id_sesion` | BIGSERIAL | NO | PK. |
| `id_usuario` | BIGINT | NO | FK a `usuarios`. |
| `identificador_sesion` | VARCHAR(64) | NO | UUID de sesión. |
| `direccion_ip` | VARCHAR(45) | SÍ | IP del cliente. |
| `agente_usuario` | VARCHAR(300) | SÍ | Navegador. |
| `fecha_ingreso` | TIMESTAMPTZ | NO | Inicio de sesión. |

---

## 7. Tabla `consultas`

Registra cada búsqueda con sus parámetros para reproducibilidad.

| Columna | Tipo | Nulo | Restricción / descripción |
|---|---|---|---|
| `id_consulta` | BIGSERIAL | NO | PK. |
| `id_usuario` | BIGINT | NO | FK a `usuarios`. |
| `id_sesion` | BIGINT | SÍ | FK a `sesiones_usuario`. |
| `texto_consulta_original` | VARCHAR(300) | NO | Texto escrito por el usuario. |
| `texto_consulta_normalizado` | VARCHAR(300) | SÍ | Texto normalizado. |
| `parametros_booleano` | JSONB | SÍ | Operador predeterminado, operador aplicado, respaldo, términos. |
| `parametros_tfidf` | JSONB | SÍ | Fórmula IDF, normalización TF, similitud. |
| `parametros_bm25` | JSONB | SÍ | k1, b, N, avgdl. |
| `limite_resultados` | SMALLINT | NO | Límite experimental (por defecto 10). |
| `umbral_relevancia` | SMALLINT | NO | Umbral de relevancia (por defecto 7). |
| `total_documentos_repositorio` | INTEGER | NO | N en el momento de la consulta. |
| `consulta_evaluada` | BOOLEAN | NO | True si tiene juicios. |
| `fecha_consulta` | TIMESTAMPTZ | NO | Fecha y hora. |

---

## 8. Tabla `resultados_busqueda`

| Columna | Tipo | Nulo | Restricción / descripción |
|---|---|---|---|
| `id_resultado` | BIGSERIAL | NO | PK. |
| `id_consulta` | BIGINT | NO | FK a `consultas` (ON DELETE CASCADE). |
| `id_documento` | BIGINT | NO | FK a `documentos` (ON DELETE RESTRICT). |
| `metodo` | VARCHAR(20) | NO | CHECK: `BOOLEANO`, `TFIDF`, `BM25`. |
| `posicion` | SMALLINT | NO | Posición en el ranking (desde 1). |
| `puntaje` | DOUBLE PRECISION | NO | Puntaje del método. |
| `detalle` | TEXT | SÍ | Explicación del puntaje (cobertura, operador). |

---

## 9. Tabla `juicios_relevancia`

| Columna | Tipo | Nulo | Restricción / descripción |
|---|---|---|---|
| `id_juicio` | BIGSERIAL | NO | PK. |
| `id_consulta` | BIGINT | NO | FK a `consultas` (ON DELETE CASCADE). |
| `id_documento` | BIGINT | NO | FK a `documentos` (ON DELETE RESTRICT). |
| `id_usuario` | BIGINT | NO | FK a `usuarios`. |
| `relevancia` | SMALLINT | NO | CHECK: entre 1 y 10. |
| `metodo_observado` | VARCHAR(20) | SÍ | Columna desde la que se evaluó. |
| `cantidad_modificaciones` | INTEGER | NO | Veces que se cambió el juicio. |
| `fecha_juicio` | TIMESTAMPTZ | NO | Fecha del juicio. |

**Clave única:** (id_consulta, id_documento, id_usuario). Un documento tiene
el mismo juicio en las tres columnas.

---

## 10. Tabla `metricas_evaluacion`

| Columna | Tipo | Nulo | Restricción / descripción |
|---|---|---|---|
| `id_metrica` | BIGSERIAL | NO | PK. |
| `id_consulta` | BIGINT | NO | FK a `consultas` (ON DELETE CASCADE). |
| `metodo` | VARCHAR(20) | NO | CHECK: `BOOLEANO`, `TFIDF`, `BM25`. |
| `precision` | DOUBLE PRECISION | SÍ | Precisión (NULL si no calculable). |
| `recall` | DOUBLE PRECISION | SÍ | Recall (NULL si no calculable). |
| `f1` | DOUBLE PRECISION | SÍ | F1 (NULL si no calculable). |
| `verdaderos_positivos` | SMALLINT | NO | VP. |
| `falsos_positivos` | SMALLINT | NO | FP. |
| `falsos_negativos` | SMALLINT | NO | FN. |
| `umbral_relevancia` | SMALLINT | NO | Umbral usado. |
| `fecha_calculo` | TIMESTAMPTZ | NO | Fecha del cálculo. |

---

## 11. Tabla `importaciones_excel`

| Columna | Tipo | Nulo | Restricción / descripción |
|---|---|---|---|
| `id_importacion` | BIGSERIAL | NO | PK. |
| `id_usuario` | BIGINT | NO | FK a `usuarios`. |
| `nombre_archivo` | VARCHAR(300) | NO | Nombre del archivo importado. |
| `total_filas` | INTEGER | NO | Filas leídas. |
| `filas_importadas` | INTEGER | NO | Registros nuevos. |
| `filas_duplicadas` | INTEGER | NO | Omitidas por duplicado. |
| `filas_completadas` | INTEGER | NO | Registros existentes completados. |
| `filas_con_error` | INTEGER | NO | Filas con error. |
| `detalle_resultado` | JSONB | SÍ | Detalle por fila. |
| `fecha_importacion` | TIMESTAMPTZ | NO | Fecha de la importación. |

---

## 12. Reglas de integridad clave

1. **Duplicados.** Un trabajo no puede repetirse por `hash_sha256` ni por
   `codigo_biblioteca_normalizado`. La aplicación lo comprueba antes y los
   índices únicos lo garantizan a nivel de base.
2. **Personas.** Al modificar un trabajo se actualiza la persona existente
   por `id_persona`; no se crea otra por un cambio de formato del nombre.
3. **Juicios.** Un juicio es por (consulta, documento, usuario), no por método.
4. **Evidencia experimental.** `resultados_busqueda` y `juicios_relevancia`
   usan `ON DELETE RESTRICT` sobre `documentos`: no se borra un trabajo con
   resultados de búsqueda o evaluaciones.
5. **Completitud.** El estado describe la información del registro:
   - `INCOMPLETO`: sin archivo PDF (habitualmente importado desde Excel).
   - `EN_REVISION`: con PDF pero faltan datos obligatorios.
   - `COMPLETO`: con PDF y datos obligatorios presentes.
