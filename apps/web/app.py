"""
===============================================================================
PROYECTO: Prototipo de búsqueda de trabajos de grado
SISTEMA: Comparación de los métodos Booleano, TF-IDF y BM25
BASE DE DATOS: tesis_busquedav01

ARCHIVO: apps/web/app.py
MÓDULO: Fábrica de la aplicación web (Controlador principal)
VERSIÓN: 1.0
FECHA: 08/12/2026

DESCRIPCIÓN:
    Crea y configura la aplicación Flask del prototipo.

    Este archivo implementa la raíz de la arquitectura MVC:

        MODELO      apps/documentos, apps/usuarios, apps/db.py
        CONTROLADOR apps/web/routes_*.py
        VISTA       apps/web/templates/*.html + static/css + static/js

    RESPONSABILIDADES:
        1. Crear la aplicación Flask.
        2. Registrar las rutas (blueprints) de cada módulo.
        3. Inicializar el registro del usuario y su sesión antes de
           atender cualquier petición.
        4. Exponer el nombre visible del usuario a todas las vistas.

FLUJO DE IDENTIFICACIÓN DEL USUARIO:

    1. Primera visita: se muestra el formulario de registro.
       - Si el usuario completa algún dato, se registra como REGISTRADO.
       - Si no completa nada, se registra como ANONIMO (anonimo001, ...).
    2. El identificador del usuario se guarda en la cookie de sesión
       de Flask, junto con el identificador de sesión del ingreso.
    3. En las siguientes visitas se reutiliza el usuario y la sesión.

DISEÑO:
    - La aplicación no usa ORM: las consultas SQL están en los
      repositorios, documentadas y parametrizadas.
    - La configuración sensible se lee del archivo .env.

DEPENDENCIAS:
    - Flask 3.x
    - apps.db, apps.usuarios, apps.web.routes_*

EJECUCIÓN DIRECTA (desarrollo):

    .venv\\Scripts\\python.exe apps\\web\\app.py

EJECUCIÓN ACCESIBLE DESDE OTROS DISPOSITIVOS:

    .venv\\Scripts\\python.exe run_server.py

    El servidor escucha en 0.0.0.0, de modo que otros estudiantes y
    docentes pueden conectarse usando la IP de esta computadora.

===============================================================================
"""

import os
import secrets
import sys
from datetime import datetime, timezone
from pathlib import Path

from flask import Flask, g, session

from dotenv import load_dotenv


# ============================================================================
# 1. RUTAS DEL PROYECTO
# ============================================================================

# Ruta raíz del proyecto: apps/web/app.py -> apps/web -> apps -> raíz.
RUTA_PROYECTO = Path(__file__).resolve().parents[2]

# Se agrega la raíz al PYTHONPATH para permitir la ejecución directa
# del archivo desde la terminal.
if str(RUTA_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RUTA_PROYECTO))

# Se cargan las variables del archivo .env antes de leer cualquier
# configuración (por ejemplo SECRET_KEY).
load_dotenv(dotenv_path=RUTA_PROYECTO / ".env", override=False)


# ============================================================================
# 2. IMPORTACIONES DEL PROYECTO
# ============================================================================

from apps.usuarios.repositorio_usuarios import (  # noqa: E402
    obtener_usuario,
    iniciar_sesion,
)
from apps.web.routes_usuarios import bp_usuarios  # noqa: E402
from apps.web.routes_busqueda import bp_busqueda  # noqa: E402
from apps.web.routes_documentos import bp_documentos  # noqa: E402
from apps.web.routes_evaluacion import bp_evaluacion  # noqa: E402


# ============================================================================
# 3. CONFIGURACIÓN DE LA APLICACIÓN
# ============================================================================

RUTA_ESTATICOS = Path(__file__).resolve().parent.parent.parent / "static"
RUTA_PLANTILLAS = Path(__file__).resolve().parent / "templates"


def crear_aplicacion():
    """
    Crea y configura la aplicación Flask.

    ENTRADA:
        No recibe parámetros.

    SALIDA:
        Instancia configurada de Flask.

    PROCESO:
        1. Crear la aplicación con las rutas de plantillas y estáticos.
        2. Configurar la clave secreta de las cookies de sesión.
        3. Registrar los blueprints de la interfaz.
        4. Registrar el manejador que identifica al usuario.
    """

    aplicacion = Flask(
        __name__,
        template_folder=str(RUTA_PLANTILLAS),
        static_folder=str(RUTA_ESTATICOS),
        static_url_path="/static",
    )

    # ------------------------------------------------------------------------
    # Clave secreta para firmar las cookies de sesión.
    #
    # Se lee del archivo .env (SECRET_KEY). Si no existe, se genera una
    # clave temporal: útil en desarrollo, pero cambia con cada reinicio,
    # por lo que las sesiones se pierden al reiniciar el servidor.
    #
    # En el despliegue final se debe fijar SECRET_KEY en el .env.
    # ------------------------------------------------------------------------

    aplicacion.secret_key = os.getenv("SECRET_KEY") or secrets.token_hex(32)

    # Las cookies no son accesibles desde JavaScript.
    aplicacion.config["SESSION_COOKIE_HTTPONLY"] = True

    # La cookie se envía en todas las peticiones del mismo sitio.
    aplicacion.config["SESSION_COOKIE_SAMESITE"] = "Lax"

    # ------------------------------------------------------------------------
    # Tamaño máximo de un PDF subido (50 MB).
    # ------------------------------------------------------------------------

    aplicacion.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024

    # ------------------------------------------------------------------------
    # Zona horaria de referencia del proyecto.
    # ------------------------------------------------------------------------

    aplicacion.config["ZONA_HORARIA"] = "America/La_Paz"

    # ------------------------------------------------------------------------
    # Registrar los blueprints (rutas de cada módulo).
    # ------------------------------------------------------------------------

    aplicacion.register_blueprint(bp_usuarios)
    aplicacion.register_blueprint(bp_busqueda)
    aplicacion.register_blueprint(bp_documentos)
    aplicacion.register_blueprint(bp_evaluacion)

    # ------------------------------------------------------------------------
    # Identificar al usuario antes de cada petición.
    # ------------------------------------------------------------------------

    @aplicacion.before_request
    def cargar_usuario_actual():
        """
        Recupera el usuario actual desde la cookie de sesión.

        ENTRADA:
            No recibe parámetros.

        SALIDA:
            No devuelve valor. Almacena el usuario en g.usuario y en
            g.sesion, disponibles en todas las solicitudes y vistas.

        NOTA:
            Si el identificador guardado en la cookie ya no existe en la
            base de datos (por ejemplo, se borraron los datos de prueba),
            la cookie se invalida y se solicita un nuevo registro.
        """

        g.usuario = None
        g.sesion = None

        id_usuario = session.get("id_usuario")

        if not id_usuario:
            return

        usuario = obtener_usuario(id_usuario)

        if not usuario:
            session.clear()
            return

        identificador_sesion = session.get("identificador_sesion")

        # Si la sesión no está registrada en la base de datos, se crea.
        if identificador_sesion:

            g.sesion = iniciar_sesion(
                usuario["id_usuario"],
                identificador_sesion,
            )

        g.usuario = usuario

    # ------------------------------------------------------------------------
    # Exponer datos del usuario a las plantillas Jinja2.
    # ------------------------------------------------------------------------

    @aplicacion.context_processor
    def inyectar_contexto():
        """
        Agrega variables comunes a todas las plantillas.

        ENTRADA:
            No recibe parámetros.

        SALIDA:
            Diccionario con el usuario actual y la fecha del sistema.
        """

        usuario = getattr(g, "usuario", None)

        return {
            "usuario_actual": usuario,
            "fecha_actual": datetime.now(timezone.utc),
            "nombre_aplicacion": "Búsqueda de Trabajos de Grado - UMSA",
        }

    return aplicacion


# ============================================================================
# 4. EJECUCIÓN DIRECTA (SOLO DESARROLLO)
# ============================================================================

if __name__ == "__main__":

    aplicacion = crear_aplicacion()

    aplicacion.run(
        host="0.0.0.0",
        port=5000,
        debug=True,
    )
