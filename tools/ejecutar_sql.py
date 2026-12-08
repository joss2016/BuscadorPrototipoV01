"""
===============================================================================
PROYECTO: Prototipo de búsqueda de trabajos de grado
ARCHIVO: tools/ejecutar_sql.py
VERSIÓN: 1.0
FECHA: 08/12/2026

DESCRIPCIÓN:
    Ejecuta un archivo .sql completo contra la base de datos configurada
    en el archivo .env. Se utiliza para aplicar los scripts de la carpeta
    database/ sin depender de psql, pgAdmin o DBeaver.

USO DESDE LA TERMINAL:

    .venv\\Scripts\\python.exe tools\\ejecutar_sql.py database\\05_tablas_usuarios_y_busquedas.sql

ENTRADA:
    ruta_sql: ruta del archivo .sql que se desea ejecutar.

SALIDA:
    Imprime en consola los resultados de las consultas que devuelven filas
    (por ejemplo, la verificación final del script) y un mensaje de éxito.

SEGURIDAD:
    - Reutiliza config.conexion_bd, por lo que solo conecta a tesis_busquedav01.
    - Las credenciales se leen del archivo .env.
===============================================================================
"""

import sys
from pathlib import Path

# Permite importar el paquete config cuando el script se ejecuta
# desde la raíz del proyecto.
RUTA_PROYECTO = Path(__file__).resolve().parents[1]

if str(RUTA_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RUTA_PROYECTO))

from config.conexion_bd import obtener_conexion, cerrar_conexion


def ejecutar_archivo_sql(ruta_sql):
    """
    Ejecuta un archivo SQL completo y muestra los resultados.

    ENTRADA:
        ruta_sql: ruta del archivo .sql.

    SALIDA:
        True si el script se ejecutó completamente; False si hubo error.
    """

    ruta = Path(ruta_sql)

    if not ruta.exists():
        print(f"[ERROR] No se encontró el archivo: {ruta}")
        return False

    contenido = ruta.read_text(encoding="utf-8")

    conexion = None

    try:
        conexion = obtener_conexion()

        with conexion.cursor() as cursor:

            cursor.execute(contenido)

            # Mostrar el resultado de la última consulta que devuelve filas.
            if cursor.description:
                columnas = [descripcion[0] for descripcion in cursor.description]
                filas = cursor.fetchall()

                if filas:
                    print("\n" + " | ".join(columnas))
                    print("-" * 60)

                    for fila in filas:
                        print(" | ".join(str(valor) for valor in fila))

        conexion.commit()

        print(f"\n[OK] Script ejecutado correctamente: {ruta.name}")
        return True

    except Exception as error:
        if conexion is not None:
            conexion.rollback()

        print(f"\n[ERROR] {type(error).__name__}: {error}")
        return False

    finally:
        if conexion is not None:
            cerrar_conexion(conexion)


if __name__ == "__main__":

    if len(sys.argv) != 2:
        print("Uso: python tools/ejecutar_sql.py <archivo.sql>")
        sys.exit(1)

    exito = ejecutar_archivo_sql(sys.argv[1])
    sys.exit(0 if exito else 1)
