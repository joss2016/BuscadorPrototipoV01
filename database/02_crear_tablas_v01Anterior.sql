
-- ============================================================
-- PROYECTO: Prototipo de búsqueda de trabajos de grado
-- VERSIÓN DEL PROTOTIPO: 1.0
-- ARCHIVO: 02_crear_tablas.sql
--
-- DESCRIPCIÓN:
-- Crea las tablas principales para almacenar y administrar
-- la información de los trabajos de grado de la Carrera
-- de Informática de la Universidad Mayor de San Andrés.
--
-- BASE DE DATOS: tesis_busquedav01
-- MOTOR: PostgreSQL
-- CODIFICACIÓN: UTF8
-- ZONA HORARIA DE REFERENCIA: America/La_Paz (UTC-04:00)
--
-- DEPENDENCIA:
-- Requiere que previamente se haya creado la base de datos
-- tesis_busquedav01 mediante el script 01_crear_base_datos.sql.
--
-- IMPORTANTE:
-- 1. Ejecutar este script conectado a tesis_busquedav01.
-- 2. CREATE TABLE IF NOT EXISTS evita intentar crear
--    nuevamente una tabla que ya existe.
-- 3. IF NOT EXISTS NO modifica la estructura de una tabla
--    existente ni agrega automáticamente columnas nuevas.
-- 4. Las claves foráneas se definirán en el script 03.
-- 5. Este script no elimina tablas ni registros existentes.
--
-- ============================================================
-- HISTORIAL DE MODIFICACIONES
-- ============================================================
--
-- Fecha       Hora      Versión   Descripción
-- ----------  --------  --------  ----------------------------
-- 21/11/2026  16:43:00  1.0       Creación inicial del script.
--
-- ============================================================


-- ============================================================
-- 1. TABLA: documentos
-- ============================================================
-- PROPÓSITO:
-- Almacena los datos generales y bibliográficos de cada
-- trabajo de grado registrado en el prototipo.
--
-- EJEMPLOS:
-- Título: Sistema de búsqueda de información académica.
-- Tipo: Tesis de Grado.
-- Nivel: Pregrado.
-- Año: 2024.
--
-- Los campos originales conservan el contenido extraído
-- del documento. Los campos normalizados almacenan una
-- versión preparada para búsquedas y procesamiento.
-- ============================================================

CREATE TABLE IF NOT EXISTS documentos (

    -- Identificador único de cada documento.
    id_documento BIGSERIAL PRIMARY KEY,

    -- Título tal como aparece originalmente en el PDF.
    titulo_original TEXT NOT NULL,

    -- Título normalizado para facilitar su recuperación.
    titulo_normalizado TEXT,

    -- Título principal sin la denominación de un módulo,
    -- cuando el documento corresponda a un sistema modular.
    titulo_base TEXT,

    -- Nombre del módulo, si corresponde.
    -- Ejemplo: Módulo de Afiliación.
    nombre_modulo TEXT,

    -- Tipo de trabajo académico.
    -- Ejemplos: Tesis de Grado, Proyecto de Grado.
    tipo_trabajo VARCHAR(100),

    -- Nivel académico.
    -- Ejemplos: Pregrado, Maestría, Doctorado.
    nivel_academico VARCHAR(80),

    -- Grado académico al que corresponde el trabajo.
    grado_academico VARCHAR(150),

    -- Facultad, carrera o programa académico.
    unidad_academica VARCHAR(250),

    -- Año de publicación o defensa del trabajo.
    anio_publicacion INTEGER,

    -- Resumen original extraído del documento.
    resumen_original TEXT,

    -- Resumen normalizado para la búsqueda.
    resumen_normalizado TEXT,

    -- Objetivo general en su forma original.
    objetivo_general_original TEXT,

    -- Objetivo general normalizado.
    objetivo_general_normalizado TEXT,

    -- Hipótesis original, si existe.
    hipotesis_original TEXT,

    -- Hipótesis normalizada.
    hipotesis_normalizada TEXT,

    -- Resultados originales identificados.
    resultados_original TEXT,

    -- Resultados normalizados.
    resultados_normalizados TEXT,

    -- Conclusiones originales.
    conclusiones_original TEXT,

    -- Conclusiones normalizadas.
    conclusiones_normalizadas TEXT,

    -- Nombre original del archivo PDF.
    nombre_archivo_original VARCHAR(500),

    -- Ruta donde se conserva el archivo PDF.
    ruta_archivo TEXT,

    -- Huella digital SHA-256 del archivo.
    -- Permite identificar posibles documentos duplicados.
    hash_sha256 CHAR(64),

    -- Estado general del registro documental.
    -- Ejemplos: PENDIENTE, PROCESADO, OBSERVADO, ERROR.
    estado_registro VARCHAR(30) DEFAULT 'PENDIENTE',

    -- Fecha y hora de registro del documento.
    fecha_registro TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);


-- ============================================================
-- 2. TABLA: personas
-- ============================================================
-- PROPÓSITO:
-- Almacena los datos de las personas relacionadas con
-- los trabajos de grado.
--
-- EJEMPLOS:
-- Autor: Juan Pérez López.
-- Tutora: María Fernández.
--
-- Se separa esta información para evitar repetir los
-- nombres de una misma persona en diferentes documentos.
-- ============================================================

CREATE TABLE IF NOT EXISTS personas (

    -- Identificador único de la persona.
    id_persona BIGSERIAL PRIMARY KEY,

    -- Nombre tal como aparece en el documento.
    nombre_completo VARCHAR(300) NOT NULL,

    -- Nombre normalizado para facilitar comparaciones.
    nombre_normalizado VARCHAR(300),

    -- Fecha y hora de registro.
    fecha_registro TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);


-- ============================================================
-- 3. TABLA: documento_personas
-- ============================================================
-- PROPÓSITO:
-- Relaciona los documentos con las personas que participan
-- en su elaboración o supervisión.
--
-- ROLES ADMITIDOS:
-- AUTOR, TUTOR, ASESOR y REVISOR.
--
-- DESIGNACIÓN ORIGINAL:
-- Conserva la denominación exacta encontrada en el PDF.
--
-- EJEMPLO:
-- rol = TUTOR
-- designacion_original = Tutora metodológica
--
-- Esto permite normalizar los roles sin perder el texto
-- original que aparece en la portada.
-- ============================================================

CREATE TABLE IF NOT EXISTS documento_personas (

    -- Identificador único de la relación.
    id_documento_persona BIGSERIAL PRIMARY KEY,

    -- Identificador del documento relacionado.
    id_documento BIGINT NOT NULL,

    -- Identificador de la persona relacionada.
    id_persona BIGINT NOT NULL,

    -- Rol normalizado de la persona.
    rol VARCHAR(30) NOT NULL,

    -- Designación exacta encontrada en el documento.
    designacion_original VARCHAR(150),

    -- Orden de aparición en el documento.
    orden SMALLINT DEFAULT 1,

    -- Fecha y hora de registro.
    fecha_registro TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,

    -- Evita registrar dos veces la misma persona
    -- con el mismo rol en un mismo documento.
    CONSTRAINT uq_documento_persona_rol
        UNIQUE (id_documento, id_persona, rol),

    -- Controla los roles permitidos.
    CONSTRAINT chk_documento_personas_rol
        CHECK (rol IN ('AUTOR', 'TUTOR', 'ASESOR', 'REVISOR')),

    -- El orden debe ser positivo.
    CONSTRAINT chk_documento_personas_orden
        CHECK (orden > 0)
);


-- ============================================================
-- 4. TABLA: documento_secciones
-- ============================================================
-- PROPÓSITO:
-- Almacena las secciones identificadas durante el
-- procesamiento del contenido de los PDF.
--
-- EJEMPLOS:
-- Introducción, Planteamiento del problema,
-- Marco teórico, Metodología, Resultados y Conclusiones.
--
-- Se conserva tanto el contenido original como el
-- normalizado para permitir búsquedas y mostrar fragmentos
-- fieles al documento original.
-- ============================================================

CREATE TABLE IF NOT EXISTS documento_secciones (

    -- Identificador único de la sección.
    id_seccion BIGSERIAL PRIMARY KEY,

    -- Documento al que pertenece la sección.
    id_documento BIGINT NOT NULL,

    -- Identificador de la sección superior, si existe.
    -- Permitirá representar subsecciones jerárquicas.
    id_seccion_padre BIGINT,

    -- Tipo normalizado de sección.
    -- Ejemplo: MARCO_TEORICO, METODOLOGIA.
    tipo_seccion VARCHAR(100),

    -- Título original de la sección.
    titulo_original TEXT,

    -- Título normalizado.
    titulo_normalizado TEXT,

    -- Contenido original extraído del PDF.
    contenido_original TEXT,

    -- Contenido normalizado para la recuperación.
    contenido_normalizado TEXT,

    -- Numeración original de la sección.
    -- Ejemplo: 2.1.3.
    numero_seccion VARCHAR(50),

    -- Página inicial de la sección dentro del PDF.
    pagina_inicio INTEGER,

    -- Página final de la sección dentro del PDF.
    pagina_fin INTEGER,

    -- Orden de aparición dentro del documento.
    orden INTEGER,

    -- Confianza asignada al proceso de identificación.
    -- Escala de 0 a 100.
    confianza_extraccion NUMERIC(5,2),

    -- Fecha y hora de registro.
    fecha_registro TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,

    -- Las páginas deben ser positivas cuando se informen.
    CONSTRAINT chk_secciones_paginas
        CHECK (
            (pagina_inicio IS NULL OR pagina_inicio > 0)
            AND
            (pagina_fin IS NULL OR pagina_fin > 0)
        ),

    -- La página final no puede ser anterior a la inicial.
    CONSTRAINT chk_secciones_rango_paginas
        CHECK (
            pagina_inicio IS NULL
            OR pagina_fin IS NULL
            OR pagina_fin >= pagina_inicio
        ),

    -- La confianza debe encontrarse entre 0 y 100.
    CONSTRAINT chk_secciones_confianza
        CHECK (
            confianza_extraccion IS NULL
            OR confianza_extraccion BETWEEN 0 AND 100
        )
);


-- ============================================================
-- 5. TABLA: documento_paginas
-- ============================================================
-- PROPÓSITO:
-- Almacena el texto extraído individualmente de cada página
-- del archivo PDF.
--
-- IMPORTANCIA:
-- Permite conservar la ubicación del contenido y recuperar
-- posteriormente fragmentos de texto indicando la página.
--
-- NUMERO_PAGINA_PDF:
-- Posición real de la página dentro del archivo PDF.
--
-- NUMERO_PAGINA_IMPRESA:
-- Número visible impreso en el documento, si existe.
--
-- REQUIERE_OCR:
-- Indica si fue necesario aplicar reconocimiento óptico
-- de caracteres para obtener el texto de la página.
-- ============================================================

CREATE TABLE IF NOT EXISTS documento_paginas (

    -- Identificador único de la página procesada.
    id_pagina BIGSERIAL PRIMARY KEY,

    -- Documento al que pertenece la página.
    id_documento BIGINT NOT NULL,

    -- Número real de página dentro del archivo PDF.
    numero_pagina_pdf INTEGER NOT NULL,

    -- Número impreso visible, si se pudo identificar.
    numero_pagina_impresa VARCHAR(30),

    -- Texto original extraído de la página.
    texto_original TEXT,

    -- Texto normalizado para los motores de búsqueda.
    texto_normalizado TEXT,

    -- Indica si la página necesitó OCR.
    requiere_ocr BOOLEAN DEFAULT FALSE,

    -- Fecha y hora de registro.
    fecha_registro TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,

    -- Una página no debe duplicarse dentro del mismo PDF.
    CONSTRAINT uq_documento_numero_pagina
        UNIQUE (id_documento, numero_pagina_pdf),

    -- El número real de página debe ser positivo.
    CONSTRAINT chk_documento_pagina_numero
        CHECK (numero_pagina_pdf > 0)
);


-- ============================================================
-- 6. TABLA: palabras_clave
-- ============================================================
-- PROPÓSITO:
-- Almacena las palabras clave y expresiones compuestas
-- identificadas en los trabajos de grado.
--
-- EJEMPLOS:
-- Inteligencia Artificial.
-- Visión por Computador.
-- Recuperación de Información.
--
-- Se conserva la expresión original y su forma normalizada.
-- Esto permitirá reconocer conceptos compuestos sin perder
-- la posibilidad de trabajar también con sus tokens.
-- ============================================================

CREATE TABLE IF NOT EXISTS palabras_clave (

    -- Identificador único de la palabra o expresión.
    id_palabra_clave BIGSERIAL PRIMARY KEY,

    -- Expresión tal como aparece originalmente.
    frase_original VARCHAR(500) NOT NULL,

    -- Expresión normalizada para comparación y búsqueda.
    frase_normalizada VARCHAR(500) NOT NULL,

    -- Procedencia de la expresión.
    -- Ejemplos: PORTADA, RESUMEN, EXTRACCION_MANUAL.
    fuente VARCHAR(50),

    -- Fecha y hora de registro.
    fecha_registro TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,

    -- Evita duplicar expresiones normalizadas.
    CONSTRAINT uq_palabra_clave_normalizada
        UNIQUE (frase_normalizada)
);


-- ============================================================
-- 7. TABLA: documento_palabras_clave
-- ============================================================
-- PROPÓSITO:
-- Relaciona los documentos con las palabras clave que
-- contienen o que les fueron asignadas.
--
-- EJEMPLO:
-- Un documento puede contener:
-- 1. Recuperación de Información.
-- 2. Modelo Booleano.
-- 3. BM25.
--
-- Esta tabla permite que una misma palabra clave pueda
-- utilizarse en varios documentos.
-- ============================================================

CREATE TABLE IF NOT EXISTS documento_palabras_clave (

    -- Documento al que se asigna la palabra clave.
    id_documento BIGINT NOT NULL,

    -- Palabra clave relacionada.
    id_palabra_clave BIGINT NOT NULL,

    -- Orden de aparición o presentación.
    orden SMALLINT DEFAULT 1,

    -- Procedencia de la palabra clave en este documento.
    fuente VARCHAR(50),

    -- Clave primaria compuesta:
    -- evita repetir la misma palabra clave en un documento.
    CONSTRAINT pk_documento_palabras_clave
        PRIMARY KEY (id_documento, id_palabra_clave),

    -- El orden debe ser positivo.
    CONSTRAINT chk_documento_palabra_orden
        CHECK (orden > 0)
);


-- ============================================================
-- 8. TABLA: procesamiento_documentos
-- ============================================================
-- PROPÓSITO:
-- Registra las operaciones realizadas durante el
-- procesamiento de los documentos PDF.
--
-- PERMITE CONTROLAR:
-- - Extracción de texto.
-- - Normalización.
-- - Versiones de los componentes utilizados.
-- - Cantidad de páginas procesadas.
-- - Páginas que necesitaron OCR.
-- - Errores y observaciones.
--
-- Se podrán conservar varios registros de procesamiento
-- para un mismo documento, permitiendo mantener su historial.
-- ============================================================

CREATE TABLE IF NOT EXISTS procesamiento_documentos (

    -- Identificador único del procesamiento.
    id_procesamiento BIGSERIAL PRIMARY KEY,

    -- Documento que fue procesado.
    id_documento BIGINT NOT NULL,

    -- Versión del módulo extractor utilizado.
    version_extractor VARCHAR(50),

    -- Versión del módulo normalizador utilizado.
    version_normalizador VARCHAR(50),

    -- Estado del procesamiento.
    -- Ejemplos: INICIADO, COMPLETADO, ERROR.
    estado VARCHAR(30) NOT NULL DEFAULT 'INICIADO',

    -- Fecha y hora de inicio del procesamiento.
    fecha_inicio TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,

    -- Fecha y hora de finalización.
    fecha_fin TIMESTAMPTZ,

    -- Cantidad total de páginas identificadas.
    cantidad_paginas INTEGER DEFAULT 0,

    -- Cantidad de páginas procesadas mediante OCR.
    cantidad_paginas_ocr INTEGER DEFAULT 0,

    -- Detalle estructurado de errores en formato JSONB.
    errores JSONB,

    -- Observaciones adicionales del procesamiento.
    observaciones TEXT,

    -- Control de estados permitidos.
    CONSTRAINT chk_procesamiento_estado
        CHECK (
            estado IN ('INICIADO', 'COMPLETADO', 'ERROR')
        ),

    -- Las cantidades no pueden ser negativas.
    CONSTRAINT chk_procesamiento_cantidades
        CHECK (
            cantidad_paginas >= 0
            AND cantidad_paginas_ocr >= 0
            AND cantidad_paginas_ocr <= cantidad_paginas
        ),

    -- La fecha de finalización no puede ser anterior
    -- a la fecha de inicio.
    CONSTRAINT chk_procesamiento_fechas
        CHECK (
            fecha_fin IS NULL
            OR fecha_fin >= fecha_inicio
        )
);


-- ============================================================
-- 9. VERIFICACIÓN DE TABLAS CREADAS
-- ============================================================
-- Esta consulta permite listar las tablas creadas dentro
-- del esquema público de la base de datos actual.
--
-- No modifica información.
-- ============================================================

SELECT
    table_name AS nombre_tabla
FROM
    information_schema.tables
WHERE
    table_schema = 'public'
    AND table_type = 'BASE TABLE'
ORDER BY
    table_name;


-- ============================================================
-- FIN DEL SCRIPT
-- ============================================================
