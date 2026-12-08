"""
===============================================================================
PROYECTO: Prototipo de búsqueda de trabajos de grado
SISTEMA: Comparación de los métodos Booleano, TF-IDF y BM25

ARCHIVO: apps/web/routes_usuarios.py
MÓDULO: Controlador de registro de usuarios
VERSIÓN: 1.0
FECHA: 08/12/2026

DESCRIPCIÓN:
    Atiende el formulario de registro que el usuario completa la
    primera vez que ingresa al prototipo.

RUTAS:

    1. GET  /ingreso  -> Muestra el formulario de registro.
    2. POST /ingreso  -> Procesa el formulario y crea la sesión.

    Ambos formularios se ejecutan sobre la misma ruta porque comparten
    la vista (ingreso.html).

REGLAS DE NEGOCIO:

    - Nombre completo, correo electrónico y número de celular son
      OPCIONALES.
    - Si el usuario no completa ningún dato, se registra como ANONIMO
      con un identificador secuencial (anonimo001, anonimo002, ...).
    - Se registra la fecha y hora de ingreso en la tabla usuarios y
      en la tabla sesiones_usuario.
    - El identificador se guarda en la cookie de sesión de Flask.

DEPENDENCIAS:
    - Flask: request, session, redirect, url_for, render_template.
    - apps.usuarios.repositorio_usuarios.

===============================================================================
"""

import uuid

from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from apps.usuarios.repositorio_usuarios import (
    iniciar_sesion,
    registrar_usuario,
)


# ============================================================================
# 1. DEFINIR EL BLUEPRINT
# ============================================================================

bp_usuarios = Blueprint(
    "usuarios",
    __name__,
    url_prefix="",
)


# ============================================================================
# 2. RUTA: FORMULARIO DE INGRESO Y REGISTRO
# ============================================================================

@bp_usuarios.route("/ingreso", methods=["GET", "POST"])
def ingreso():
    """
    Presenta y procesa el formulario de registro del usuario.

    ENTRADA (POST):
        nombre_completo: dato opcional.
        correo_electronico: dato opcional.
        numero_celular: dato opcional.

    SALIDA:
        GET:  plantilla ingreso.html.
        POST: redirección a la página de búsqueda si el registro fue
              exitoso, o la misma plantilla con los errores.

    PROCESO:
        1. Si el usuario ya está registrado, se envía a la búsqueda.
        2. Validar y registrar al usuario (registrado o anónimo).
        3. Crear la sesión de ingreso en la base de datos.
        4. Guardar los identificadores en la cookie de Flask.
        5. Redirigir.

    IMPORTANTE:
        Si el usuario no ingresa ningún dato, NO se muestra un error:
        se crea un usuario anónimo. Esto cumple el requisito de que los
        datos personales no sean obligatorios.
    """

    # ------------------------------------------------------------------------
    # Si ya hay un usuario activo, no vuelve a registrarse.
    # ------------------------------------------------------------------------

    if session.get("id_usuario"):

        return redirect(url_for("busqueda.pagina_busqueda"))

    if request.method == "GET":

        return render_template("ingreso.html", errores=[], datos={})

    # ------------------------------------------------------------------------
    # Leer los datos del formulario.
    # ------------------------------------------------------------------------

    nombre_completo = request.form.get("nombre_completo", "")
    correo_electronico = request.form.get("correo_electronico", "")
    numero_celular = request.form.get("numero_celular", "")

    # ------------------------------------------------------------------------
    # Registrar al usuario (registrado o anónimo).
    # ------------------------------------------------------------------------

    usuario, errores = registrar_usuario(
        nombre_completo,
        correo_electronico,
        numero_celular,
    )

    if errores:

        return render_template(
            "ingreso.html",
            errores=errores,
            datos={
                "nombre_completo": nombre_completo,
                "correo_electronico": correo_electronico,
                "numero_celular": numero_celular,
            },
        ), 400

    # ------------------------------------------------------------------------
    # Crear la sesión de ingreso.
    # ------------------------------------------------------------------------

    identificador_sesion = uuid.uuid4().hex

    iniciar_sesion(
        usuario["id_usuario"],
        identificador_sesion,
        direccion_ip=request.remote_addr,
        agente_usuario=request.headers.get("User-Agent", ""),
    )

    # ------------------------------------------------------------------------
    # Guardar los identificadores en la cookie de sesión.
    # ------------------------------------------------------------------------

    session["id_usuario"] = usuario["id_usuario"]
    session["identificador_sesion"] = identificador_sesion
    session["nombre_visible"] = usuario["nombre_visible"]

    if usuario["tipo_usuario"] == "ANONIMO":

        flash(
            "Ingresó como usuario anónimo: " + usuario["nombre_visible"]
            + ". Sus evaluaciones quedarán registradas con este identificador.",
            "informacion",
        )

    return redirect(url_for("busqueda.pagina_busqueda"))


# ============================================================================
# 3. RUTA: SALIR DEL PROTOTIPO
# ============================================================================

@bp_usuarios.route("/salir")
def salir():
    """
    Cierra la sesión del usuario y lo envía al formulario de ingreso.

    ENTRADA:
        No recibe parámetros.

    SALIDA:
        Redirección a /ingreso.

    NOTA:
        La sesión en la base de datos se cierra en la ruta de usuario
        correspondiente. Aquí solo se limpia la cookie.
    """

    session.clear()

    return redirect(url_for("usuarios.ingreso"))
