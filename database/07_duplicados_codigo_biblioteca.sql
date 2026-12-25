/*
===============================================================================
PROYECTO: Prototipo de búsqueda de trabajos de grado
SISTEMA: Comparación de los métodos Booleano, TF-IDF y BM25
BASE DE DATOS: tesis_busquedav01

ARCHIVO: 07_duplicados_codigo_biblioteca.sql
VERSIÓN DEL PROTOTIPO: 3.0
REVISIÓN DEL SCRIPT: 1.0
FECHA: 10/12/2026

DESCRIPCIÓN:
    Prepara la base de datos para tres requisitos nuevos del prototipo:

        1. DETECCIÓN DE DUPLICADOS
           El módulo de carga no debe permitir registrar dos veces el
           mismo trabajo. Se agregan las columnas y los índices que
           permiten detectarlo.

        2. CÓDIGO DE BIBLIOTECA
           El nombre físico del PDF (T.1526, T-1443, TM-2615, PG.1316)
           es el código asignado por la biblioteca. Se almacena como
           código normalizado para poder mostrarlo en la interfaz y
           localizar el archivo.

        3. IMPORTACIÓN PARCIAL DESDE EXCEL
           Los registros importados desde una hoja de cálculo llegan
           incompletos (solo título, autor, año y código) y se completan
           después con el PDF. Se necesita registrar el origen y el
           estado de completitud de cada documento.

DETECCIÓN DE DUPLICADOS:
    Se usan TRES señales, en este orden de prioridad:

    A. HASH DEL CONTENIDO DEL PDF (hash_sha256)
       Es la señal definitiva: dos archivos idénticos producen el mismo
       hash. Ya existía la columna; se le agrega un índice único parcial
       (solo cuando el hash no es NULL) para impedir duplicados exactos.

       ¿Por qué índice parcial?
           Los registros importados desde Excel NO tienen PDF, por lo
           que su hash es NULL. PostgreSQL permite muchos NULL en un
           índice único, así que el índice solo restringe los documentos
           que sí tienen archivo.

    B. CÓDIGO DE BIBLIOTECA (codigo_biblioteca_normalizado)
       Dos registros con el mismo código son el mismo trabajo, aunque
       uno venga de Excel y el otro de un PDF. Se agrega un índice único
       parcial.

    C. HUELLA DE METADATOS (huella_metadatos)
       Para PDFs distintos del mismo trabajo (por ejemplo, un escaneo y
       una versión digital), el hash cambia pero los metadatos no. Se
       calcula un hash de título normalizado + autor normalizado + año.
       No es único: se usa para ADVERTIR, no para bloquear, porque dos
       trabajos distintos podrían coincidir en esos tres datos.

    IMPORTANTE:
       La huella NO es una restricción de la base de datos. La decisión
       de bloquear o solo advertir se toma en la capa de aplicación,
       porque un falso positivo no debe impedir registrar un trabajo
       legítimamente distinto.

TABLAS MODIFICADAS:
    documentos

IMPORTANTE:
    - Ejecutar únicamente en tesis_busquedav01.
    - Script idempotente (ADD COLUMN IF NOT EXISTS / CREATE INDEX IF NOT EXISTS).
    - Antes de crear los índices únicos se comprueba que no existan
      duplicados previos; si existen, el script se detiene con un mensaje
      que indica cuáles son, para que se resuelvan manualmente.

HISTORIAL:
    10/12/2026 - Creación inicial del script.

===============================================================================
*/


-- ============================================================================
-- 1. VERIFICAR LA BASE DE DATOS ACTUAL
-- ============================================================================

SELECT current_database();


-- ============================================================================
-- 2. INICIAR TRANSACCIÓN
-- ============================================================================

BEGIN;


-- ============================================================================
-- 3. VERIFICAR LA BASE DE DATOS Y LA TABLA
-- ============================================================================

DO $$
BEGIN

    IF current_database() <> 'tesis_busquedav01' THEN

        RAISE EXCEPTION
            'Base de datos incorrecta. Este script solamente debe ejecutarse en tesis_busquedav01.';

    END IF;

    IF to_regclass('public.documentos') IS NULL THEN

        RAISE EXCEPTION
            'No se encontró la tabla documentos. Ejecute antes el script 02.';

    END IF;

END
$$;


-- ============================================================================
-- 4. CÓDIGO DE BIBLIOTECA
-- ============================================================================

/*
    El código de biblioteca es el nombre físico del PDF sin extensión:
        T.1526    -> t 1526
        T-1443    -> t 1443
        TM-2615   -> tm 2615
        PG.1316   -> pg 1316

    Se almacenan DOS valores:
        codigo_biblioteca_original    tal como aparece (T.1526)
        codigo_biblioteca_normalizado para comparar (t 1526)

    La normalización convierte a minúsculas y reemplaza puntos, guiones
    y guiones bajos por espacio, de modo que T.1526, T-1526 y T_1526
    se consideran el mismo código. Esa decisión evita duplicados que
    solo difieren en la puntuación del nombre de archivo.
*/

ALTER TABLE documentos
    ADD COLUMN IF NOT EXISTS codigo_biblioteca_original VARCHAR(200);

ALTER TABLE documentos
    ADD COLUMN IF NOT EXISTS codigo_biblioteca_normalizado VARCHAR(200);

COMMENT ON COLUMN documentos.codigo_biblioteca_original IS
'Código asignado por la biblioteca, tomado del nombre del archivo PDF (ejemplo: T.1526).';

COMMENT ON COLUMN documentos.codigo_biblioteca_normalizado IS
'Código normalizado para comparar (minúsculas y separadores uniformes).';


-- ============================================================================
-- 5. HUELLA DE METADATOS
-- ============================================================================

/*
    Hash calculado sobre título normalizado + autor normalizado + año.

    Se usa para ADVERTIR de un posible duplicado cuando el hash del
    archivo no coincide (por ejemplo, dos digitalizaciones del mismo
    trabajo).

    No lleva restricción única: dos trabajos distintos pueden compartir
    título, autor y año (por ejemplo, una tesis y su artículo derivado).
*/

ALTER TABLE documentos
    ADD COLUMN IF NOT EXISTS huella_metadatos CHAR(64);

COMMENT ON COLUMN documentos.huella_metadatos IS
'Hash SHA-256 de título normalizado + autor normalizado + año. Sirve para advertir posibles duplicados, no para bloquearlos.';


-- ============================================================================
-- 6. ORIGEN Y COMPLETITUD DEL REGISTRO
-- ============================================================================

/*
    Permite distinguir un documento cargado desde PDF (completo) de uno
    importado desde Excel (incompleto) que debe completarse después.

    ESTADOS DE COMPLETITUD (campo estado_completitud):
        COMPLETO      tiene PDF y datos suficientes para buscar.
        INCOMPLETO    importado desde Excel, sin PDF y con datos mínimos.
        EN_REVISION   tiene PDF pero la identificación dejó campos dudosos.
*/

ALTER TABLE documentos
    ADD COLUMN IF NOT EXISTS origen_registro VARCHAR(30) NOT NULL DEFAULT 'MANUAL';

ALTER TABLE documentos
    ADD COLUMN IF NOT EXISTS estado_completitud VARCHAR(30) NOT NULL DEFAULT 'COMPLETO';

ALTER TABLE documentos
    ADD COLUMN IF NOT EXISTS fecha_hora_ultima_actualizacion TIMESTAMPTZ;

COMMENT ON COLUMN documentos.origen_registro IS
'Origen del registro: MANUAL (formulario), PDF (precarga) o EXCEL (importación).';

COMMENT ON COLUMN documentos.estado_completitud IS
'COMPLETO, INCOMPLETO (importado sin PDF) o EN_REVISION.';


-- ============================================================================
-- 7. COMPROBAR QUE NO HAYA DUPLICADOS ANTES DE CREAR ÍNDICES ÚNICOS
-- ============================================================================

/*
    Si ya existen duplicados por código de biblioteca o por hash, la
    creación del índice único fallaría con un error poco descriptivo.
    Se comprueba antes y se detiene el script indicando los casos.
*/

DO $$
DECLARE
    cantidad_hash INTEGER;
    cantidad_codigo INTEGER;
BEGIN

    -- Duplicados por hash de archivo (solo documentos con hash).
    SELECT COUNT(*) INTO cantidad_hash
    FROM (
        SELECT hash_sha256
        FROM documentos
        WHERE hash_sha256 IS NOT NULL
        GROUP BY hash_sha256
        HAVING COUNT(*) > 1
    ) AS duplicados;

    IF cantidad_hash > 0 THEN

        RAISE EXCEPTION
            'Existen % hashes de archivo repetidos. Resuelva los duplicados antes de ejecutar este script.',
            cantidad_hash;

    END IF;

    -- Duplicados por código de biblioteca (solo documentos con código).
    SELECT COUNT(*) INTO cantidad_codigo
    FROM (
        SELECT codigo_biblioteca_normalizado
        FROM documentos
        WHERE codigo_biblioteca_normalizado IS NOT NULL
          AND codigo_biblioteca_normalizado <> ''
        GROUP BY codigo_biblioteca_normalizado
        HAVING COUNT(*) > 1
    ) AS duplicados;

    IF cantidad_codigo > 0 THEN

        RAISE EXCEPTION
            'Existen % códigos de biblioteca repetidos. Resuelva los duplicados antes de ejecutar este script.',
            cantidad_codigo;

    END IF;

END
$$;


-- ============================================================================
-- 8. ÍNDICES ÚNICOS PARA IMPEDIR DUPLICADOS
-- ============================================================================

/*
    Índice único parcial sobre el hash del archivo.
    Impide registrar dos veces el mismo PDF.
*/

CREATE UNIQUE INDEX IF NOT EXISTS uq_documentos_hash_sha256
    ON documentos (hash_sha256)
    WHERE hash_sha256 IS NOT NULL;

COMMENT ON INDEX uq_documentos_hash_sha256 IS
'Impide registrar dos veces el mismo archivo PDF (mismo hash SHA-256).';


/*
    Índice único parcial sobre el código de biblioteca.
    Impide registrar dos veces el mismo trabajo, aunque uno provenga de
    una importación de Excel y el otro de un PDF.
*/

CREATE UNIQUE INDEX IF NOT EXISTS uq_documentos_codigo_biblioteca
    ON documentos (codigo_biblioteca_normalizado)
    WHERE codigo_biblioteca_normalizado IS NOT NULL
      AND codigo_biblioteca_normalizado <> '';

COMMENT ON INDEX uq_documentos_codigo_biblioteca IS
'Impide registrar dos veces el mismo código de biblioteca (ejemplo: T.1526).';


/*
    Índice NO único sobre la huella de metadatos.
    Acelera la búsqueda de posibles duplicados por título, autor y año.
*/

CREATE INDEX IF NOT EXISTS idx_documentos_huella_metadatos
    ON documentos (huella_metadatos)
    WHERE huella_metadatos IS NOT NULL;

COMMENT ON INDEX idx_documentos_huella_metadatos IS
'Acelera la detección de posibles duplicados por título, autor y año.';


-- ============================================================================
-- 9. ÍNDICES DE APOYO PARA LA INTERFAZ
-- ============================================================================

/*
    El listado de documentos filtra por estado de completitud para que
    el investigador vea primero los registros que faltan completar.
*/

CREATE INDEX IF NOT EXISTS idx_documentos_estado_completitud
    ON documentos (estado_completitud, fecha_registro DESC);

CREATE INDEX IF NOT EXISTS idx_documentos_origen_registro
    ON documentos (origen_registro);


-- ============================================================================
-- 10. RESTRICCIONES DE VALORES PERMITIDOS
-- ============================================================================

/*
    Se agregan con comprobación previa porque ADD CONSTRAINT no admite
    IF NOT EXISTS en PostgreSQL 16.
*/

DO $$
BEGIN

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'chk_documentos_origen_registro'
    ) THEN

        ALTER TABLE documentos
        ADD CONSTRAINT chk_documentos_origen_registro
        CHECK (origen_registro IN ('MANUAL', 'PDF', 'EXCEL'));

    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'chk_documentos_estado_completitud'
    ) THEN

        ALTER TABLE documentos
        ADD CONSTRAINT chk_documentos_estado_completitud
        CHECK (estado_completitud IN ('COMPLETO', 'INCOMPLETO', 'EN_REVISION'));

    END IF;

END
$$;


-- ============================================================================
-- 11. TABLA: IMPORTACIONES_EXCEL
-- ============================================================================

/*
    Registra cada importación de archivo Excel, para poder auditar de
    dónde provino cada documento y qué filas fallaron.

    IMPORTANTE:
        Guardar el resultado de cada importación permite justificar en
        la tesis cuántos registros se incorporaron al repositorio y con
        qué calidad de datos.
*/

CREATE TABLE IF NOT EXISTS importaciones_excel
(
    id_importacion BIGSERIAL PRIMARY KEY,

    -- Usuario que realizó la importación.
    id_usuario BIGINT NOT NULL,

    -- Nombre original del archivo Excel.
    nombre_archivo VARCHAR(500) NOT NULL,

    -- Fecha y hora de la importación.
    fecha_hora_importacion TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Cantidades del proceso.
    total_filas INTEGER NOT NULL DEFAULT 0,
    filas_importadas INTEGER NOT NULL DEFAULT 0,
    filas_duplicadas INTEGER NOT NULL DEFAULT 0,
    filas_completadas INTEGER NOT NULL DEFAULT 0,
    filas_con_error INTEGER NOT NULL DEFAULT 0,

    -- Detalle en JSON de las filas que no se importaron y por qué.
    detalle_resultado JSONB,

    CONSTRAINT chk_importaciones_cantidades
        CHECK (
            total_filas >= 0
            AND filas_importadas >= 0
            AND filas_duplicadas >= 0
            AND filas_completadas >= 0
            AND filas_con_error >= 0
        ),

    CONSTRAINT fk_importaciones_usuarios
        FOREIGN KEY (id_usuario)
        REFERENCES usuarios (id_usuario)
        ON UPDATE CASCADE
        ON DELETE RESTRICT
);

COMMENT ON TABLE importaciones_excel IS
'Registro de cada importación masiva de trabajos de grado desde un archivo Excel.';

COMMENT ON COLUMN importaciones_excel.detalle_resultado IS
'Detalle por fila de la importación: cargada, duplicada, completada o con error.';


-- ============================================================================
-- 12. CONFIRMAR LA TRANSACCIÓN
-- ============================================================================

COMMIT;


-- ============================================================================
-- 13. VERIFICACIÓN FINAL
-- ============================================================================

SELECT
    column_name AS columna,
    data_type AS tipo,
    is_nullable AS admite_nulo
FROM
    information_schema.columns
WHERE
    table_schema = 'public'
    AND table_name = 'documentos'
    AND column_name IN (
        'codigo_biblioteca_original',
        'codigo_biblioteca_normalizado',
        'huella_metadatos',
        'origen_registro',
        'estado_completitud',
        'fecha_hora_ultima_actualizacion'
    )
ORDER BY
    column_name;


SELECT
    indexname AS indice
FROM
    pg_indexes
WHERE
    schemaname = 'public'
    AND tablename = 'documentos'
    AND indexname IN (
        'uq_documentos_hash_sha256',
        'uq_documentos_codigo_biblioteca',
        'idx_documentos_huella_metadatos',
        'idx_documentos_estado_completitud',
        'idx_documentos_origen_registro'
    )
ORDER BY
    indexname;


-- ============================================================
-- FIN DEL SCRIPT
-- ============================================================
