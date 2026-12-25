"""
Elimina los documentos de demostración y todo su rastro experimental.

PROBLEMA QUE RESUELVE:
    Durante el desarrollo se cargaron tres PDFs de demostración
    (prueba_tesis_pregrado.pdf, prueba_tesis_postgrado.pdf,
    prueba_proyecto_grado.pdf). Uno de ellos aparece como primer
    resultado de consultas reales y contaminaría el experimento de
    la tesis.

QUÉ ELIMINA:
    1. Los juicios de relevancia sobre esos documentos.
    2. Los resultados de búsqueda que los incluyen.
    3. Las métricas de las consultas afectadas (se recalculan luego).
    4. Las relaciones documento_personas.
    5. Los propios documentos.

QUÉ NO TOCA:
    - Ningún documento real.
    - Ninguna consulta: solo se marca como no evaluada y sus métricas
      se recalculan al volver a evaluar.
    - Ningún usuario.

USO:
    .venv\\Scripts\\python.exe tools/eliminar_documentos_demo.py
    .venv\\Scripts\\python.exe tools/eliminar_documentos_demo.py --aplicar
"""

import sys
from pathlib import Path

RUTA_PROYECTO = Path(__file__).resolve().parents[1]

if str(RUTA_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RUTA_PROYECTO))

from apps.db import conexion_bd


PATRON_DEMO = "prueba_%"


def main(aplicar=False):
    """Elimina los documentos de demostración con su rastro."""

    with conexion_bd() as conexion:

        with conexion.cursor() as cursor:

            cursor.execute(
                """
                SELECT id_documento, nombre_archivo_original, titulo_original
                FROM documentos
                WHERE nombre_archivo_original LIKE %s
                ORDER BY id_documento
                """,
                (PATRON_DEMO,),
            )

            documentos = cursor.fetchall()

            if not documentos:
                print("No hay documentos de demostración.")
                return

            identificadores = [fila[0] for fila in documentos]

            print(f"Documentos de demostración encontrados: {len(identificadores)}\n")

            for fila in documentos:
                print(f"  {fila[0]} | {fila[1]}")
                print(f"      {fila[2][:70]}")

            # ------------------------------------------------------------------
            # Consultas afectadas.
            # ------------------------------------------------------------------
            cursor.execute(
                """
                SELECT DISTINCT id_consulta
                FROM resultados_busqueda
                WHERE id_documento = ANY(%s)
                """,
                (identificadores,),
            )
            consultas_afectadas = [fila[0] for fila in cursor.fetchall()]

            # ------------------------------------------------------------------
            # Juicios existentes sobre esos documentos.
            # ------------------------------------------------------------------
            cursor.execute(
                """
                SELECT COUNT(*) FROM juicios_relevancia
                WHERE id_documento = ANY(%s)
                """,
                (identificadores,),
            )
            juicios = cursor.fetchone()[0]

            # ------------------------------------------------------------------
            # Resultados que los incluyen.
            # ------------------------------------------------------------------
            cursor.execute(
                """
                SELECT COUNT(*) FROM resultados_busqueda
                WHERE id_documento = ANY(%s)
                """,
                (identificadores,),
            )
            resultados = cursor.fetchone()[0]

    print(f"\nConsultas afectadas: {consultas_afectadas}")
    print(f"Juicios de relevancia sobre estos documentos: {juicios}")
    print(f"Resultados de búsqueda que los incluyen: {resultados}")

    if not aplicar:
        print("\nModo simulación. Use --aplicar para eliminar.")
        return

    with conexion_bd() as conexion:

        with conexion.cursor() as cursor:

            # 1. Juicios.
            cursor.execute(
                "DELETE FROM juicios_relevancia WHERE id_documento = ANY(%s)",
                (identificadores,),
            )

            # 2. Resultados.
            cursor.execute(
                "DELETE FROM resultados_busqueda WHERE id_documento = ANY(%s)",
                (identificadores,),
            )

            # 3. Métricas de las consultas afectadas: se eliminan porque
            #    se calcularon incluyendo esos documentos.
            if consultas_afectadas:
                cursor.execute(
                    """
                    DELETE FROM metricas_evaluacion
                    WHERE id_consulta = ANY(%s)
                    """,
                    (consultas_afectadas,),
                )

                cursor.execute(
                    """
                    UPDATE consultas SET evaluada = FALSE
                    WHERE id_consulta = ANY(%s)
                    """,
                    (consultas_afectadas,),
                )

            # 4. Relaciones con personas.
            cursor.execute(
                "DELETE FROM documento_personas WHERE id_documento = ANY(%s)",
                (identificadores,),
            )

            # 5. Documentos.
            cursor.execute(
                "DELETE FROM documentos WHERE id_documento = ANY(%s)",
                (identificadores,),
            )

    print("\nDocumentos de demostración eliminados.")
    print("Las consultas afectadas quedaron sin métricas: vuelva a")
    print("evaluar su relevancia desde la interfaz para recalcularlas.")


if __name__ == "__main__":
    main(aplicar="--aplicar" in sys.argv)
