
"""
===============================================================================
PROYECTO: Prototipo de búsqueda de trabajos de grado
SISTEMA: Comparación de los métodos Booleano, TF-IDF y BM25
BASE DE DATOS: tesis_busquedav01

ARCHIVO: conexion_bd.py
MÓDULO: Configuración y conexión con PostgreSQL
VERSIÓN: 1.0
FECHA: 22/11/2026

DESCRIPCIÓN:
    Este módulo centraliza las operaciones de conexión entre Python
    y la base de datos PostgreSQL.

FUNCIONES PRINCIPALES:

    1. cargar_configuracion():
       Lee las variables de configuración almacenadas en .env.

    2. obtener_conexion():
       Establece y devuelve una conexión con PostgreSQL.

    3. probar_conexion():
       Comprueba si es posible conectarse a la base de datos.

    4. cerrar_conexion():
       Cierra una conexión abierta.

SEGURIDAD:
    - Las credenciales no están escritas directamente en el código.
    - Se utiliza un archivo .env.
    - Se verifica que la base de datos sea tesis_busquedav01.
    - No se permite conectar accidentalmente con tesis_busqueda.

DEPENDENCIAS:
    - psycopg
    - python-dotenv

===============================================================================
"""


# =============================================================================
# 1. IMPORTAR LIBRERÍAS
# =============================================================================

"""
    pathlib:
        Permite construir rutas de archivos de manera segura.

    os:
        Permite acceder a las variables de entorno.

    psycopg:
        Permite conectar Python con PostgreSQL.

    load_dotenv:
        Permite cargar las variables almacenadas en el archivo .env.
"""

import os

from pathlib import Path

import psycopg

from dotenv import load_dotenv


# =============================================================================
# 2. DEFINIR LA RUTA DEL ARCHIVO .ENV
# =============================================================================

"""
    __file__:
        Representa la ubicación de este archivo conexion_bd.py.

    parents[1]:
        Sube dos niveles desde el archivo:
            conexion_bd.py
            config/
            tesis_busquedav01/

    De esta manera encontramos el archivo .env ubicado en la raíz
    del proyecto.
"""

RUTA_PROYECTO = Path(__file__).resolve().parents[1]

RUTA_ENV = RUTA_PROYECTO / ".env"


# =============================================================================
# 3. DEFINIR LA BASE DE DATOS AUTORIZADA
# =============================================================================

"""
    Esta constante establece cuál es la base de datos que utilizará
    nuestro prototipo.

    Se incorpora esta protección para evitar modificar accidentalmente
    la base de datos antigua tesis_busqueda.
"""

BASE_DATOS_AUTORIZADA = "tesis_busquedav01"


# =============================================================================
# 4. FUNCIÓN: CARGAR CONFIGURACIÓN
# =============================================================================

def cargar_configuracion():
    """
    Carga y devuelve los parámetros de conexión almacenados en .env.

    ENTRADA:
        No recibe parámetros.

    PROCESO:
        1. Comprueba que exista el archivo .env.
        2. Carga las variables de entorno.
        3. Obtiene los parámetros de PostgreSQL.
        4. Comprueba que no falten datos obligatorios.

    SALIDA:
        Diccionario con los parámetros de conexión.

    EJEMPLO:
        configuracion = cargar_configuracion()

        print(configuracion["dbname"])

    RESULTADO ESPERADO:
        tesis_busquedav01
    """

    # -------------------------------------------------------------------------
    # Comprobar que exista el archivo .env.
    # -------------------------------------------------------------------------

    if not RUTA_ENV.exists():

        raise FileNotFoundError(
            f"No se encontró el archivo de configuración: {RUTA_ENV}"
        )


    # -------------------------------------------------------------------------
    # Cargar las variables del archivo .env.
    # -------------------------------------------------------------------------

    load_dotenv(dotenv_path=RUTA_ENV, override=False)


    # -------------------------------------------------------------------------
    # Recuperar las variables de configuración.
    # -------------------------------------------------------------------------

    configuracion = {

        "host": os.getenv("DB_HOST"),

        "port": os.getenv("DB_PORT"),

        "dbname": os.getenv("DB_NAME"),

        "user": os.getenv("DB_USER"),

        "password": os.getenv("DB_PASSWORD"),

        "connect_timeout": os.getenv("DB_CONNECT_TIMEOUT", "10")

    }


    # -------------------------------------------------------------------------
    # Comprobar que los parámetros obligatorios estén completos.
    # -------------------------------------------------------------------------

    parametros_obligatorios = [
        "host",
        "port",
        "dbname",
        "user",
        "password"
    ]

    for parametro in parametros_obligatorios:

        if not configuracion[parametro]:

            raise ValueError(
                f"Falta configurar el parámetro {parametro} en el archivo .env"
            )


    # -------------------------------------------------------------------------
    # Convertir los parámetros numéricos.
    # -------------------------------------------------------------------------

    try:

        configuracion["port"] = int(configuracion["port"])

        configuracion["connect_timeout"] = int(
            configuracion["connect_timeout"]
        )

    except ValueError as error:

        raise ValueError(
            "El puerto y el tiempo de conexión deben ser valores numéricos."
        ) from error


    # -------------------------------------------------------------------------
    # Validar que el nombre de la base de datos sea el autorizado.
    # -------------------------------------------------------------------------

    if configuracion["dbname"] != BASE_DATOS_AUTORIZADA:

        raise ValueError(
            "Conexión bloqueada: la base de datos configurada no corresponde "
            f"a {BASE_DATOS_AUTORIZADA}."
        )


    return configuracion


# =============================================================================
# 5. FUNCIÓN: OBTENER CONEXIÓN
# =============================================================================

def obtener_conexion():
    """
    Establece una conexión con PostgreSQL.

    ENTRADA:
        No recibe parámetros.

    PROCESO:
        1. Carga la configuración.
        2. Establece la conexión con PostgreSQL.
        3. Devuelve el objeto de conexión.

    SALIDA:
        Objeto de conexión psycopg.Connection.

    IMPORTANTE:
        La conexión devuelta debe cerrarse después de utilizarla.

    EJEMPLO:

        conexion = obtener_conexion()

        try:
            print("Conexión establecida.")

        finally:
            cerrar_conexion(conexion)
    """

    # Obtener los parámetros de conexión.
    configuracion = cargar_configuracion()


    # Establecer conexión con PostgreSQL.
    conexion = psycopg.connect(**configuracion)


    return conexion


# =============================================================================
# 6. FUNCIÓN: PROBAR CONEXIÓN
# =============================================================================

def probar_conexion():
    """
    Comprueba si Python puede conectarse correctamente con PostgreSQL.

    ENTRADA:
        No recibe parámetros.

    PROCESO:
        1. Solicita una conexión.
        2. Consulta la base de datos actual.
        3. Recupera el usuario conectado.
        4. Recupera la versión de PostgreSQL.
        5. Cierra la conexión.

    SALIDA:
        Devuelve una tupla:

            (True, mensaje)  si la conexión funciona.

            (False, mensaje) si se produce un error.

    EJEMPLO:

        resultado, mensaje = probar_conexion()

        print(resultado)
        print(mensaje)
    """

    conexion = None

    try:

        # Establecer conexión.
        conexion = obtener_conexion()


        # Crear un cursor para ejecutar consultas SQL.
        with conexion.cursor() as cursor:

            cursor.execute(
                """
                SELECT
                    current_database(),
                    current_user,
                    version();
                """
            )

            resultado = cursor.fetchone()


        # Recuperar los datos obtenidos.
        nombre_bd = resultado[0]

        usuario = resultado[1]

        version_postgresql = resultado[2]


        # Comprobar nuevamente la base de datos.
        if nombre_bd != BASE_DATOS_AUTORIZADA:

            return (
                False,
                "La conexión se estableció con una base de datos "
                "diferente a la autorizada."
            )


        # Preparar mensaje de conexión exitosa.
        mensaje = (
            "CONEXIÓN EXITOSA\n"
            f"Base de datos: {nombre_bd}\n"
            f"Usuario: {usuario}\n"
            f"PostgreSQL: {version_postgresql}"
        )


        return True, mensaje


    except (psycopg.Error, ValueError, FileNotFoundError) as error:

        return (
            False,
            f"No fue posible establecer la conexión: {error}"
        )


    finally:

        # Cerrar la conexión independientemente del resultado.
        if conexion is not None:

            cerrar_conexion(conexion)


# =============================================================================
# 7. FUNCIÓN: CERRAR CONEXIÓN
# =============================================================================

def cerrar_conexion(conexion):
    """
    Cierra una conexión abierta con PostgreSQL.

    ENTRADA:
        conexion:
            Objeto de conexión que se desea cerrar.

    PROCESO:
        Comprueba que exista una conexión y que permanezca abierta.

    SALIDA:
        No devuelve ningún valor.

    EJEMPLO:
        cerrar_conexion(conexion)
    """

    if conexion is not None and not conexion.closed:

        conexion.close()


# =============================================================================
# 8. PRUEBA DIRECTA DEL MÓDULO
# =============================================================================

"""
    Este bloque permite ejecutar directamente este archivo para probar
    la conexión con PostgreSQL.

    Si el archivo se importa desde otro módulo, esta sección no se ejecuta.

    EJECUCIÓN:

        python -m config.conexion_bd
"""

if __name__ == "__main__":

    print("=" * 65)

    print("PRUEBA DE CONEXIÓN CON POSTGRESQL")

    print("=" * 65)


    resultado, mensaje = probar_conexion()


    if resultado:

        print("\nESTADO: CONEXIÓN CORRECTA")

    else:

        print("\nESTADO: ERROR DE CONEXIÓN")


    print("\n" + mensaje)

    print("=" * 65)
