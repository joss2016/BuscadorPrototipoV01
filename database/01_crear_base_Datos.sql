
-- ============================================================
-- PROYECTO: Prototipo de búsqueda de trabajos de grado
-- VERSIÓN DEL PROTOTIPO: 1.0
-- ARCHIVO: 01_crear_base_datos.sql
-- DESCRIPCIÓN:
-- Crea la base de datos PostgreSQL correspondiente a la
-- versión 1.0 del prototipo de búsqueda de trabajos de grado.
--
-- BASE DE DATOS: tesis_busquedav01
-- MOTOR: PostgreSQL
-- CODIFICACIÓN: UTF8
-- ZONA HORARIA DE REFERENCIA: America/La_Paz (UTC-04:00)
--
-- IMPORTANTE:
-- 1. Este script debe ejecutarse conectado a otra base de
--    datos, por ejemplo, postgres.
-- 2. PostgreSQL no permite crear una base de datos desde
--    una conexión a la misma base que se desea crear.
-- 3. Si la base de datos ya existe, no debe ejecutarse
--    nuevamente la instrucción CREATE DATABASE.
-- 4. Este script no elimina ni modifica otras bases de datos.
-- 5. La base anterior tesis_busqueda se conserva intacta.
--
-- ============================================================
-- HISTORIAL DE MODIFICACIONES
-- ============================================================
--
-- Fecha       Hora      Versión   Descripción
-- ----------  --------  --------  ----------------------------
-- 21/11/2026  00:00:00  1.0       Creación inicial del script.
--
-- NOTA:
-- La fecha y hora anteriores identifican la versión inicial
-- del ejemplo documental. Registrar la hora real de ejecución
-- o modificación en las siguientes entradas del historial.
--
-- ============================================================


-- ------------------------------------------------------------
-- 1. CREACIÓN DE LA BASE DE DATOS
-- ------------------------------------------------------------
-- CREATE DATABASE:
-- Instrucción de PostgreSQL que permite crear una base nueva.
--
-- ENCODING = 'UTF8':
-- Define la codificación de caracteres para almacenar
-- correctamente letras, tildes, ñ y otros caracteres.
--
-- TEMPLATE = template0:
-- Utiliza la plantilla estándar sin las modificaciones
-- locales que pudiera tener template1.
-- ------------------------------------------------------------

CREATE DATABASE tesis_busquedav01
    WITH
    ENCODING = 'UTF8'
    TEMPLATE = template0;


-- ------------------------------------------------------------
-- 2. VERIFICACIÓN
-- ------------------------------------------------------------
-- La siguiente consulta permite comprobar que la base de
-- datos fue creada correctamente.
--
-- IMPORTANTE:
-- Ejecutar esta consulta después de crear la base de datos.
-- ------------------------------------------------------------

SELECT
    datname AS nombre_base_datos,
    pg_encoding_to_char(encoding) AS codificacion,
    datcollate AS configuracion_ordenamiento,
    datctype AS configuracion_caracteres
FROM
    pg_database
WHERE
    datname = 'tesis_busquedav01';


-- ============================================================
-- FIN DEL SCRIPT
-- ============================================================
