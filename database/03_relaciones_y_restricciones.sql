
/*
===============================================================================
PROYECTO: Prototipo de búsqueda de trabajos de grado
SISTEMA: Comparación de los métodos Booleano, TF-IDF y BM25
BASE DE DATOS: tesis_busquedav01

ARCHIVO: 03_relaciones_y_restricciones.sql
VERSIÓN DEL PROTOTIPO: 1.0
REVISIÓN DEL SCRIPT: 1.0
FECHA: 22/11/2026

DESCRIPCIÓN:
    Establece las relaciones y restricciones de integridad referencial
    entre las tablas principales del repositorio.

TABLAS INVOLUCRADAS:
    1. documentos
    2. personas
    3. documento_personas

RELACIONES:
    documentos         1 ---- N documento_personas
    personas           1 ---- N documento_personas

REGLAS:
    - Toda relación debe apuntar a un documento existente.
    - Toda relación debe apuntar a una persona existente.
    - Un documento puede tener como máximo un autor.
    - Un documento puede tener varios tutores, asesores y revisores.
    - No se permite eliminar documentos o personas que tengan relaciones.

IMPORTANTE:
    - Ejecutar únicamente en tesis_busquedav01.
    - Requiere que el script 02_crear_tablas.sql se haya ejecutado.
    - No elimina ni modifica registros existentes.
    - Se recomienda ejecutar una sola vez.

HISTORIAL:
    22/11/2026 - Creación inicial del script de relaciones y restricciones.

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
-- 3. VERIFICAR LA BASE DE DATOS Y LAS TABLAS
-- ============================================================================

DO $$
BEGIN

    -- Comprobar que estamos trabajando en la base de datos correcta.
    IF current_database() <> 'tesis_busquedav01' THEN

        RAISE EXCEPTION
            'Base de datos incorrecta. Este script solamente debe ejecutarse en tesis_busquedav01.';

    END IF;


    -- Comprobar que existen las tres tablas principales.
    IF
        to_regclass('public.documentos') IS NULL
        OR to_regclass('public.personas') IS NULL
        OR to_regclass('public.documento_personas') IS NULL
    THEN

        RAISE EXCEPTION
            'No se encontraron todas las tablas requeridas. Ejecute primero el script 02_crear_tablas.sql.';

    END IF;


    -- Evitar duplicar las restricciones si el script ya fue ejecutado.
    IF EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname IN (
            'fk_documento_personas_documentos',
            'fk_documento_personas_personas'
        )
    ) THEN

        RAISE EXCEPTION
            'Las claves foráneas ya existen. Revise el esquema antes de volver a ejecutar este script.';

    END IF;


    -- Evitar duplicar los índices creados por este script.
    IF
        to_regclass('public.uq_documento_un_autor')
            IS NOT NULL
        OR to_regclass('public.idx_documento_personas_id_persona')
            IS NOT NULL
        OR to_regclass('public.idx_documento_personas_rol_documento')
            IS NOT NULL
    THEN

        RAISE EXCEPTION
            'Ya existen índices de este script. Revise el esquema antes de volver a ejecutarlo.';

    END IF;

END
$$;


-- ============================================================================
-- 4. CREAR RELACIÓN ENTRE DOCUMENTOS Y DOCUMENTO_PERSONAS
-- ============================================================================

/*
    RELACIÓN:

        documentos.id_documento
                    |
                    | 1
                    |
                    | N
        documento_personas.id_documento

    Un documento puede tener varios participantes relacionados.

    Ejemplo:
        Documento 1:
            Autor: Juan Pérez
            Tutor: María López
            Revisor: Carlos Fernández

    ON DELETE RESTRICT:
        Impide eliminar un documento si todavía tiene personas relacionadas.

    ON UPDATE CASCADE:
        Si cambia el identificador del documento, actualiza la referencia.
*/

ALTER TABLE documento_personas
ADD CONSTRAINT fk_documento_personas_documentos
FOREIGN KEY (id_documento)
REFERENCES documentos (id_documento)
ON UPDATE CASCADE
ON DELETE RESTRICT;


-- ============================================================================
-- 5. CREAR RELACIÓN ENTRE PERSONAS Y DOCUMENTO_PERSONAS
-- ============================================================================

/*
    RELACIÓN:

        personas.id_persona
                    |
                    | 1
                    |
                    | N
        documento_personas.id_persona

    Una persona puede participar en varios trabajos de grado.

    Ejemplo:
        María López puede ser tutora del documento 1,
        autora del documento 2 y revisora del documento 3.

    ON DELETE RESTRICT:
        Impide eliminar una persona que todavía esté relacionada
        con uno o varios documentos.
*/

ALTER TABLE documento_personas
ADD CONSTRAINT fk_documento_personas_personas
FOREIGN KEY (id_persona)
REFERENCES personas (id_persona)
ON UPDATE CASCADE
ON DELETE RESTRICT;


-- ============================================================================
-- 6. RESTRINGIR A UN MÁXIMO DE UN AUTOR POR DOCUMENTO
-- ============================================================================

/*
    Se crea un índice único parcial.

    ¿Qué significa?

    PostgreSQL solamente aplicará esta restricción a los registros
    cuyo rol sea AUTOR.

    Esto significa que:

        Documento 1:
            AUTOR: Juan Pérez       -- Permitido
            AUTOR: María López      -- No permitido

        Documento 2:
            AUTOR: Carlos López     -- Permitido
            TUTOR: Ana Fernández    -- Permitido
            TUTOR: Pedro García     -- Permitido
            REVISOR: Luis Pérez     -- Permitido

    IMPORTANTE:
        Esta restricción garantiza como máximo un autor por documento.

        No garantiza que cada documento tenga obligatoriamente un autor.
        Esa validación se realizará posteriormente desde Python.
*/

CREATE UNIQUE INDEX uq_documento_un_autor
ON documento_personas (id_documento)
WHERE rol = 'AUTOR';


-- ============================================================================
-- 7. CREAR ÍNDICE PARA BUSCAR RELACIONES POR PERSONA
-- ============================================================================

/*
    El índice facilita las consultas que necesitan encontrar todos
    los documentos asociados a una persona.

    Ejemplo:
        Obtener todos los trabajos de grado en los que participó
        una determinada persona.
*/

CREATE INDEX idx_documento_personas_id_persona
ON documento_personas (id_persona);


-- ============================================================================
-- 8. CREAR ÍNDICE PARA CONSULTAR PARTICIPANTES POR ROL
-- ============================================================================

/*
    Este índice facilita las consultas que buscan participantes
    según su rol y documento.

    Ejemplos:
        Obtener los autores de un documento.
        Obtener los tutores de un documento.
        Obtener los revisores de un documento.
*/

CREATE INDEX idx_documento_personas_rol_documento
ON documento_personas (rol, id_documento);


-- ============================================================================
-- 9. VERIFICAR LAS CLAVES FORÁNEAS
-- ============================================================================

/*
    Consulta las restricciones de integridad referencial creadas
    en la tabla DOCUMENTO_PERSONAS.
*/

SELECT
    tc.constraint_name AS nombre_restriccion,
    tc.table_name AS tabla,
    kcu.column_name AS columna,
    ccu.table_name AS tabla_referenciada,
    ccu.column_name AS columna_referenciada

FROM information_schema.table_constraints tc

INNER JOIN information_schema.key_column_usage kcu
    ON tc.constraint_name = kcu.constraint_name
    AND tc.constraint_schema = kcu.constraint_schema

INNER JOIN information_schema.constraint_column_usage ccu
    ON ccu.constraint_name = tc.constraint_name
    AND ccu.constraint_schema = tc.constraint_schema

WHERE
    tc.constraint_type = 'FOREIGN KEY'
    AND tc.table_schema = 'public'
    AND tc.table_name = 'documento_personas'

ORDER BY
    tc.constraint_name;


-- ============================================================================
-- 10. VERIFICAR LOS ÍNDICES
-- ============================================================================

SELECT
    indexname AS nombre_indice,
    indexdef AS definicion

FROM pg_indexes

WHERE
    schemaname = 'public'
    AND tablename = 'documento_personas'

ORDER BY
    indexname;


-- ============================================================================
-- 11. CONFIRMAR LA TRANSACCIÓN
-- ============================================================================

COMMIT;


/*
===============================================================================
FIN DEL SCRIPT 03_relaciones_y_restricciones.sql
===============================================================================
*/
