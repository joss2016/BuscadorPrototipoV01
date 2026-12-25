"""
Limpia los datos generados por las pruebas automatizadas.

IMPORTANTE:
    Este script NO toca los documentos reales ni las consultas reales.
    Solo elimina lo que dejan las pruebas (tools/probar_*.py) cuando se
    interrumpen antes de su limpieza final:

        - Documentos cuyo nombre de archivo empieza por "prueba_"
          y no están referenciados por consultas reales.
        - Usuarios con nombre "QA ..." o "Verificacion ...".
        - Consultas cuyo texto empieza por "PRUEBA_".
        - Importaciones de prueba.

USO:
    .venv\\Scripts\\python.exe tools/limpiar_datos_de_prueba.py
    .venv\\Scripts\\python.exe tools/limpiar_datos_de_prueba.py --aplicar
"""

import sys
from pathlib import Path

RUTA_PROYECTO = Path(__file__).resolve().parents[1]

if str(RUTA_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RUTA_PROYECTO))

from apps.db import conexion_bd


def main(aplicar=False):
    """Elimina los datos de prueba, respetando la integridad referencial."""

    with conexion_bd() as conexion:

        with conexion.cursor() as cursor:

            # ------------------------------------------------------------------
            # 1. Consultas de prueba (arrastran resultados, juicios y métricas).
            # ------------------------------------------------------------------
            cursor.execute(
                """
                SELECT id_consulta FROM consultas
                WHERE texto_consulta_original LIKE 'PRUEBA_%'
                """
            )
            consultas = [fila[0] for fila in cursor.fetchall()]

            # ------------------------------------------------------------------
            # 2. Documentos de prueba que NO estén en consultas reales.
            # ------------------------------------------------------------------
            cursor.execute(
                """
                SELECT d.id_documento, d.nombre_archivo_original
                FROM documentos d
                WHERE d.nombre_archivo_original LIKE 'prueba_%'
                  AND NOT EXISTS (
                      SELECT 1 FROM resultados_busqueda r
                      WHERE r.id_documento = d.id_documento
                  )
                """
            )
            documentos = cursor.fetchall()

            # ------------------------------------------------------------------
            # 3. Usuarios de prueba.
            # ------------------------------------------------------------------
            cursor.execute(
                """
                SELECT id_usuario, nombre_visible FROM usuarios
                WHERE nombre_visible LIKE 'QA %'
                   OR nombre_visible LIKE 'Verificacion %'
                   OR nombre_visible LIKE 'Docente QA'
                """
            )
            usuarios = cursor.fetchall()

    print("Consultas de prueba:", consultas)
    print("Documentos de prueba eliminables:", [d[1] for d in documentos])
    print("Usuarios de prueba:", [u[1] for u in usuarios])

    if not aplicar:
        print("\nModo simulación. Use --aplicar para eliminar.")
        return

    with conexion_bd() as conexion:

        with conexion.cursor() as cursor:

            # Consultas: resultados, juicios y métricas se eliminan por
            # ON DELETE CASCADE.
            for id_consulta in consultas:
                cursor.execute(
                    "DELETE FROM consultas WHERE id_consulta = %s",
                    (id_consulta,),
                )

            # Documentos.
            for id_documento, _ in documentos:
                cursor.execute(
                    "DELETE FROM documento_personas WHERE id_documento = %s",
                    (id_documento,),
                )
                cursor.execute(
                    "DELETE FROM documentos WHERE id_documento = %s",
                    (id_documento,),
                )

            # Usuarios: primero sus sesiones.
            for id_usuario, _ in usuarios:
                cursor.execute(
                    "DELETE FROM sesiones_usuario WHERE id_usuario = %s",
                    (id_usuario,),
                )
                cursor.execute(
                    "DELETE FROM usuarios WHERE id_usuario = %s",
                    (id_usuario,),
                )

    print("\nLimpieza aplicada.")


if __name__ == "__main__":
    main(aplicar="--aplicar" in sys.argv)
