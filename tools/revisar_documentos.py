"""Revisa documentos faltantes y usuarios de prueba acumulados."""

import sys
from pathlib import Path

RUTA_PROYECTO = Path(__file__).resolve().parents[1]

if str(RUTA_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RUTA_PROYECTO))

from apps.db import conexion_bd

with conexion_bd() as conexion:
    with conexion.cursor() as cursor:

        print("=== USUARIOS ===")
        cursor.execute(
            """
            SELECT id_usuario, nombre_visible, tipo_usuario, cantidad_consultas
            FROM usuarios ORDER BY id_usuario
            """
        )
        for fila in cursor.fetchall():
            print(" ", fila)

        print("\n=== DOCUMENTOS POR ORIGEN ===")
        cursor.execute(
            """
            SELECT origen_registro, estado_completitud, COUNT(*)
            FROM documentos
            GROUP BY origen_registro, estado_completitud
            ORDER BY 1, 2
            """
        )
        for fila in cursor.fetchall():
            print(" ", fila)

        print("\n=== DOCUMENTOS SIN PDF (importados) ===")
        cursor.execute(
            """
            SELECT COUNT(*) FROM documentos
            WHERE ruta_archivo IS NULL
            """
        )
        print("  sin ruta_archivo:", cursor.fetchone()[0])

        print("\n=== RANGOS DE ID ===")
        cursor.execute(
            "SELECT MIN(id_documento), MAX(id_documento), COUNT(*) FROM documentos"
        )
        print("  min, max, total:", cursor.fetchone())

        print("\n=== HUECOS EN LA NUMERACIÓN ===")
        cursor.execute(
            """
            SELECT g.id AS faltante
            FROM generate_series(
                (SELECT MIN(id_documento) FROM documentos),
                (SELECT MAX(id_documento) FROM documentos)
            ) AS g(id)
            WHERE NOT EXISTS (
                SELECT 1 FROM documentos d WHERE d.id_documento = g.id
            )
            ORDER BY g.id
            """
        )
        faltantes = [fila[0] for fila in cursor.fetchall()]
        print("  IDs faltantes:", faltantes)
