"""
===============================================================================
PROYECTO: Prototipo de búsqueda de trabajos de grado
SISTEMA: Comparación de los métodos Booleano, TF-IDF y BM25
BASE DE DATOS: tesis_busquedav01

ARCHIVO: apps/db.py
MÓDULO: Acceso centralizado a la base de datos
VERSIÓN: 1.0
FECHA: 08/12/2026

DESCRIPCIÓN:
    Provee un gestor de contexto para obtener y cerrar conexiones con
    PostgreSQL de forma segura.

    En esta primera versión cada operación abre y cierra su propia
    conexión. Es la opción más simple y suficiente para un prototipo
    con pocos usuarios simultáneos, y evita problemas de conexiones
    que quedan abiertas o compartidas entre hilos de Flask.

FUNCIONES PRINCIPALES:

    1. conexion_bd():
       Gestor de contexto que entrega una conexión abierta y la cierra
       al finalizar, confirmando o revirtiendo la transacción.

EJEMPLO:

    from apps.db import conexion_bd

    with conexion_bd() as conexion:
        with conexion.cursor() as cursor:
            cursor.execute("SELECT ...")
            filas = cursor.fetchall()

DEPENDENCIAS:
    - config.conexion_bd: módulo propio del proyecto.

IMPORTANTE:
    - El gestor confirma la transacción si el bloque termina sin error
      y la revierte si se produce una excepción.
===============================================================================
"""

from contextlib import contextmanager

from config.conexion_bd import obtener_conexion, cerrar_conexion


@contextmanager
def conexion_bd():
    """
    Entrega una conexión abierta con PostgreSQL y la cierra al salir.

    ENTRADA:
        No recibe parámetros.

    SALIDA:
        Generador que produce una conexión psycopg. Al finalizar,
        confirma la transacción si no hubo errores o la revierte
        en caso contrario.

    EJEMPLO:
        with conexion_bd() as conexion:
            ...
    """

    conexion = obtener_conexion()

    try:
        yield conexion
        conexion.commit()

    except Exception:
        conexion.rollback()
        raise

    finally:
        cerrar_conexion(conexion)
