"""
===============================================================================
PROYECTO: Prototipo de búsqueda de trabajos de grado
SISTEMA: Comparación de los métodos Booleano, TF-IDF y BM25
BASE DE DATOS: tesis_busquedav01

ARCHIVO: apps/usuarios/repositorio_usuarios.py
MÓDULO: Registro de usuarios y sesiones (Modelo)
VERSIÓN: 1.0
FECHA: 08/12/2026

DESCRIPCIÓN:
    Gestiona el registro de los usuarios que realizan consultas en el
    prototipo y de sus sesiones de ingreso.

    REGLA DE NEGOCIO PRINCIPAL:
        - Si el usuario proporciona al menos un dato personal
          (nombre completo, correo electrónico o número de celular),
          se registra como REGISTRADO y su nombre visible es el
          nombre proporcionado (o el correo si no dio nombre).
        - Si no proporciona ningún dato, se registra como ANONIMO y
          se le asigna un identificador secuencial generado por la
          secuencia seq_usuarios_anonimos: anonimo001, anonimo002, ...

    En ambos casos se guarda la fecha y hora de ingreso.

FUNCIONES PRINCIPALES:

    1. registrar_usuario():
       Crea un usuario nuevo (registrado o anónimo).

    2. obtener_usuario():
       Recupera un usuario por su identificador.

    3. iniciar_sesion():
       Crea una sesión de usuario con fecha y hora de inicio y datos
       del dispositivo.

    4. finalizar_sesion():
       Cierra la sesión registrando la fecha y hora de fin.

    5. registrar_consulta_de_usuario():
       Actualiza el contador de consultas del usuario y de la sesión.

DEPENDENCIAS:
    - apps.db.conexion_bd: gestor de conexiones del proyecto.
    - psycopg: driver de PostgreSQL.

IMPORTANTE:
    - Las consultas usan parámetros (%s) para evitar inyección SQL.
    - El nombre visible de los anónimos se construye con la secuencia,
      que es atómica y segura ante conexiones simultáneas.
===============================================================================
"""

import re
from datetime import datetime, timezone

from apps.db import conexion_bd


# ============================================================================
# 1. CONSTANTES
# ============================================================================

# Cantidad de dígitos del sufijo del identificador anónimo.
# Con 3 dígitos se cubren anonimo001 a anonimo999.
DIGITOS_ANONIMO = 3

# Patrón básico de correo electrónico (se replica en la base de datos).
PATRON_CORREO = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


# ============================================================================
# 2. VALIDACIÓN Y LIMPIEZA DE DATOS
# ============================================================================

def limpiar_texto(texto):
    """
    Limpia un dato de texto recibido desde un formulario.

    ENTRADA:
        texto: valor proveniente del formulario (puede ser None).

    SALIDA:
        Cadena sin espacios extremos, o cadena vacía.
    """

    if texto is None:
        return ""

    return re.sub(r"\s+", " ", str(texto)).strip()


def validar_datos_registro(nombre_completo, correo_electronico, numero_celular):
    """
    Valida los datos personales opcionales del formulario de registro.

    ENTRADA:
        nombre_completo: nombre ingresado por el usuario.
        correo_electronico: correo ingresado por el usuario.
        numero_celular: número de celular ingresado por el usuario.

    SALIDA:
        Tupla (datos, errores):
            datos:  diccionario con las cadenas limpias (o None si vacías).
            errores: lista de mensajes de error encontrados.

    CRITERIOS:
        - Todos los datos son opcionales.
        - Si se proporciona un correo, debe tener un formato válido.
        - Si se proporciona un celular, debe tener al menos 6 dígitos.
    """

    datos = {
        "nombre_completo": limpiar_texto(nombre_completo) or None,
        "correo_electronico": limpiar_texto(correo_electronico) or None,
        "numero_celular": limpiar_texto(numero_celular) or None,
    }

    errores = []

    if datos["correo_electronico"] and not PATRON_CORREO.match(
        datos["correo_electronico"]
    ):
        errores.append(
            "El correo electrónico no tiene un formato válido."
        )

    if datos["correo_electronico"] and len(datos["correo_electronico"]) > 200:
        errores.append("El correo electrónico es demasiado largo.")

    if datos["nombre_completo"] and len(datos["nombre_completo"]) > 200:
        errores.append("El nombre completo es demasiado largo.")

    if datos["numero_celular"]:

        digitos = re.sub(r"\D", "", datos["numero_celular"])

        if len(digitos) < 6:
            errores.append(
                "El número de celular debe contener al menos 6 dígitos."
            )

        if len(datos["numero_celular"]) > 30:
            errores.append("El número de celular es demasiado largo.")

    return datos, errores


def determinar_tipo_usuario(datos):
    """
    Determina si el usuario es REGISTRADO o ANONIMO.

    ENTRADA:
        datos: diccionario con nombre_completo, correo_electronico
               y numero_celular.

    SALIDA:
        "REGISTRADO" si al menos un dato está presente; "ANONIMO" en caso contrario.
    """

    if any(datos.get(campo) for campo in (
        "nombre_completo",
        "correo_electronico",
        "numero_celular",
    )):
        return "REGISTRADO"

    return "ANONIMO"


def construir_nombre_visible(datos, tipo_usuario, numero_anonimo=None):
    """
    Construye el identificador visible del usuario.

    ENTRADA:
        datos: datos personales del usuario.
        tipo_usuario: REGISTRADO o ANONIMO.
        numero_anonimo: número generado por la secuencia.

    SALIDA:
        Cadena con el nombre visible.
            - Registrado: nombre completo, o correo si no hay nombre.
            - Anónimo: anonimo001, anonimo002, ...

    CRITERIOS:
        - El nombre visible de los anónimos se calcula aquí para que
          coincida exactamente con el guardado en la base de datos.
    """

    if tipo_usuario == "ANONIMO":
        return "anonimo" + str(numero_anonimo).zfill(DIGITOS_ANONIMO)

    if datos.get("nombre_completo"):
        return datos["nombre_completo"]

    if datos.get("correo_electronico"):
        return datos["correo_electronico"]

    return datos.get("numero_celular") or "anonimo"


# ============================================================================
# 3. REGISTRO DE USUARIOS
# ============================================================================

def registrar_usuario(nombre_completo="", correo_electronico="", numero_celular=""):
    """
    Registra un usuario nuevo, registrado o anónimo.

    ENTRADA:
        nombre_completo: dato opcional.
        correo_electronico: dato opcional.
        numero_celular: dato opcional.

    SALIDA:
        Tupla (usuario, errores):
            usuario: diccionario con id_usuario, nombre_visible, tipo_usuario
                     y fecha_hora_ingreso; vacío si hubo errores.
            errores: lista de mensajes de validación.

    PROCESO:
        1. Validar y limpiar los datos.
        2. Determinar el tipo de usuario (REGISTRADO o ANONIMO).
        3. Si es anónimo, obtener el siguiente número de la secuencia.
        4. Insertar el usuario y devolver el registro creado.
    """

    datos, errores = validar_datos_registro(
        nombre_completo,
        correo_electronico,
        numero_celular,
    )

    if errores:
        return {}, errores

    tipo_usuario = determinar_tipo_usuario(datos)
    numero_anonimo = None

    with conexion_bd() as conexion:

        with conexion.cursor() as cursor:

            if tipo_usuario == "ANONIMO":

                # La secuencia es atómica: dos usuarios simultáneos
                # nunca reciben el mismo número.
                cursor.execute("SELECT nextval('seq_usuarios_anonimos')")
                numero_anonimo = cursor.fetchone()[0]

            nombre_visible = construir_nombre_visible(
                datos,
                tipo_usuario,
                numero_anonimo,
            )

            cursor.execute(
                """
                INSERT INTO usuarios
                (
                    nombre_visible,
                    tipo_usuario,
                    nombre_completo,
                    correo_electronico,
                    numero_celular
                )
                VALUES (%s, %s, %s, %s, %s)
                RETURNING
                    id_usuario,
                    nombre_visible,
                    tipo_usuario,
                    fecha_hora_ingreso
                """,
                (
                    nombre_visible,
                    tipo_usuario,
                    datos["nombre_completo"],
                    datos["correo_electronico"],
                    datos["numero_celular"],
                ),
            )

            fila = cursor.fetchone()

            usuario = {
                "id_usuario": fila[0],
                "nombre_visible": fila[1],
                "tipo_usuario": fila[2],
                "fecha_hora_ingreso": fila[3],
            }

    return usuario, []


def obtener_usuario(id_usuario):
    """
    Recupera los datos de un usuario por su identificador.

    ENTRADA:
        id_usuario: identificador del usuario.

    SALIDA:
        Diccionario con los datos del usuario o None si no existe.
    """

    with conexion_bd() as conexion:

        with conexion.cursor() as cursor:

            cursor.execute(
                """
                SELECT
                    id_usuario,
                    nombre_visible,
                    tipo_usuario,
                    nombre_completo,
                    correo_electronico,
                    numero_celular,
                    fecha_hora_ingreso,
                    fecha_hora_ultima_actividad,
                    cantidad_consultas
                FROM usuarios
                WHERE id_usuario = %s
                """,
                (id_usuario,),
            )

            fila = cursor.fetchone()

    if not fila:
        return None

    return {
        "id_usuario": fila[0],
        "nombre_visible": fila[1],
        "tipo_usuario": fila[2],
        "nombre_completo": fila[3],
        "correo_electronico": fila[4],
        "numero_celular": fila[5],
        "fecha_hora_ingreso": fila[6],
        "fecha_hora_ultima_actividad": fila[7],
        "cantidad_consultas": fila[8],
    }


# ============================================================================
# 4. SESIONES DE USUARIO
# ============================================================================

def iniciar_sesion(id_usuario, identificador_sesion, direccion_ip=None, agente_usuario=None):
    """
    Registra el ingreso de un usuario al prototipo.

    ENTRADA:
        id_usuario: identificador del usuario.
        identificador_sesion: identificador de sesión de la aplicación web.
        direccion_ip: IP del dispositivo (opcional).
        agente_usuario: información del navegador (opcional).

    SALIDA:
        Diccionario con id_sesion, fecha_hora_inicio y cantidad_consultas.

    NOTA:
        Si la sesión ya existe (por ejemplo, el usuario recargó la página
        o abrió otro dispositivo con la misma cookie), se devuelve la
        sesión existente sin duplicarla.
    """

    with conexion_bd() as conexion:

        with conexion.cursor() as cursor:

            cursor.execute(
                """
                SELECT id_sesion, fecha_hora_inicio, cantidad_consultas
                FROM sesiones_usuario
                WHERE identificador_sesion = %s
                """,
                (identificador_sesion,),
            )

            existente = cursor.fetchone()

            if existente:
                return {
                    "id_sesion": existente[0],
                    "fecha_hora_inicio": existente[1],
                    "cantidad_consultas": existente[2],
                }

            cursor.execute(
                """
                INSERT INTO sesiones_usuario
                (
                    id_usuario,
                    identificador_sesion,
                    direccion_ip,
                    agente_usuario
                )
                VALUES (%s, %s, %s, %s)
                RETURNING id_sesion, fecha_hora_inicio, cantidad_consultas
                """,
                (
                    id_usuario,
                    identificador_sesion,
                    direccion_ip,
                    agente_usuario,
                ),
            )

            fila = cursor.fetchone()

    return {
        "id_sesion": fila[0],
        "fecha_hora_inicio": fila[1],
        "cantidad_consultas": fila[2],
    }


def finalizar_sesion(identificador_sesion):
    """
    Marca una sesión como finalizada.

    ENTRADA:
        identificador_sesion: identificador de sesión de la aplicación.

    SALIDA:
        True si se actualizó una sesión; False si no existía.
    """

    with conexion_bd() as conexion:

        with conexion.cursor() as cursor:

            cursor.execute(
                """
                UPDATE sesiones_usuario
                SET fecha_hora_fin = %s
                WHERE identificador_sesion = %s
                  AND fecha_hora_fin IS NULL
                """,
                (datetime.now(timezone.utc), identificador_sesion),
            )

            return cursor.rowcount > 0


# ============================================================================
# 5. CONTADORES DE ACTIVIDAD
# ============================================================================

def registrar_consulta_de_usuario(id_usuario, id_sesion=None):
    """
    Incrementa los contadores de consultas del usuario y de su sesión.

    ENTRADA:
        id_usuario: identificador del usuario.
        id_sesion: identificador de la sesión (opcional).

    SALIDA:
        No devuelve valor.

    PROCEDIMIENTO:
        Se ejecuta dentro de la misma transacción que registra la
        consulta, de modo que los contadores siempre coinciden con
        las filas de la tabla consultas.
    """

    fecha_actual = datetime.now(timezone.utc)

    with conexion_bd() as conexion:

        with conexion.cursor() as cursor:

            cursor.execute(
                """
                UPDATE usuarios
                SET
                    cantidad_consultas = cantidad_consultas + 1,
                    fecha_hora_ultima_actividad = %s
                WHERE id_usuario = %s
                """,
                (fecha_actual, id_usuario),
            )

            if id_sesion is not None:

                cursor.execute(
                    """
                    UPDATE sesiones_usuario
                    SET cantidad_consultas = cantidad_consultas + 1
                    WHERE id_sesion = %s
                    """,
                    (id_sesion,),
                )
