"""
Purga DEFINITIVA de todos los restos de pruebas automatizadas.

Elimina cualquier rastro que las pruebas hayan dejado, sin importar el
orden ni la interrupción:

    1. Consultas cuyo texto contenga 'QA_' o empiece por 'PRUEBA_'.
    2. Juicios y resultados que referencien documentos 'prueba_%'.
    3. Documentos 'prueba_%' y sus relaciones con personas.
    4. Usuarios 'QA %' / 'Verificacion %' y sus sesiones.
    5. Métricas huérfanas de las consultas eliminadas.

USO:
    .venv\\Scripts\\python.exe tools/purgar_restos_prueba.py
    .venv\\Scripts\\python.exe tools/purgar_restos_prueba.py --aplicar
"""

import sys
from pathlib import Path

RUTA_PROYECTO = Path(__file__).resolve().parents[1]

if str(RUTA_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RUTA_PROYECTO))

from apps.db import conexion_bd


def main(aplicar=False):
    """Elimina todo resto de pruebas automatizadas."""

    with conexion_bd() as conexion:
        with conexion.cursor() as cursor:

            # Documentos de prueba.
            cursor.execute(
                """
                SELECT id_documento, nombre_archivo_original
                FROM documentos
                WHERE nombre_archivo_original LIKE 'prueba_%'
                """
            )
            documentos = cursor.fetchall()

            # Consultas de prueba.
            cursor.execute(
                """
                SELECT id_consulta, texto_consulta_original
                FROM consultas
                WHERE texto_consulta_original LIKE 'QA_%'
                   OR texto_consulta_original LIKE 'PRUEBA_%'
                """
            )
            consultas = cursor.fetchall()

            # Usuarios de prueba.
            cursor.execute(
                """
                SELECT id_usuario, nombre_visible FROM usuarios
                WHERE nombre_visible LIKE 'QA %'
                   OR nombre_visible LIKE 'Verificacion %'
                   OR nombre_visible LIKE 'Diagnostico%'
                   OR nombre_visible LIKE 'Diag %'
                   OR nombre_visible = 'Docente QA'
                   OR nombre_visible = 'Investigador Demo'
                """
            )
            usuarios = cursor.fetchall()

    print("Documentos:", documentos)
    print("Consultas:", consultas)
    print("Usuarios:", usuarios)

    if not aplicar:
        print("\nModo simulación. Use --aplicar.")
        return

    with conexion_bd() as conexion:
        with conexion.cursor() as cursor:

            # 1. Consultas de prueba (CASCADE a resultados, juicios, métricas).
            if consultas:
                cursor.execute(
                    "DELETE FROM consultas WHERE id_consulta = ANY(%s)",
                    ([fila[0] for fila in consultas],),
                )

            # 2. Los documentos de prueba pueden seguir referenciados por
            #    consultas que no son de prueba (por ejemplo, una búsqueda
            #    real que los incluyó). Se eliminan esas referencias antes
            #    de borrar el documento.
            if documentos:

                identificadores = [fila[0] for fila in documentos]

                cursor.execute(
                    "DELETE FROM juicios_relevancia WHERE id_documento = ANY(%s)",
                    (identificadores,),
                )

                cursor.execute(
                    "DELETE FROM resultados_busqueda WHERE id_documento = ANY(%s)",
                    (identificadores,),
                )

                cursor.execute(
                    "DELETE FROM documento_personas WHERE id_documento = ANY(%s)",
                    (identificadores,),
                )

                cursor.execute(
                    "DELETE FROM documentos WHERE id_documento = ANY(%s)",
                    (identificadores,),
                )

            # 3. Usuarios de prueba.
            #
            # IMPORTANTE: importaciones_excel tiene clave foránea hacia
            # usuarios (fk_importaciones_usuarios). Hay que borrar las
            # importaciones ANTES que el usuario, o PostgreSQL rechaza
            # la operación.
            for id_usuario, _ in usuarios:

                cursor.execute(
                    "DELETE FROM importaciones_excel WHERE id_usuario = %s",
                    (id_usuario,),
                )

                cursor.execute(
                    "DELETE FROM consultas WHERE id_usuario = %s",
                    (id_usuario,),
                )
                cursor.execute(
                    "DELETE FROM sesiones_usuario WHERE id_usuario = %s",
                    (id_usuario,),
                )
                cursor.execute(
                    "DELETE FROM usuarios WHERE id_usuario = %s",
                    (id_usuario,),
                )

            # 4. Métricas huérfanas.
            cursor.execute(
                """
                DELETE FROM metricas_evaluacion
                WHERE id_consulta NOT IN (SELECT id_consulta FROM consultas)
                """
            )

    print("\nPurga aplicada.")


if __name__ == "__main__":
    main(aplicar="--aplicar" in sys.argv)
