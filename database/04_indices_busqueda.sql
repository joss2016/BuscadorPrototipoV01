
/*
===============================================================================
PROYECTO: Prototipo de búsqueda de trabajos de grado
SISTEMA: Comparación de los métodos Booleano, TF-IDF y BM25
BASE DE DATOS: tesis_busquedav01

ARCHIVO: 04_indices_busqueda.sql
VERSIÓN DEL PROTOTIPO: 1.0
REVISIÓN DEL SCRIPT: 1.0
FECHA: 22/11/2026

DESCRIPCIÓN:
    Crea índices convencionales de PostgreSQL para optimizar consultas
    y filtros sobre los datos del repositorio.

TABLAS INVOLUCRADAS:
    1. documentos
    2. personas

ÍNDICES:
    DOCUMENTOS:
        idx_documentos_titulo_normalizado
        idx_documentos_tipo_trabajo
        idx_documentos_nivel_academico
        idx_documentos_anio_publicacion

    PERSONAS:
        idx_personas_nombre_normalizado

IMPORTANTE:
    - Ejecutar únicamente en tesis_busquedav01.
    - Requiere los scripts 02 y 03 ejecutados correctamente.
    - No elimina ni modifica registros.
    - No crea todavía índices especializados para TF-IDF o BM25.
    - Los índices de texto completo se evaluarán posteriormente.

HISTORIAL:
    22/11/2026 - Creación inicial del script.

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
-- 3. VERIFICAR LAS TABLAS E ÍNDICES
-- ============================================================================

DO $$
BEGIN

    -- Comprobar que estamos en la base de datos correcta.
    IF current_database() <> 'tesis_busquedav01' THEN

        RAISE EXCEPTION
            'Base de datos incorrecta. Este script solamente debe ejecutarse en tesis_busquedav01.';

    END IF;


    -- Comprobar que existen las tablas necesarias.
    IF
        to_regclass('public.documentos') IS NULL
        OR to_regclass('public.personas') IS NULL
        OR to_regclass('public.documento_personas') IS NULL
    THEN

        RAISE EXCEPTION
            'No se encontraron todas las tablas necesarias. Verifique los scripts anteriores.';

    END IF;


    -- Evitar duplicar los índices si el script ya fue ejecutado.
    IF
        to_regclass('public.idx_documentos_titulo_normalizado') IS NOT NULL
        OR to_regclass('public.idx_documentos_tipo_trabajo') IS NOT NULL
        OR to_regclass('public.idx_documentos_nivel_academico') IS NOT NULL
        OR to_regclass('public.idx_documentos_anio_publicacion') IS NOT NULL
        OR to_regclass('public.idx_personas_nombre_normalizado') IS NOT NULL
    THEN

        RAISE EXCEPTION
            'Ya existen índices de este script. Revise el esquema antes de volver a ejecutarlo.';

    END IF;

END
$$;


-- ============================================================================
-- 4. ÍNDICES DE LA TABLA DOCUMENTOS
-- ============================================================================


-- ---------------------------------------------------------------------------
-- 4.1. ÍNDICE PARA EL TÍTULO NORMALIZADO
-- ---------------------------------------------------------------------------

/*
    Facilita las consultas por coincidencia exacta del título normalizado
    y determinadas búsquedas ordenadas por este campo.

    No sustituye los índices especializados de recuperación textual
    que implementaremos posteriormente.
*/

CREATE INDEX idx_documentos_titulo_normalizado
ON documentos (titulo_normalizado);

COMMENT ON INDEX idx_documentos_titulo_normalizado IS
'Índice B-tree para consultas por título normalizado de los trabajos de grado.';


-- ---------------------------------------------------------------------------
-- 4.2. ÍNDICE PARA EL TIPO DE TRABAJO
-- ---------------------------------------------------------------------------

/*
    Facilita filtrar documentos por tipo de trabajo.

    Ejemplos:
        Tesis de Grado
        Proyecto de Grado
        Trabajo Dirigido
*/

CREATE INDEX idx_documentos_tipo_trabajo
ON documentos (tipo_trabajo_normalizado);

COMMENT ON INDEX idx_documentos_tipo_trabajo IS
'Índice B-tree para filtrar trabajos de grado por tipo de trabajo normalizado.';


-- ---------------------------------------------------------------------------
-- 4.3. ÍNDICE PARA EL NIVEL ACADÉMICO
-- ---------------------------------------------------------------------------

/*
    Facilita filtrar documentos por nivel académico.

    Valores:
        PREGRADO
        POSTGRADO
*/

CREATE INDEX idx_documentos_nivel_academico
ON documentos (nivel_academico);

COMMENT ON INDEX idx_documentos_nivel_academico IS
'Índice B-tree para filtrar trabajos de grado por nivel académico.';


-- ---------------------------------------------------------------------------
-- 4.4. ÍNDICE PARA EL AÑO DE PUBLICACIÓN
-- ---------------------------------------------------------------------------

/*
    Facilita consultas por año o intervalo de años.

    Ejemplos:
        Trabajos publicados en 2024.
        Trabajos publicados entre 2020 y 2025.
*/

CREATE INDEX idx_documentos_anio_publicacion
ON documentos (anio_publicacion);

COMMENT ON INDEX idx_documentos_anio_publicacion IS
'Índice B-tree para consultar trabajos de grado por año de publicación.';


-- ============================================================================
-- 5. ÍNDICE DE LA TABLA PERSONAS
-- ============================================================================


-- ---------------------------------------------------------------------------
-- 5.1. ÍNDICE PARA EL NOMBRE NORMALIZADO
-- ---------------------------------------------------------------------------

/*
    Facilita localizar personas mediante su nombre normalizado.

    Ejemplo:
        Buscar los documentos asociados a un autor determinado.

    La relación con los documentos se realiza mediante:
        PERSONAS
        DOCUMENTO_PERSONAS
*/

CREATE INDEX idx_personas_nombre_normalizado
ON personas (nombre_normalizado);

COMMENT ON INDEX idx_personas_nombre_normalizado IS
'Índice B-tree para localizar personas por nombre normalizado.';


-- ============================================================================
-- 6. VERIFICAR LOS ÍNDICES CREADOS
-- ============================================================================

/*
    Consulta los índices creados en las tablas DOCUMENTOS y PERSONAS.

    También aparecerán los índices creados automáticamente por PostgreSQL
    para las claves primarias y restricciones de unicidad.
*/

SELECT
    tablename AS nombre_tabla,
    indexname AS nombre_indice,
    indexdef AS definicion

FROM pg_indexes

WHERE
    schemaname = 'public'
    AND tablename IN (
        'documentos',
        'personas'
    )

ORDER BY
    tablename,
    indexname;


-- ============================================================================
-- 7. FINALIZAR TRANSACCIÓN
-- ============================================================================

COMMIT;


/*
===============================================================================
FIN DEL SCRIPT 04_indices_busqueda.sql
===============================================================================
*/


/* Listado de indices por tabla (opcional no es parte del script original,solo para fines de verificacion)*/
/*
SELECT
    indexname,
    tablename
FROM pg_indexes
WHERE schemaname = 'public'
  AND indexname IN (
      'idx_documentos_titulo_normalizado',
      'idx_documentos_tipo_trabajo',
      'idx_documentos_nivel_academico',
      'idx_documentos_anio_publicacion',
      'idx_personas_nombre_normalizado'
  )
ORDER BY tablename, indexname;
*/