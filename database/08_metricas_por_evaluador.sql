/*
===============================================================================
PROYECTO: Prototipo de búsqueda de trabajos de grado
SISTEMA: Comparación de los métodos Booleano, TF-IDF y BM25
BASE DE DATOS: tesis_busquedav01

ARCHIVO: 08_metricas_por_evaluador.sql
VERSIÓN DEL PROTOTIPO: 3.1
REVISIÓN DEL SCRIPT: 1.0
FECHA: 15/12/2026

DESCRIPCIÓN:
    Corrige un hallazgo metodológico del prototipo: las métricas
    calculadas a partir de los juicios de relevancia de un evaluador
    podían sobrescribir las de otro evaluador.

PROBLEMA:
    La tabla juicios_relevancia guarda un juicio por
    (consulta, documento, usuario). En cambio, metricas_evaluacion se
    identificaba por (consulta, método, umbral), SIN el usuario.

    Cuando el método guardar_metricas() se ejecuta con un id_usuario
    concreto (por ejemplo al pulsar "calificar"), las métricas se
    calculan solo con los juicios de ESE usuario y luego se guardan con
    ON CONFLICT (id_consulta, metodo, umbral_relevancia). Si otro
    evaluador califica la misma consulta, sus métricas pisan a las del
    anterior. Como el panel estadístico lee la última fila guardada,
    el análisis terminaría mezclando / perdiendo evaluadores.

SOLUCIÓN:
    Se agrega la columna id_usuario BIGINT NULL a metricas_evaluacion:

        - Si id_usuario es NULL: las métricas se calcularon con el
          consenso de todos los evaluadores (comportamiento histórico).
        - Si id_usuario NO es NULL: las métricas se calcularon solo con
          los juicios de ese evaluador y quedan aisladas de los demás.

    Se reemplaza la restricción UNIQUE (id_consulta, metodo,
    umbral_relevancia) por:
        UNIQUE NULLS NOT DISTINCT (id_consulta, metodo,
                                   umbral_relevancia, id_usuario)

    NULLS NOT DISTINCT (PostgreSQL 15+) hace que dos filas con
    id_usuario NULL se sigan considerando la misma clave (consenso),
    mientras que filas de usuarios distintos conviven sin pisarse.

COMPATIBILIDAD:
    - Los valores existentes quedan con id_usuario NULL (consenso), de
      modo que el panel y la estadística siguen funcionando igual.
    - No se elimina ni modifica ningún dato histórico.
===============================================================================
*/

BEGIN;

-- ----------------------------------------------------------------------------
-- 1. AGREGAR COLUMNA id_usuario
-- ----------------------------------------------------------------------------

ALTER TABLE metricas_evaluacion
    ADD COLUMN IF NOT EXISTS id_usuario BIGINT;

COMMENT ON COLUMN metricas_evaluacion.id_usuario IS
    'Evaluador cuyos juicios se usaron para calcular las métricas. NULL = consenso de todos los evaluadores.';

-- ----------------------------------------------------------------------------
-- 2. LLAVE FORÁNEA HACIA USUARIOS (si no existe)
-- ----------------------------------------------------------------------------

DO $$
BEGIN

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'fk_metricas_usuarios'
    ) THEN

        ALTER TABLE metricas_evaluacion
        ADD CONSTRAINT fk_metricas_usuarios
        FOREIGN KEY (id_usuario)
        REFERENCES usuarios (id_usuario)
        ON UPDATE CASCADE
        ON DELETE SET NULL;

    END IF;

END
$$;

-- ----------------------------------------------------------------------------
-- 3. REEMPLAZAR LA RESTRICCIÓN ÚNICA
-- ----------------------------------------------------------------------------

DO $$
BEGIN

    IF EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'uq_metricas_consulta_metodo_umbral'
    ) THEN

        ALTER TABLE metricas_evaluacion
        DROP CONSTRAINT uq_metricas_consulta_metodo_umbral;

    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'uq_metricas_consulta_metodo_umbral_usuario'
    ) THEN

        ALTER TABLE metricas_evaluacion
        ADD CONSTRAINT uq_metricas_consulta_metodo_umbral_usuario
        UNIQUE NULLS NOT DISTINCT
            (id_consulta, metodo, umbral_relevancia, id_usuario);

    END IF;

END
$$;

-- ----------------------------------------------------------------------------
-- 4. ÍNDICE DE APOYO PARA CONSULTAS POR EVALUADOR
-- ----------------------------------------------------------------------------

CREATE INDEX IF NOT EXISTS idx_metricas_usuario
    ON metricas_evaluacion (id_usuario);

COMMIT;

-- ----------------------------------------------------------------------------
-- 5. VERIFICACIÓN FINAL
-- ----------------------------------------------------------------------------

SELECT
    column_name AS columna,
    data_type AS tipo,
    is_nullable AS admite_nulo
FROM information_schema.columns
WHERE table_schema = 'public'
  AND table_name = 'metricas_evaluacion'
  AND column_name IN ('id_consulta', 'metodo', 'umbral_relevancia', 'id_usuario')
ORDER BY column_name;

SELECT conname AS restriccion
FROM pg_constraint
WHERE conrelid = 'metricas_evaluacion'::regclass
  AND contype = 'u';
