
/*
===============================================================================
PROYECTO: Prototipo de búsqueda de trabajos de grado
SISTEMA: Comparación de los métodos Booleano, TF-IDF y BM25
BASE DE DATOS: tesis_busquedav01

ARCHIVO: 02_crear_tablas.sql
VERSIÓN DEL PROTOTIPO: 1.0
REVISIÓN DEL SCRIPT: 1.2
FECHA DE REVISIÓN: 22/11/2026

DESCRIPCIÓN:
    Crea la estructura inicial de las tablas principales del repositorio
    de trabajos de grado.

    Tablas:
        1. documentos
        2. personas
        3. documento_personas

CRITERIO DE ORGANIZACIÓN DE LOS CAMPOS:

    NIVEL 1 - CAMPOS PRIORITARIOS:
        1. Título
        2. Tipo de trabajo
        3. Nivel académico
        4. Autor
        5. Resumen
        6. Palabras clave
        7. Año de publicación

    NIVEL 2 - CAMPOS EXPERIMENTALES:
        1. Objetivo general
        2. Hipótesis
        3. Resultados
        4. Conclusiones

    Los autores se almacenan en las tablas PERSONAS y DOCUMENTO_PERSONAS,
    debido a que un documento puede tener uno o varios participantes
    relacionados con diferentes roles.

    El campo TEXTO_BUSQUEDA_COMBINADO será construido posteriormente
    desde Python, respetando el orden de prioridad establecido.

IMPORTANTE:
    - Ejecutar únicamente en la base de datos tesis_busquedav01.
    - Este script está diseñado para una creación inicial desde cero.
    - No elimina ni modifica tablas existentes.
    - Si encuentra alguna de las tres tablas principales, se detiene.
    - Las claves foráneas se incorporarán en el script 03 correspondiente.

HISTORIAL:
    21/11/2026 - Versión inicial.
    22/11/2026 - Reorganización de campos por niveles de importancia.
               - Incorporación de tipo de trabajo original y normalizado.
               - Conservación de palabras clave como frases.
               - Campo combinado opcional para experimentación.
               - Simplificación de la estructura del repositorio.

===============================================================================
*/


-- ============================================================================
-- 1. VERIFICAR LA BASE DE DATOS ACTUAL
-- ============================================================================

-- Esta consulta permite comprobar en qué base de datos estamos trabajando.
SELECT current_database();


-- ============================================================================
-- 2. INICIAR TRANSACCIÓN
-- ============================================================================

BEGIN;


-- ============================================================================
-- 3. VERIFICAR QUE LAS TABLAS NO EXISTAN
-- ============================================================================

/*
    Se comprueba si alguna de las tres tablas ya existe.

    Si encuentra alguna, genera un error y detiene la ejecución.
    Esto evita sobrescribir accidentalmente una estructura anterior.
*/

DO $$
BEGIN

    IF
        to_regclass('public.documentos') IS NOT NULL
        OR to_regclass('public.personas') IS NOT NULL
        OR to_regclass('public.documento_personas') IS NOT NULL
    THEN

        RAISE EXCEPTION
            'No se puede continuar: ya existe al menos una de las tablas principales. Revise el esquema antes de ejecutar este script.';

    END IF;

END
$$;


-- ============================================================================
-- 4. TABLA: DOCUMENTOS
-- ============================================================================

/*
    Almacena la información bibliográfica y el contenido textual de cada
    trabajo de grado.

    Los campos se organizan respetando los niveles de importancia definidos
    para la investigación.

    NIVEL 1:
        Título
        Tipo de trabajo
        Nivel académico
        Autor (relación externa con PERSONAS)
        Resumen
        Palabras clave
        Año

    NIVEL 2:
        Objetivo general
        Hipótesis
        Resultados
        Conclusiones

    CAMPOS COMPLEMENTARIOS:
        Texto combinado
        Información del archivo PDF
        Estado y fechas de registro.
*/

CREATE TABLE documentos
(
    -- ------------------------------------------------------------------------
    -- Identificador principal
    -- ------------------------------------------------------------------------

    id_documento BIGSERIAL PRIMARY KEY,


    -- ========================================================================
    -- NIVEL 1: CAMPOS PRIORITARIOS
    -- ========================================================================


    -- ------------------------------------------------------------------------
    -- 1. TÍTULO
    -- ------------------------------------------------------------------------

    -- Título tal como aparece en el documento original.
    titulo_original TEXT NOT NULL,

    -- Título procesado y normalizado para las búsquedas.
    titulo_normalizado TEXT,


    -- ------------------------------------------------------------------------
    -- 2. TIPO DE TRABAJO
    -- ------------------------------------------------------------------------

    -- Ejemplos: Tesis de Grado, Proyecto de Grado, Trabajo Dirigido.
    tipo_trabajo_original VARCHAR(150),

    -- Versión normalizada del tipo de trabajo.
    tipo_trabajo_normalizado VARCHAR(150),


    -- ------------------------------------------------------------------------
    -- 3. NIVEL ACADÉMICO
    -- ------------------------------------------------------------------------

    /*
        Clasificación del trabajo:

        PREGRADO:
            Trabajos de grado correspondientes a licenciatura.

        POSTGRADO:
            Trabajos correspondientes a maestría o doctorado.

        Se utiliza un único campo porque no necesitamos mantener
        simultáneamente grado_academico y nivel_academico.
    */

    nivel_academico VARCHAR(30),

    
    -- ------------------------------------------------------------------------
    -- 4. AUTOR
    -- ------------------------------------------------------------------------

    /*
        Los autores no se almacenan directamente en esta tabla.

        Se relacionan mediante:
            PERSONAS
            DOCUMENTO_PERSONAS

        Esto permite registrar autores, tutores, asesores y revisores,
        evitando duplicar información de personas.
    */


    -- ------------------------------------------------------------------------
    -- 5. RESUMEN
    -- ------------------------------------------------------------------------

    -- Resumen original extraído del documento.
    resumen_original TEXT,

    -- Resumen normalizado para los motores de búsqueda.
    resumen_normalizado TEXT,


    -- ------------------------------------------------------------------------
    -- 6. PALABRAS CLAVE
    -- ------------------------------------------------------------------------

    /*
        Se almacenan las palabras clave como texto, conservando las frases.

        Ejemplos:
            lógica difusa, agentes inteligentes artificiales,
            TF-IDF, modelo booleano, redes bayesianas.

        La coma separa una palabra clave de otra.
        Los espacios internos forman parte de cada expresión.

        No se separan las frases en registros individuales.
    */

    -- Palabras clave tal como aparecen en el documento.
    palabras_clave_original TEXT,

    -- Palabras clave normalizadas, conservando la separación entre frases.
    palabras_clave_normalizadas TEXT,


    -- ------------------------------------------------------------------------
    -- 7. AÑO DE PUBLICACIÓN
    -- ------------------------------------------------------------------------

    anio_publicacion INTEGER,


    -- ========================================================================
    -- NIVEL 2: CAMPOS EXPERIMENTALES
    -- ========================================================================


    -- ------------------------------------------------------------------------
    -- 8. OBJETIVO GENERAL
    -- ------------------------------------------------------------------------

    -- Objetivo general original.
    objetivo_general_original TEXT,

    -- Objetivo general normalizado.
    objetivo_general_normalizado TEXT,


    -- ------------------------------------------------------------------------
    -- 9. HIPÓTESIS
    -- ------------------------------------------------------------------------

    -- Hipótesis original.
    hipotesis_original TEXT,

    -- Hipótesis normalizada.
    hipotesis_normalizada TEXT,


    -- ------------------------------------------------------------------------
    -- 10. RESULTADOS
    -- ------------------------------------------------------------------------

    -- Resultados originales del trabajo.
    resultados_original TEXT,

    -- Resultados normalizados.
    resultados_normalizados TEXT,


    -- ------------------------------------------------------------------------
    -- 11. CONCLUSIONES
    -- ------------------------------------------------------------------------

    -- Conclusiones originales del trabajo.
    conclusiones_original TEXT,

    -- Conclusiones normalizadas.
    conclusiones_normalizados TEXT,


    -- ========================================================================
    -- CAMPOS COMPLEMENTARIOS Y EXPERIMENTALES
    -- ========================================================================


    -- ------------------------------------------------------------------------
    -- TEXTO COMBINADO PARA BÚSQUEDA
    -- ------------------------------------------------------------------------

    /*
        Campo opcional que contendrá la concatenación de los campos
        normalizados.

        Su construcción se realizará posteriormente desde Python.

        ORDEN DE CONCATENACIÓN:

        NIVEL 1:
            1. Título
            2. Tipo de trabajo
            3. Nivel académico
            4. Autor
            5. Resumen
            6. Palabras clave
            7. Año de publicación

        NIVEL 2:
            8. Objetivo general
            9. Hipótesis
            10. Resultados
            11. Conclusiones

        El autor se obtendrá mediante la relación entre DOCUMENTOS,
        DOCUMENTO_PERSONAS y PERSONAS.

        Este campo es experimental y podrá modificarse o dejar de utilizarse
        sin eliminar los campos individuales.

        IMPORTANTE:
            El orden de concatenación no representa por sí mismo una
            ponderación matemática para TF-IDF o BM25.
    */

    texto_busqueda_combinado TEXT,


    -- ------------------------------------------------------------------------
    -- INFORMACIÓN DEL ARCHIVO PDF
    -- ------------------------------------------------------------------------

    -- Nombre original del archivo PDF.
    nombre_archivo_original VARCHAR(500),

    -- Ruta donde se encuentra almacenado el archivo.
    ruta_archivo TEXT,

    -- Huella digital SHA-256 para identificar archivos duplicados.
    hash_sha256 CHAR(64),


    -- ------------------------------------------------------------------------
    -- CONTROL DEL REGISTRO
    -- ------------------------------------------------------------------------

    /*
        Estados posibles:

        PENDIENTE: documento registrado, pendiente de revisión.
        PROCESADO: documento procesado correctamente.
        OBSERVADO: documento que requiere revisión manual.
        ERROR: se produjo algún problema durante su procesamiento.
    */

    estado_registro VARCHAR(30) NOT NULL DEFAULT 'PENDIENTE',

    -- Fecha y hora de registro.
    fecha_registro TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,


    -- ------------------------------------------------------------------------
    -- RESTRICCIONES
    -- ------------------------------------------------------------------------

    CONSTRAINT chk_documentos_nivel_academico
        CHECK (
            nivel_academico IS NULL
            OR nivel_academico IN ('PREGRADO', 'POSTGRADO')
        ),

    CONSTRAINT chk_documentos_anio
        CHECK (
            anio_publicacion IS NULL
            OR anio_publicacion BETWEEN 1979 AND 2100
        ),

    CONSTRAINT chk_documentos_hash
        CHECK (
            hash_sha256 IS NULL
            OR hash_sha256 ~ '^[a-fA-F0-9]{64}$'
        ),

    CONSTRAINT chk_documentos_estado
        CHECK (
            estado_registro IN (
                'PENDIENTE',
                'PROCESADO',
                'OBSERVADO',
                'ERROR'
            )
        )

);


-- ============================================================================
-- 5. TABLA: PERSONAS
-- ============================================================================

/*
    Almacena los datos de las personas que participan en los trabajos
    de grado.

    Una persona puede estar relacionada con varios documentos.

    Ejemplos de roles:
        AUTOR
        TUTOR
        ASESOR
        REVISOR
*/

CREATE TABLE personas
(
    -- Identificador principal.
    id_persona BIGSERIAL PRIMARY KEY,

    -- Nombre completo tal como aparece en el documento.
    nombre_completo VARCHAR(300) NOT NULL,

    -- Nombre normalizado para facilitar las búsquedas.
    nombre_normalizado VARCHAR(300),

    -- Fecha y hora de registro.
    fecha_registro TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP

);


-- ============================================================================
-- 6. TABLA: DOCUMENTO_PERSONAS
-- ============================================================================

/*
    Tabla intermedia que relaciona documentos con personas.

    Permite identificar quién participa en cada trabajo y cuál es su rol.

    Ejemplo:

        Documento: Sistema de gestión archivística

        Persona 1: Juan Pérez
        Rol: AUTOR

        Persona 2: María López
        Rol: TUTOR

    La tabla permite registrar varios participantes y mantener el orden
    de aparición de cada uno.

    Las claves foráneas se incorporarán en el script 03.
*/

CREATE TABLE documento_personas
(
    -- Identificador principal.
    id_documento_persona BIGSERIAL PRIMARY KEY,

    -- Identificador del documento relacionado.
    id_documento BIGINT NOT NULL,

    -- Identificador de la persona relacionada.
    id_persona BIGINT NOT NULL,

    -- Rol que desempeña la persona en el documento.
    rol VARCHAR(30) NOT NULL,

    -- Designación original encontrada en el documento.
    -- Ejemplo: Tutor metodológico, Tutor académico.
    designacion_original VARCHAR(150),

    -- Orden de aparición de la persona.
    orden SMALLINT NOT NULL DEFAULT 1,

    -- Fecha y hora de registro.
    fecha_registro TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,


    -- ------------------------------------------------------------------------
    -- RESTRICCIONES
    -- ------------------------------------------------------------------------

    -- Evita registrar dos veces la misma persona con el mismo rol
    -- dentro de un mismo documento.
    CONSTRAINT uq_documento_persona_rol
        UNIQUE (id_documento, id_persona, rol),

    -- Roles permitidos.
    CONSTRAINT chk_documento_personas_rol
        CHECK (
            rol IN (
                'AUTOR',
                'TUTOR',
                'ASESOR',
                'REVISOR'
            )
        ),

    -- El orden debe ser positivo.
    CONSTRAINT chk_documento_personas_orden
        CHECK (orden > 0)

);


-- ============================================================================
-- 7. CONFIRMAR LA CREACIÓN DE LAS TABLAS
-- ============================================================================

/*
    Se consulta el catálogo de PostgreSQL para verificar que las tres
    tablas principales fueron creadas correctamente.
*/

SELECT
    table_name AS nombre_tabla
FROM
    information_schema.tables
WHERE
    table_schema = 'public'
    AND table_name IN (
        'documentos',
        'personas',
        'documento_personas'
    )
ORDER BY
    table_name;


-- ============================================================================
-- 8. FINALIZAR TRANSACCIÓN
-- ============================================================================

-- Confirma los cambios realizados.
COMMIT;


/*
===============================================================================
FIN DEL SCRIPT 02_crear_tablas.sql
===============================================================================
*/
