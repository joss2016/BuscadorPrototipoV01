"""Prepara un documento de ejemplo para la verificación visual y lo elimina.

Uso:
    .venv\\Scripts\\python.exe tools\\documento_ql.py crear
    .venv\\Scripts\\python.exe tools\\documento_ql.py eliminar <id>
"""

import sys
from pathlib import Path

RUTA_PROYECTO = Path(__file__).resolve().parents[1]

if str(RUTA_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RUTA_PROYECTO))

from apps.db import conexion_bd


def crear():
    with conexion_bd() as conexion:
        with conexion.cursor() as cursor:

            cursor.execute(
                """
                INSERT INTO documentos
                (
                    titulo_original, titulo_normalizado,
                    tipo_trabajo_original, tipo_trabajo_normalizado,
                    nivel_academico, resumen_original,
                    palabras_clave_original, anio_publicacion,
                    nombre_archivo_original, estado_registro
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, 'PROCESADO')
                RETURNING id_documento
                """,
                (
                    "Sistema de recuperación de información para repositorios académicos",
                    "sistema de recuperacion de informacion para repositorios academicos",
                    "Tesis de Grado",
                    "TESIS",
                    "PREGRADO",
                    "El presente trabajo propone un sistema de recuperación de "
                    "información basado en la comparación de los modelos booleano, "
                    "vectorial y probabilístico para repositorios de trabajos de grado.",
                    "recuperación de información, TF-IDF, BM25, modelo booleano",
                    2024,
                    "tesis_de_prueba.pdf",
                ),
            )
            id_documento = cursor.fetchone()[0]

            for nombre, rol, designacion in [
                ("Juan Pérez López", "AUTOR", None),
                ("María López Fernández", "TUTOR", "Tutora metodológica"),
                ("Carlos Fernández Rojas", "REVISOR", None),
            ]:
                cursor.execute(
                    """
                    INSERT INTO personas (nombre_completo, nombre_normalizado)
                    VALUES (%s, %s) RETURNING id_persona
                    """,
                    (nombre, nombre.lower()),
                )
                id_persona = cursor.fetchone()[0]

                cursor.execute(
                    """
                    INSERT INTO documento_personas
                    (id_documento, id_persona, rol, designacion_original, orden)
                    VALUES (%s, %s, %s, %s, 1)
                    """,
                    (id_documento, id_persona, rol, designacion),
                )

    print(id_documento)


def eliminar(id_documento):
    with conexion_bd() as conexion:
        with conexion.cursor() as cursor:

            cursor.execute(
                "SELECT id_persona FROM documento_personas WHERE id_documento = %s",
                (id_documento,),
            )
            personas = [f[0] for f in cursor.fetchall()]

            cursor.execute(
                "DELETE FROM documento_personas WHERE id_documento = %s",
                (id_documento,),
            )
            cursor.execute(
                "DELETE FROM documentos WHERE id_documento = %s",
                (id_documento,),
            )

            for id_persona in personas:
                cursor.execute(
                    "DELETE FROM personas WHERE id_persona = %s",
                    (id_persona,),
                )

    print("eliminado")


if __name__ == "__main__":

    if len(sys.argv) >= 2 and sys.argv[1] == "crear":
        crear()

    elif len(sys.argv) >= 3 and sys.argv[1] == "eliminar":
        eliminar(int(sys.argv[2]))

    else:
        print("Uso: documento_ql.py crear | eliminar <id>")
