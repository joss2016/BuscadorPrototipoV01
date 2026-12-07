
"""
===============================================================================
PROYECTO: Prototipo de búsqueda de trabajos de grado
ARCHIVO: main.py
VERSIÓN: 1.0

DESCRIPCIÓN:
    Punto de entrada principal del prototipo.

    En esta primera etapa solamente se comprueba la conexión
    entre Python y PostgreSQL.

    Posteriormente se incorporarán los demás módulos:
        - Gestión de documentos.
        - Procesamiento de archivos PDF.
        - Preparación de datos.
        - Motor de búsqueda Booleano.
        - Motor de búsqueda TF-IDF.
        - Motor de búsqueda BM25.
        - Evaluación de resultados.

===============================================================================
"""


# =============================================================================
# 1. IMPORTAR MÓDULOS
# =============================================================================

from config.conexion_bd import probar_conexion


# =============================================================================
# 2. FUNCIÓN PRINCIPAL
# =============================================================================

def main():
    """
    Ejecuta las operaciones iniciales del prototipo.

    ENTRADA:
        No recibe parámetros.

    PROCESO:
        1. Muestra el nombre del prototipo.
        2. Comprueba la conexión con PostgreSQL.
        3. Informa si la conexión fue exitosa.

    SALIDA:
        Mensajes de estado en la consola.
    """

    print("\n" + "=" * 65)

    print("PROTOTIPO DE BÚSQUEDA DE TRABAJOS DE GRADO")

    print("Comparación: Booleano | TF-IDF | BM25")

    print("=" * 65)


    # Comprobar conexión con PostgreSQL.
    resultado, mensaje = probar_conexion()


    if resultado:

        print("\n[OK] Base de datos disponible.")

    else:

        print("\n[ERROR] No se pudo conectar con la base de datos.")


    print("\n" + mensaje)

    print("\n" + "=" * 65)


# =============================================================================
# 3. EJECUTAR PROGRAMA
# =============================================================================

if __name__ == "__main__":

    main()
