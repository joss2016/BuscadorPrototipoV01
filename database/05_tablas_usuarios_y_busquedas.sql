
/*
===============================================================================
PROYECTO: Prototipo de búsqueda de trabajos de grado
SISTEMA: Comparación de los métodos Booleano, TF-IDF y BM25
BASE DE DATOS: tesis_busquedav01

ARCHIVO: 05_tablas_usuarios_y_busquedas.sql
VERSIÓN DEL PROTOTIPO: 2.0
REVISIÓN DEL SCRIPT: 1.0
FECHA: 08/12/2026

DESCRIPCIÓN:
    Crea las tablas necesarias para registrar:

        1. Los usuarios que realizan consultas.
        2. Las sesiones de usuario (incluye usuarios anónimos).
        3. Las consultas realizadas.
        4. Los resultados devueltos por cada método de búsqueda.
        5. Los juicios de relevancia asignados por los usuarios.
        6. Las métricas calculadas por consulta y por método.

    Estas tablas permiten conservar toda la evidencia experimental
    necesaria para contrastar la hipótesis (precisión, recall, F1)
    y generar gráficos estadísticos posteriormente.

DISEÑO DE USUARIOS:
    - El usuario puede registrarse con nombre completo, correo
      electrónico y número de celular.
    - Los tres campos son OPCIONALES.
    - Si el usuario no proporciona ningún dato, la aplicación
      le asigna un identificador anónimo secuencial:
          anonimo001, anonimo002, anonimo003, ...

      El identificador se genera desde la secuencia
      SEQ_USUARIOS_ANONIMOS para evitar condiciones de carrera
      cuando varios usuarios se conectan simultáneamente.

    - En ambos casos se registra la fecha y hora de ingreso.

NOTA SOBRE LA RELEVANCIA:
    La escala de relevancia es de 1 a 10 (la define la interfaz).
    Para el cálculo de precisión, recall y F1 se utiliza un umbral
    configurable (UMBRAL_RELEVANCIA, por defecto 7).

    Se conserva el valor numérico completo para poder recalcular
    las métricas con otro umbral sin perder información.

TABLAS:
    1. usuarios
    2. sesiones_usuario
    3. consultas
    4. resultados_busqueda
    5. juicios_relevancia
    6. metricas_evaluacion

IMPORTANTE:
    - Ejecutar únicamente en la base de datos tesis_busquedav01.
    - Requiere los scripts 02 y 03 ejecutados correctamente.
    - No modifica las tablas documentos, personas ni documento_personas.
    - El script es idempotente: puede ejecutarse más de una vez sin
      producir errores (utiliza IF NOT EXISTS).

HISTORIAL:
    08/12/2026 - Creación inicial del script.
               - Incorporación de usuarios anónimos secuenciales.
               - Registro de fecha y hora de ingreso.
               - Registro de resultados por método de búsqueda.
               - Registro de juicios de relevancia y métricas.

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
-- 3. VERIFICAR LA BASE DE DATOS Y LAS TABLAS PREVIAS
-- ============================================================================

DO $$
BEGIN

    -- Comprobar que estamos en la base de datos correcta.
    IF current_database() <> 'tesis_busquedav01' THEN

        RAISE EXCEPTION
            'Base de datos incorrecta. Este script solamente debe ejecutarse en tesis_busquedav01.';

    END IF;


    -- Comprobar que existen las tablas del repositorio.
    IF
        to_regclass('public.documentos') IS NULL
        OR to_regclass('public.personas') IS NULL
        OR to_regclass('public.documento_personas') IS NULL
    THEN

        RAISE EXCEPTION
            'No se encontraron las tablas del repositorio. Ejecute antes los scripts 02 y 03.';

    END IF;

END
$$;


-- ============================================================================
-- 4. SECUENCIA PARA USUARIOS ANÓNIMOS
-- ============================================================================

/*
    Genera los identificadores anonimo001, anonimo002, ...

    Se utiliza una secuencia porque es atómica: dos usuarios que se
    conectan al mismo tiempo nunca reciben el mismo número.

    START 1: el primer anónimo es anonimo001.

    NOTA:
        Si se eliminan usuarios anónimos, la secuencia NO reutiliza
        sus números. Esto evita confundir los juicios de relevancia
        de un usuario con los de otro.
*/

CREATE SEQUENCE IF NOT EXISTS seq_usuarios_anonimos
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;

COMMENT ON SEQUENCE seq_usuarios_anonimos IS
'Secuencia utilizada para asignar identificadores anonimo001, anonimo002, ... a los usuarios que no se registran.';


-- ============================================================================
-- 5. TABLA: USUARIOS
-- ============================================================================

/*
    Registra a quienes realizan consultas en el prototipo.

    TIPOS DE USUARIO (campo tipo_usuario):
        REGISTRADO: proporcionó al menos un dato personal.
        ANONIMO:    no proporcionó ningún dato.

    Los tres datos personales son opcionales, por eso las columnas
    admiten NULL. La validación de formato se realiza en la capa
    web (formulario) y se repite con restricciones CHECK.
*/

CREATE TABLE IF NOT EXISTS usuarios
(
    -- Identificador principal.
    id_usuario BIGSERIAL PRIMARY KEY,

    -- Identificador visible: nombre acordado o anonimo001, anonimo002, ...
    nombre_visible VARCHAR(150) NOT NULL,

    -- Tipo de usuario: REGISTRADO o ANONIMO.
    tipo_usuario VARCHAR(20) NOT NULL DEFAULT 'ANONIMO',

    -- Datos personales (opcionales).
    nombre_completo VARCHAR(200),
    correo_electronico VARCHAR(200),
    numero_celular VARCHAR(30),

    -- Fecha y hora de ingreso (primera vez que usa el prototipo).
    fecha_hora_ingreso TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Última vez que realizó una consulta.
    fecha_hora_ultima_actividad TIMESTAMPTZ,

    -- Cantidad de consultas realizadas por el usuario.
    cantidad_consultas INTEGER NOT NULL DEFAULT 0,

    -- Observaciones libres para el investigador.
    observaciones TEXT,


    -- ------------------------------------------------------------------------
    -- RESTRICCIONES
    -- ------------------------------------------------------------------------

    /*
        IMPORTANTE:
            nombre_visible NO es único. Varios usuarios pueden llamarse
            igual (por ejemplo, dos estudiantes con el mismo nombre), y
            la interfaz debe admitirlo sin errores.

            Los identificadores anónimos sí son únicos, porque los
            genera la secuencia seq_usuarios_anonimos.
    */

    -- Tipos de usuario permitidos.
    CONSTRAINT chk_usuarios_tipo
        CHECK (tipo_usuario IN ('REGISTRADO', 'ANONIMO')),

    -- Un usuario anónimo no debe tener datos personales.
    CONSTRAINT chk_usuarios_anonimo_sin_datos
        CHECK (
            tipo_usuario <> 'ANONIMO'
            OR (
                nombre_completo IS NULL
                AND correo_electronico IS NULL
                AND numero_celular IS NULL
            )
        ),

    -- Un usuario registrado debe tener al menos un dato personal.
    CONSTRAINT chk_usuarios_registrado_con_datos
        CHECK (
            tipo_usuario <> 'REGISTRADO'
            OR nombre_completo IS NOT NULL
            OR correo_electronico IS NOT NULL
            OR numero_celular IS NOT NULL
        ),

    -- Validación básica del correo electrónico.
    CONSTRAINT chk_usuarios_correo
        CHECK (
            correo_electronico IS NULL
            OR correo_electronico ~ '^[^@[:space:]]+@[^@[:space:]]+\.[^@[:space:]]+$'
        ),

    -- La cantidad de consultas no puede ser negativa.
    CONSTRAINT chk_usuarios_cantidad_consultas
        CHECK (cantidad_consultas >= 0)
);

COMMENT ON TABLE usuarios IS
'Usuarios que realizan consultas en el prototipo (registrados o anónimos).';

COMMENT ON COLUMN usuarios.nombre_visible IS
'Identificador visible: nombre acordado o anonimo001, anonimo002, ...';

COMMENT ON COLUMN usuarios.tipo_usuario IS
'REGISTRADO si proporcionó algún dato personal; ANONIMO en caso contrario.';

COMMENT ON COLUMN usuarios.fecha_hora_ingreso IS
'Fecha y hora en que el usuario ingresó por primera vez al prototipo.';

COMMENT ON COLUMN usuarios.cantidad_consultas IS
'Cantidad acumulada de consultas realizadas por el usuario.';


-- ============================================================================
-- 6. TABLA: SESIONES_USUARIO
-- ============================================================================

/*
    Registra cada ingreso del usuario al prototipo.

    ¿Por qué una tabla aparte?
        Un mismo usuario puede ingresar varias veces y desde distintos
        dispositivos (varios estudiantes conectados al servidor).

        Si solo se guardara la fecha en USUARIOS, se perdería la
        trazabilidad de cada sesión y del dispositivo utilizado.

    La sesión es la unidad que agrupa las consultas de un mismo ingreso.
*/

CREATE TABLE IF NOT EXISTS sesiones_usuario
(
    -- Identificador principal.
    id_sesion BIGSERIAL PRIMARY KEY,

    -- Usuario al que pertenece la sesión.
    id_usuario BIGINT NOT NULL,

    -- Identificador de la sesión en la aplicación web (cookie Flask).
    -- Permite recuperar la sesión cuando el usuario vuelve a navegar.
    identificador_sesion VARCHAR(100) NOT NULL,

    -- Fecha y hora de inicio y fin de la sesión.
    fecha_hora_inicio TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    fecha_hora_fin TIMESTAMPTZ,

    -- Datos técnicos del acceso (útiles para el capítulo de metodología).
    direccion_ip VARCHAR(60),
    agente_usuario TEXT,

    -- Cantidad de consultas realizadas dentro de la sesión.
    cantidad_consultas INTEGER NOT NULL DEFAULT 0,


    -- ------------------------------------------------------------------------
    -- RESTRICCIONES
    -- ------------------------------------------------------------------------

    CONSTRAINT uq_sesiones_identificador
        UNIQUE (identificador_sesion),

    CONSTRAINT chk_sesiones_cantidad_consultas
        CHECK (cantidad_consultas >= 0),

    CONSTRAINT chk_sesiones_fechas
        CHECK (
            fecha_hora_fin IS NULL
            OR fecha_hora_fin >= fecha_hora_inicio
        ),

    CONSTRAINT fk_sesiones_usuarios
        FOREIGN KEY (id_usuario)
        REFERENCES usuarios (id_usuario)
        ON UPDATE CASCADE
        ON DELETE RESTRICT
);

COMMENT ON TABLE sesiones_usuario IS
'Cada ingreso de un usuario al prototipo, con su fecha y hora y datos del dispositivo.';

COMMENT ON COLUMN sesiones_usuario.identificador_sesion IS
'Identificador de sesión de la aplicación web, almacenado en la cookie del navegador.';


-- ============================================================================
-- 7. TABLA: CONSULTAS
-- ============================================================================

/*
    Registra cada criterio de búsqueda introducido por el usuario.

    Guarda:
        - La consulta tal como la escribió el usuario (original).
        - La consulta normalizada, usada por los tres motores.
        - Una fotografía de los parámetros de búsqueda aplicados,
          para que los resultados sean reproducibles.
*/

CREATE TABLE IF NOT EXISTS consultas
(
    -- Identificador principal.
    id_consulta BIGSERIAL PRIMARY KEY,

    -- Usuario que realizó la consulta.
    id_usuario BIGINT NOT NULL,

    -- Sesión en la que se realizó la consulta.
    id_sesion BIGINT,

    -- Texto exacto introducido por el usuario.
    texto_consulta_original TEXT NOT NULL,

    -- Texto normalizado utilizado por los motores de búsqueda.
    texto_consulta_normalizado TEXT NOT NULL,

    -- Fecha y hora de la consulta.
    fecha_hora_consulta TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Cantidad de resultados solicitados por método.
    limite_resultados SMALLINT NOT NULL DEFAULT 10,

    -- Umbral de relevancia utilizado para calcular las métricas.
    -- Ejemplo: un juicio >= 7 se considera documento relevante.
    umbral_relevancia SMALLINT NOT NULL DEFAULT 7,

    -- Parámetros del método Booleano (operador AND/OR y campos).
    parametros_booleano JSONB,

    -- Parámetros de TF-IDF y BM25 (k1, b, mínimo de puntaje, etc.).
    parametros_tfidf JSONB,
    parametros_bm25 JSONB,

    -- Cantidad de documentos existentes en el repositorio al momento
    -- de realizar la consulta. Es indispensables para interpretar métricas.
    total_documentos_repositorio INTEGER,

    -- Indica si la consulta ya fue evaluada completamente por el usuario.
    evaluada BOOLEAN NOT NULL DEFAULT FALSE,


    -- ------------------------------------------------------------------------
    -- RESTRICCIONES
    -- ------------------------------------------------------------------------

    CONSTRAINT chk_consultas_texto
        CHECK (length(btrim(texto_consulta_original)) > 0),

    CONSTRAINT chk_consultas_limite
        CHECK (limite_resultados BETWEEN 1 AND 100),

    CONSTRAINT chk_consultas_umbral
        CHECK (umbral_relevancia BETWEEN 1 AND 10),

    CONSTRAINT fk_consultas_usuarios
        FOREIGN KEY (id_usuario)
        REFERENCES usuarios (id_usuario)
        ON UPDATE CASCADE
        ON DELETE RESTRICT,

    CONSTRAINT fk_consultas_sesiones
        FOREIGN KEY (id_sesion)
        REFERENCES sesiones_usuario (id_sesion)
        ON UPDATE CASCADE
        ON DELETE SET NULL
);

COMMENT ON TABLE consultas IS
'Criterios de búsqueda introducidos por los usuarios, con sus parámetros de ejecución.';

COMMENT ON COLUMN consultas.parametros_booleano IS
'Operador lógico y campos utilizados por el método Booleano (formato JSON).';

COMMENT ON COLUMN consultas.umbral_relevancia IS
'Juicio mínimo a partir del cual un documento se considera relevante para las métricas.';

COMMENT ON COLUMN consultas.total_documentos_repositorio IS
'Tamaño del repositorio al momento de la consulta; se requiere para interpretar precision/recall/F1.';


-- ============================================================================
-- 8. TABLA: RESULTADOS_BUSQUEDA
-- ============================================================================

/*
    Almacena cada documento devuelto por cada método, manteniendo
    su posición en el ranking.

    ¿Por qué una fila por (consulta, método, documento)?
        Porque así se conserva tanto el conjunto recuperado como el
        orden, y se pueden calcular métricas como precisión en k,
        MAP o MRR si la tesis lo requiere más adelante.

    La posición 1 es el primer resultado mostrado al usuario.
*/

CREATE TABLE IF NOT EXISTS resultados_busqueda
(
    -- Identificador principal.
    id_resultado BIGSERIAL PRIMARY KEY,

    -- Consulta a la que pertenece el resultado.
    id_consulta BIGINT NOT NULL,

    -- Método que generó el resultado:
    --   BOOLEANO, TFIDF, BM25
    metodo VARCHAR(20) NOT NULL,

    -- Documento recuperado.
    id_documento BIGINT NOT NULL,

    -- Posición en el ranking (1 = mejor resultado).
    posicion SMALLINT NOT NULL,

    -- Puntaje calculado por el método (0 para Booleano si no aplica).
    puntaje NUMERIC(12, 6),

    -- Explicación del puntaje (términos que coincidieron, etc.).
    detalle TEXT,

    -- Fecha y hora en que se almacenó el resultado.
    fecha_hora_registro TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,


    -- ------------------------------------------------------------------------
    -- RESTRICCIONES
    -- ------------------------------------------------------------------------

    CONSTRAINT chk_resultados_metodo
        CHECK (metodo IN ('BOOLEANO', 'TFIDF', 'BM25')),

    CONSTRAINT chk_resultados_posicion
        CHECK (posicion >= 1),

    -- Un documento no puede aparecer dos veces con el mismo método
    -- en una misma consulta.
    CONSTRAINT uq_resultados_consulta_metodo_documento
        UNIQUE (id_consulta, metodo, id_documento),

    -- Una posición no puede repetirse dentro del mismo ranking.
    CONSTRAINT uq_resultados_consulta_metodo_posicion
        UNIQUE (id_consulta, metodo, posicion),

    CONSTRAINT fk_resultados_consultas
        FOREIGN KEY (id_consulta)
        REFERENCES consultas (id_consulta)
        ON UPDATE CASCADE
        ON DELETE CASCADE,

    CONSTRAINT fk_resultados_documentos
        FOREIGN KEY (id_documento)
        REFERENCES documentos (id_documento)
        ON UPDATE CASCADE
        ON DELETE RESTRICT
);

COMMENT ON TABLE resultados_busqueda IS
'Documentos recuperados por cada método de búsqueda para una consulta, con su posición.';

COMMENT ON COLUMN resultados_busqueda.metodo IS
'Método de recuperación que generó el resultado: BOOLEANO, TFIDF o BM25.';

COMMENT ON COLUMN resultados_busqueda.posicion IS
'Posición del documento en el ranking devuelto por el método (1 es el primero).';


-- ============================================================================
-- 9. TABLA: JUICIOS_RELEVANCIA
-- ============================================================================

/*
    Registra la relevancia que el usuario asigna a un documento
    en el contexto de una consulta.

    ESCALA: 1 a 10 definida en la interfaz.

    IMPORTANTE:
        El juicio NO depende del método. Un documento es relevante
        o no para una consulta, sin importar qué método lo devolvió.

        Por eso la clave se compone de (consulta, documento) y no
        de (consulta, método, documento). Esto es lo que permite
        calcular precision y recall correctamente: se compara lo que
        recuperó cada método contra el juicio humano.

    Se guarda además:
        - El método sobre el que el usuario hizo la evaluación
          (útil para análisis de sesgo, no para el cálculo de métricas).
        - La fecha y hora de la evaluación.
        - Si el usuario modificó su juicio, se conserva la fecha
          de la última modificación.
*/

CREATE TABLE IF NOT EXISTS juicios_relevancia
(
    -- Identificador principal.
    id_juicio BIGSERIAL PRIMARY KEY,

    -- Consulta evaluada.
    id_consulta BIGINT NOT NULL,

    -- Documento evaluado.
    id_documento BIGINT NOT NULL,

    -- Usuario que emitió el juicio.
    id_usuario BIGINT NOT NULL,

    -- Relevancia asignada por el usuario, de 1 a 10.
    relevancia SMALLINT NOT NULL,

    -- Método cuyas columnas estaba observando el usuario al evaluar.
    -- Puede ser NULL si la evaluación se realizó desde la página de detalle.
    metodo_observado VARCHAR(20),

    -- Fecha y hora del juicio y de su última modificación.
    fecha_hora_juicio TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    fecha_hora_ultima_modificacion TIMESTAMPTZ,

    -- Cantidad de veces que el usuario modificó su juicio.
    cantidad_modificaciones SMALLINT NOT NULL DEFAULT 0,

    -- Comentario opcional del evaluador.
    comentario TEXT,


    -- ------------------------------------------------------------------------
    -- RESTRICCIONES
    -- ------------------------------------------------------------------------

    CONSTRAINT chk_juicios_relevancia
        CHECK (relevancia BETWEEN 1 AND 10),

    CONSTRAINT chk_juicios_metodo
        CHECK (
            metodo_observado IS NULL
            OR metodo_observado IN ('BOOLEANO', 'TFIDF', 'BM25')
        ),

    CONSTRAINT chk_juicios_modificaciones
        CHECK (cantidad_modificaciones >= 0),

    -- Un usuario emite un solo juicio por documento y consulta.
    -- Si cambia de opinión, se actualiza el registro.
    CONSTRAINT uq_juicios_consulta_documento_usuario
        UNIQUE (id_consulta, id_documento, id_usuario),

    CONSTRAINT fk_juicios_consultas
        FOREIGN KEY (id_consulta)
        REFERENCES consultas (id_consulta)
        ON UPDATE CASCADE
        ON DELETE CASCADE,

    CONSTRAINT fk_juicios_documentos
        FOREIGN KEY (id_documento)
        REFERENCES documentos (id_documento)
        ON UPDATE CASCADE
        ON DELETE RESTRICT,

    CONSTRAINT fk_juicios_usuarios
        FOREIGN KEY (id_usuario)
        REFERENCES usuarios (id_usuario)
        ON UPDATE CASCADE
        ON DELETE RESTRICT
);

COMMENT ON TABLE juicios_relevancia IS
'Relevancia (escala 1 a 10) asignada por cada usuario a cada documento en el contexto de una consulta.';

COMMENT ON COLUMN juicios_relevancia.relevancia IS
'Valor de relevancia de 1 a 10. El umbral para considerar un documento relevante se define en la consulta.';

COMMENT ON COLUMN juicios_relevancia.metodo_observado IS
'Método cuya columna observaba el usuario al evaluar; no afecta el cálculo de las métricas.';


-- ============================================================================
-- 10. TABLA: METRICAS_EVALUACION
-- ============================================================================

/*
    Almacena las métricas calculadas por consulta y por método.

    ¿Por qué guardarlas si se pueden calcular?
        1. Evita recalcular en cada visualización.
        2. Conserva el valor exacto con el que se generaron los
           gráficos y la prueba estadística (reproducibilidad de la tesis).
        3. Permite recalcular y versionar si cambia el umbral.

    MÉTRICAS:
        verdaderos_positivos (VP): recuperados y relevantes.
        falsos_positivos (FP): recuperados y no relevantes.
        falsos_negativos (FN): relevantes y no recuperados.
        precision = VP / (VP + FP)
        recall    = VP / (VP + FN)
        f1        = 2 * precision * recall / (precision + recall)

    DEFINICIÓN OPERATIVA DEL UNIVERSO RELEVANTE:
        Como el repositorio completo es finito, el total de documentos
        relevantes (VP + FN) se obtiene de los juicios emitidos para
        una consulta, más los documentos que el usuario marcó
        explícitamente como no relevantes.

        Esta decisión debe quedar documentada en la metodología de
        la tesis porque afecta el cálculo del recall.
*/

CREATE TABLE IF NOT EXISTS metricas_evaluacion
(
    -- Identificador principal.
    id_metrica BIGSERIAL PRIMARY KEY,

    -- Consulta evaluada.
    id_consulta BIGINT NOT NULL,

    -- Método evaluado.
    metodo VARCHAR(20) NOT NULL,

    -- Umbral de relevancia aplicado al calcular.
    umbral_relevancia SMALLINT NOT NULL,

    -- Conteos utilizados para el cálculo.
    cantidad_relevantes_totales INTEGER NOT NULL DEFAULT 0,
    cantidad_recuperados INTEGER NOT NULL DEFAULT 0,
    verdaderos_positivos INTEGER NOT NULL DEFAULT 0,
    falsos_positivos INTEGER NOT NULL DEFAULT 0,
    falsos_negativos INTEGER NOT NULL DEFAULT 0,

    -- Métricas finales (se almacenan NULL cuando no son calculables).
    -- Ejemplo: recall no es calculable si no hay documentos relevantes.
    precision_valor NUMERIC(8, 6),
    recall_valor NUMERIC(8, 6),
    f1_valor NUMERIC(8, 6),

    -- Fecha y hora del cálculo.
    fecha_hora_calculo TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,


    -- ------------------------------------------------------------------------
    -- RESTRICCIONES
    -- ------------------------------------------------------------------------

    CONSTRAINT chk_metricas_metodo
        CHECK (metodo IN ('BOOLEANO', 'TFIDF', 'BM25')),

    CONSTRAINT chk_metricas_umbral
        CHECK (umbral_relevancia BETWEEN 1 AND 10),

    CONSTRAINT chk_metricas_conteos
        CHECK (
            cantidad_relevantes_totales >= 0
            AND cantidad_recuperados >= 0
            AND verdaderos_positivos >= 0
            AND falsos_positivos >= 0
            AND falsos_negativos >= 0
        ),

    CONSTRAINT chk_metricas_valores
        CHECK (
            (precision_valor IS NULL OR precision_valor BETWEEN 0 AND 1)
            AND (recall_valor IS NULL OR recall_valor BETWEEN 0 AND 1)
            AND (f1_valor IS NULL OR f1_valor BETWEEN 0 AND 1)
        ),

    -- Una sola fila de métricas por consulta, método y umbral.
    CONSTRAINT uq_metricas_consulta_metodo_umbral
        UNIQUE (id_consulta, metodo, umbral_relevancia),

    CONSTRAINT fk_metricas_consultas
        FOREIGN KEY (id_consulta)
        REFERENCES consultas (id_consulta)
        ON UPDATE CASCADE
        ON DELETE CASCADE
);

COMMENT ON TABLE metricas_evaluacion IS
'Métricas de precisión, recall y F1 calculadas por consulta y método de búsqueda.';

COMMENT ON COLUMN metricas_evaluacion.cantidad_relevantes_totales IS
'Documentos relevantes conocidos para la consulta; denominador del recall.';

COMMENT ON COLUMN metricas_evaluacion.f1_valor IS
'Medida F1 = 2*P*R/(P+R). Es NULL cuando P o R no son calculables.';


-- ============================================================================
-- 11. ÍNDICES
-- ============================================================================

-- Consultas por usuario (historial).
CREATE INDEX IF NOT EXISTS idx_consultas_usuario
    ON consultas (id_usuario, fecha_hora_consulta DESC);

-- Consultas por sesión.
CREATE INDEX IF NOT EXISTS idx_consultas_sesion
    ON consultas (id_sesion);

-- Resultados de una consulta agrupados por método.
CREATE INDEX IF NOT EXISTS idx_resultados_consulta_metodo
    ON resultados_busqueda (id_consulta, metodo, posicion);

-- Resultados por documento (cuántas veces fue recuperado).
CREATE INDEX IF NOT EXISTS idx_resultados_documento
    ON resultados_busqueda (id_documento);

-- Juicios de una consulta.
CREATE INDEX IF NOT EXISTS idx_juicios_consulta
    ON juicios_relevancia (id_consulta, id_documento);

-- Juicios por usuario (para detectar evaluadores poco confiables).
CREATE INDEX IF NOT EXISTS idx_juicios_usuario
    ON juicios_relevancia (id_usuario);

-- Métricas de una consulta.
CREATE INDEX IF NOT EXISTS idx_metricas_consulta
    ON metricas_evaluacion (id_consulta, metodo);

-- Documentos recuperados únicamente si su juicio es relevante.
-- Acelera el cálculo de verdaderos positivos.
CREATE INDEX IF NOT EXISTS idx_juicios_relevantes
    ON juicios_relevancia (id_consulta, id_documento)
    WHERE relevancia >= 7;


-- ============================================================================
-- 12. VISTA AUXILIAR: RESULTADOS CON SU JUICIO DE RELEVANCIA
-- ============================================================================

/*
    Vista de apoyo para la interfaz y para el cálculo de métricas.

    Muestra cada resultado recuperado junto con el juicio del usuario
    que lo evaluó (si existe).

    NOTA:
        La vista se elimina y recrea porque CREATE OR REPLACE VIEW
        no permite agregar columnas nuevas en el futuro.
*/

DROP VIEW IF EXISTS vista_resultados_con_juicio;

CREATE VIEW vista_resultados_con_juicio AS
SELECT
    r.id_resultado,
    r.id_consulta,
    r.metodo,
    r.posicion,
    r.puntaje,
    r.id_documento,
    d.titulo_original,
    d.anio_publicacion,
    j.relevancia,
    (j.relevancia IS NOT NULL AND j.relevancia >= c.umbral_relevancia)
        AS es_relevante
FROM
    resultados_busqueda r
    INNER JOIN consultas c
        ON c.id_consulta = r.id_consulta
    INNER JOIN documentos d
        ON d.id_documento = r.id_documento
    LEFT JOIN juicios_relevancia j
        ON j.id_consulta = r.id_consulta
        AND j.id_documento = r.id_documento;

COMMENT ON VIEW vista_resultados_con_juicio IS
'Resultados de búsqueda junto con su juicio de relevancia, para la interfaz y el cálculo de métricas.';


-- ============================================================================
-- 13. CONFIRMAR LA TRANSACCIÓN
-- ============================================================================

COMMIT;


-- ============================================================================
-- 14. VERIFICACIÓN FINAL
-- ============================================================================

-- Listar las tablas creadas por este script.
SELECT
    table_name AS tabla
FROM
    information_schema.tables
WHERE
    table_schema = 'public'
    AND table_name IN (
        'usuarios',
        'sesiones_usuario',
        'consultas',
        'resultados_busqueda',
        'juicios_relevancia',
        'metricas_evaluacion'
    )
ORDER BY
    table_name;


-- ============================================================
-- FIN DEL SCRIPT
-- ============================================================
