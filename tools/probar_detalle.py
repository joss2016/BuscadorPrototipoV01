"""
Prueba de la página de detalle con un documento temporal.

Inserta un documento de ejemplo con sus personas, verifica que la
plantilla detalle.html se renderiza con todos los datos y elimina
el documento al finalizar.
"""

import sys
from pathlib import Path

RUTA_PROYECTO = Path(__file__).resolve().parents[1]

if str(RUTA_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RUTA_PROYECTO))

from apps.db import conexion_bd
from apps.web.app import crear_aplicacion


def crear_documento_de_prueba():
    """Crea un documento con autor, tutor y revisor."""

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
                    "información basado en la comparación de los modelos "
                    "booleano, vectorial y probabilístico para repositorios "
                    "de trabajos de grado.",
                    "recuperación de información, TF-IDF, BM25, modelo booleano",
                    2024,
                    "tesis_de_prueba.pdf",
                ),
            )

            id_documento = cursor.fetchone()[0]

            personas = [
                ("Juan Pérez López", "juan perez lopez", "AUTOR", None, 1),
                ("María López Fernández", "maria lopez fernandez", "TUTOR", "Tutora metodológica", 1),
                ("Carlos Fernández Rojas", "carlos fernandez rojas", "REVISOR", None, 1),
            ]

            for nombre, normalizado, rol, designacion, orden in personas:

                cursor.execute(
                    """
                    INSERT INTO personas (nombre_completo, nombre_normalizado)
                    VALUES (%s, %s)
                    RETURNING id_persona
                    """,
                    (nombre, normalizado),
                )

                id_persona = cursor.fetchone()[0]

                cursor.execute(
                    """
                    INSERT INTO documento_personas
                    (id_documento, id_persona, rol, designacion_original, orden)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (id_documento, id_persona, rol, designacion, orden),
                )

    return id_documento


def eliminar_documento_de_prueba(id_documento):
    """Elimina el documento y sus personas de prueba."""

    with conexion_bd() as conexion:
        with conexion.cursor() as cursor:

            cursor.execute(
                """
                SELECT id_persona FROM documento_personas WHERE id_documento = %s
                """,
                (id_documento,),
            )
            personas = [fila[0] for fila in cursor.fetchall()]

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


id_documento = crear_documento_de_prueba()
print(f"Documento de prueba creado: id={id_documento}")

aplicacion = crear_aplicacion()
cliente = aplicacion.test_client()
cliente.post("/ingreso", data={})

respuesta = cliente.get(f"/documento/{id_documento}")
html = respuesta.get_data(as_text=True)

print("STATUS:", respuesta.status_code)
print("LENGTH:", len(html))

comprobaciones = [
    "Sistema de recuperación de información",
    "Juan Pérez López",
    "María López Fernández",
    "Carlos Fernández Rojas",
    "2024",
    "recuperación de información",
    "Relevancia (1 a 10)",
    "Modificar",
    "Eliminar",
]

for texto in comprobaciones:
    print(f"  contiene '{texto}':", texto in html)

Path("qa_detalle.html").write_text(html, encoding="utf-8")

eliminar_documento_de_prueba(id_documento)
print("Documento de prueba eliminado.")
