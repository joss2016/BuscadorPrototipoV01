"""Resumen del estado de la base de datos."""

import sys
from pathlib import Path

RUTA_PROYECTO = Path(__file__).resolve().parents[1]

if str(RUTA_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RUTA_PROYECTO))

from apps.db import conexion_bd

CONSULTAS = [
    ("documentos", "SELECT COUNT(*) FROM documentos"),
    ("consultas", "SELECT COUNT(*) FROM consultas"),
    ("resultados_busqueda", "SELECT COUNT(*) FROM resultados_busqueda"),
    ("juicios_relevancia", "SELECT COUNT(*) FROM juicios_relevancia"),
    ("metricas_evaluacion", "SELECT COUNT(*) FROM metricas_evaluacion"),
    ("usuarios", "SELECT COUNT(*) FROM usuarios"),
    ("importaciones_excel", "SELECT COUNT(*) FROM importaciones_excel"),
]

with conexion_bd() as conexion:
    with conexion.cursor() as cursor:
        for nombre, sql in CONSULTAS:
            cursor.execute(sql)
            print(f"{nombre:24} {cursor.fetchone()[0]}")

        print("\nDocumentos referenciados por resultados de búsqueda:")
        cursor.execute(
            """
            SELECT DISTINCT r.id_documento, d.nombre_archivo_original
            FROM resultados_busqueda r
            JOIN documentos d ON d.id_documento = r.id_documento
            WHERE d.nombre_archivo_original LIKE 'prueba_%'
            """
        )
        for fila in cursor.fetchall():
            print(" ", fila)

        print("\nConsultas registradas (últimas 5):")
        cursor.execute(
            """
            SELECT id_consulta, texto_consulta_original, fecha_hora_consulta
            FROM consultas ORDER BY id_consulta DESC LIMIT 5
            """
        )
        for fila in cursor.fetchall():
            print(" ", fila[0], "|", fila[1][:50], "|", fila[2])
