
/*
===============================================================================
PROYECTO: Prototipo de búsqueda de trabajos de grado
SISTEMA: Comparación de los métodos Booleano, TF-IDF y BM25
BASE DE DATOS: tesis_busquedav01

ARCHIVO: 06_columnas_abstract_keywords.sql
VERSIÓN DEL PROTOTIPO: 2.0
REVISIÓN DEL SCRIPT: 1.0
FECHA: 08/12/2026

DESCRIPCIÓN:
    Agrega a la tabla documentos las columnas que el módulo de
    identificación de metadatos (metadatos_pdf.py, versión 3.3) ya
    extrae pero que no existían en la estructura inicial:

        1. abstract_original / abstract_normalizado
        2. keywords_original / keywords_normalizadas
        3. programa_postgrado_original / programa_postgrado_normalizado
        4. programa_version_original
        5. programa_gestion_original
        6. programa_paralelo_original

    También agrega los campos de trazabilidad del procesamiento del PDF:

        7. finalidad_academica_original
        8. ubicacion_original
        9. requiere_revision_manual
       10. observaciones_procesamiento

MOTIVO:
    El formulario de carga de trabajos debe mostrar y permitir corregir
    estos datos, y el campo texto_busqueda_combinado debe poder incluir
    el abstract y las keywords (en inglés) para que una consulta en
    inglés recupere documentos en español y viceversa.

IMPORTANTE:
    - Ejecutar únicamente en tesis_busquedav01.
    - Requiere los scripts 02 y 03 ejecutados correctamente.
    - El script es idempotente: utiliza ADD COLUMN IF NOT EXISTS.
    - No elimina ni modifica los datos existentes.

HISTORIAL:
    08/12/2026 - Creación inicial del script.
               - Incorporación de abstract y keywords.
               - Incorporación de datos del programa de postgrado.
               - Incorporación de campos de trazabilidad del PDF.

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
-- 3. VERIFICAR LA BASE DE DATOS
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
-- 4. ABSTRACT Y KEYWORDS
-- ============================================================================

/*
    El abstract es la versión en inglés del resumen y las keywords la
    versión en inglés de las palabras clave.

    Se almacenan por separado porque:
        1. El usuario debe poder corregirlos de forma independiente.
        2. Permiten recuperar documentos con consultas en inglés.
        3. La tesis compara métodos sobre un corpus bilingüe parcial.
*/

ALTER TABLE documentos
    ADD COLUMN IF NOT EXISTS abstract_original TEXT;

ALTER TABLE documentos
    ADD COLUMN IF NOT EXISTS abstract_normalizado TEXT;

ALTER TABLE documentos
    ADD COLUMN IF NOT EXISTS keywords_original TEXT;

ALTER TABLE documentos
    ADD COLUMN IF NOT EXISTS keywords_normalizadas TEXT;

COMMENT ON COLUMN documentos.abstract_original IS
'Abstract original en inglés, extraído del documento.';

COMMENT ON COLUMN documentos.abstract_normalizado IS
'Abstract normalizado para los motores de búsqueda.';

COMMENT ON COLUMN documentos.keywords_original IS
'Keywords originales en inglés, separadas por coma.';

COMMENT ON COLUMN documentos.keywords_normalizadas IS
'Keywords normalizadas, conservando la separación entre expresiones.';


-- ============================================================================
-- 5. PROGRAMA DE POSTGRADO
-- ============================================================================

/*
    Solo aplica a trabajos de postgrado (maestría, doctorado,
    especialidad). En pregrado quedan en NULL.

    Se separa el nombre del programa de sus datos administrativos
    (versión, gestión y paralelo), tal como los identifica
    metadatos_pdf.py en su versión 3.1 y posteriores.
*/

ALTER TABLE documentos
    ADD COLUMN IF NOT EXISTS programa_postgrado_original TEXT;

ALTER TABLE documentos
    ADD COLUMN IF NOT EXISTS programa_postgrado_normalizado TEXT;

ALTER TABLE documentos
    ADD COLUMN IF NOT EXISTS programa_version_original VARCHAR(100);

ALTER TABLE documentos
    ADD COLUMN IF NOT EXISTS programa_gestion_original VARCHAR(100);

ALTER TABLE documentos
    ADD COLUMN IF NOT EXISTS programa_paralelo_original VARCHAR(100);

COMMENT ON COLUMN documentos.programa_postgrado_original IS
'Nombre del programa de postgrado tal como aparece en la carátula.';

COMMENT ON COLUMN documentos.programa_version_original IS
'Versión del programa de postgrado (por ejemplo: VERSIÓN III).';

COMMENT ON COLUMN documentos.programa_gestion_original IS
'Gestión o periodo académico (por ejemplo: GESTIÓN 2022-2023).';

COMMENT ON COLUMN documentos.programa_paralelo_original IS
'Paralelo del programa de postgrado (por ejemplo: PARALELO A).';


-- ============================================================================
-- 6. TRAZABILIDAD DEL PROCESAMIENTO DEL PDF
-- ============================================================================

/*
    Estos campos permiten auditar qué hizo el módulo de metadatos y
    qué decisiones tomó el usuario en el formulario de revisión.

    Son necesarios para la sección de metodología de la tesis: permiten
    medir cuántos documentos requirieron corrección manual y en qué
    campos, lo que es un resultado relevante del prototipo.
*/

ALTER TABLE documentos
    ADD COLUMN IF NOT EXISTS finalidad_academica_original TEXT;

ALTER TABLE documentos
    ADD COLUMN IF NOT EXISTS ubicacion_original VARCHAR(200);

ALTER TABLE documentos
    ADD COLUMN IF NOT EXISTS requiere_revision_manual BOOLEAN NOT NULL DEFAULT FALSE;

ALTER TABLE documentos
    ADD COLUMN IF NOT EXISTS observaciones_procesamiento TEXT;

COMMENT ON COLUMN documentos.finalidad_academica_original IS
'Fragmento de la carátula que indica la finalidad académica (PARA OPTAR A...).';

COMMENT ON COLUMN documentos.requiere_revision_manual IS
'Indica si la identificación automática de metadatos dejó campos pendientes.';

COMMENT ON COLUMN documentos.observaciones_procesamiento IS
'Observaciones generadas por metadatos_pdf.py durante la identificación.';


-- ============================================================================
-- 7. ÍNDICE PARA EL TEXTO COMBINADO
-- ============================================================================

/*
    El texto_busqueda_combinado se utiliza en cada consulta para
    construir el índice invertido en memoria. Un índice B-tree no
    acelera las búsquedas de subcadenas, pero sí acelera el filtrado
    de documentos con texto vacío (que deben excluirse de los motores).

    No se crea un índice GIN de texto completo porque los tres motores
    implementan su propia recuperación en Python: delegar la búsqueda
    a PostgreSQL invalidaría la comparación de métodos.
*/

CREATE INDEX IF NOT EXISTS idx_documentos_texto_combinado_no_nulo
    ON documentos (id_documento)
    WHERE texto_busqueda_combinado IS NOT NULL
      AND texto_busqueda_combinado <> '';


-- ============================================================================
-- 8. CONFIRMAR LA TRANSACCIÓN
-- ============================================================================

COMMIT;


-- ============================================================================
-- 9. VERIFICACIÓN FINAL
-- ============================================================================

SELECT
    column_name AS columna,
    data_type AS tipo
FROM
    information_schema.columns
WHERE
    table_schema = 'public'
    AND table_name = 'documentos'
    AND column_name IN (
        'abstract_original',
        'abstract_normalizado',
        'keywords_original',
        'keywords_normalizadas',
        'programa_postgrado_original',
        'programa_postgrado_normalizado',
        'programa_version_original',
        'programa_gestion_original',
        'programa_paralelo_original',
        'finalidad_academica_original',
        'ubicacion_original',
        'requiere_revision_manual',
        'observaciones_procesamiento'
    )
ORDER BY
    column_name;


-- ============================================================
-- FIN DEL SCRIPT
-- ============================================================
