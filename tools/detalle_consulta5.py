"""Detalle de la consulta 5 y de los documentos de demostración."""

import sys
from pathlib import Path

RUTA_PROYECTO = Path(__file__).resolve().parents[1]

if str(RUTA_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RUTA_PROYECTO))

from apps.db import conexion_bd

with conexion_bd() as conexion:
    with conexion.cursor() as cursor:

        cursor.execute(
            """
            SELECT id_consulta, texto_consulta_original, id_usuario,
                   umbral_relevancia, fecha_hora_consulta
            FROM consultas ORDER BY id_consulta
            """
        )
        print("CONSULTAS:")
        for fila in cursor.fetchall():
            print(" ", fila)

        cursor.execute(
            """
            SELECT id_documento, nombre_archivo_original, titulo_original,
                   estado_completitud, origen_registro
            FROM documentos
            WHERE nombre_archivo_original LIKE 'prueba_%'
            ORDER BY id_documento
            """
        )
        print("\nDOCUMENTOS DE DEMOSTRACIÓN:")
        for fila in cursor.fetchall():
            print(" ", fila[0], "|", fila[1], "|", (fila[2] or "")[:45])
            print("     completitud:", fila[3], "origen:", fila[4])

        cursor.execute(
            """
            SELECT metodo, id_documento, posicion
            FROM resultados_busqueda
            WHERE id_consulta = 5 AND id_documento IN (
                SELECT id_documento FROM documentos
                WHERE nombre_archivo_original LIKE 'prueba_%'
            )
            ORDER BY metodo, posicion
            """
        )
        print("\nRESULTADOS DE LA CONSULTA 5 CON DOCUMENTOS DEMO:")
        for fila in cursor.fetchall():
            print(" ", fila)
