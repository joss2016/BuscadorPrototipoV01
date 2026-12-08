"""
===============================================================================
PROYECTO: Prototipo de búsqueda de trabajos de grado
SISTEMA: Comparación de los métodos Booleano, TF-IDF y BM25

ARCHIVO: apps/web/routes_documentos.py
MÓDULO: Controlador del módulo de carga de trabajos de grado
VERSIÓN: 1.0
FECHA: 08/12/2026

DESCRIPCIÓN:
    Atiende el módulo de registro de trabajos de grado.

RUTAS:

    1. GET  /documentos                      -> Lista de documentos.
    2. GET  /documentos/nuevo                -> Formulario vacío.
    3. POST /documentos/precargar            -> Sube el PDF, extrae los
                                                metadatos y devuelve el
                                                formulario precargado.
    4. POST /documentos/guardar              -> Guarda el documento nuevo.
    5. GET  /documentos/<id>/editar          -> Formulario con los datos.
    6. POST /documentos/<id>/guardar         -> Modifica el documento.
    7. POST /documentos/<id>/eliminar        -> Elimina el documento.

FLUJO DE CARGA (requisito de la tesis):

    1. El usuario abre "Agregar trabajo".
    2. En la parte superior de la interfaz selecciona un archivo PDF.
    3. El servidor guarda el PDF en storage/pdf/ y ejecuta
       validacion_pdf, extraccion_pdf y metadatos_pdf.
    4. Los datos extraídos se muestran en el formulario para que el
       usuario los revise y corrija.
    5. Al pulsar "Guardar", se calculan los campos normalizados y el
       texto_busqueda_combinado, y se escriben en PostgreSQL.

ACCIONES DEL FORMULARIO:

    Guardar   -> inserta o actualiza el documento.
    Limpiar   -> vacía todos los campos del formulario.
    Modificar -> visible solo al editar un documento existente; aplica
                 los cambios sobre el registro.

DEPENDENCIAS:
    - Flask, werkzeug.utils.secure_filename
    - apps.documentos.precarga_formulario
    - apps.documentos.repositorio_documentos

SEGURIDAD:
    - Solo se aceptan archivos con extensión .pdf.
    - El nombre del archivo se sanea con secure_filename y se prefija
      con un identificador único para no sobrescribir archivos ajenos.
    - El tamaño máximo está limitado por MAX_CONTENT_LENGTH (50 MB).
===============================================================================
"""

import uuid
from pathlib import Path

from flask import (
    Blueprint,
    flash,
    g,
    redirect,
    render_template,
    request,
    url_for,
)
from werkzeug.utils import secure_filename

from apps.documentos.precarga_formulario import (
    CAMPOS_FORMULARIO,
    formulario_vacio,
    precargar_desde_pdf,
)
from apps.documentos.repositorio_documentos import (
    eliminar_documento,
    guardar_documento,
    obtener_documento_para_edicion,
    obtener_documentos,
)


# ============================================================================
# 1. DEFINIR EL BLUEPRINT Y LAS RUTAS DE ALMACENAMIENTO
# ============================================================================

bp_documentos = Blueprint(
    "documentos",
    __name__,
    url_prefix="/documentos",
)

# Carpeta donde se guardan los PDF subidos. Se ubica fuera de static/
# para que no sean accesibles directamente como archivos públicos.
RUTA_ALMACENAMIENTO = (
    Path(__file__).resolve().parents[2] / "storage" / "pdf"
)

EXTENSIONES_PERMITIDAS = {".pdf"}


# ============================================================================
# 2. UTILIDADES
# ============================================================================

def _verificar_usuario():
    """
    Comprueba que exista un usuario registrado en la sesión.

    ENTRADA:
        No recibe parámetros.

    SALIDA:
        None si hay usuario; redirección al ingreso si no lo hay.
    """

    if not g.usuario:
        return redirect(url_for("usuarios.ingreso"))

    return None


def _guardar_archivo_pdf(archivo):
    """
    Guarda el archivo PDF subido en el almacenamiento del servidor.

    ENTRADA:
        archivo: objeto FileStorage de Flask.

    SALIDA:
        Tupla (ruta_destino, errores):
            ruta_destino: ruta absoluta del archivo guardado (None si falló).
            errores: lista de mensajes.

    PROCESO:
        1. Verificar que se haya enviado un archivo.
        2. Verificar la extensión.
        3. Crear la carpeta si no existe.
        4. Generar un nombre único: <uuid>_<nombre_saneado>.
        5. Escribir el archivo en disco.
    """

    errores = []

    if not archivo or not archivo.filename:
        errores.append("Debe seleccionar un archivo PDF.")
        return None, errores

    nombre_original = archivo.filename

    nombre_saneado = secure_filename(nombre_original)

    if not nombre_saneado:
        errores.append("El nombre del archivo no es válido.")
        return None, errores

    extension = Path(nombre_saneado).suffix.lower()

    if extension not in EXTENSIONES_PERMITIDAS:
        errores.append(
            "Solo se permiten archivos con extensión .pdf."
        )
        return None, errores

    RUTA_ALMACENAMIENTO.mkdir(parents=True, exist_ok=True)

    nombre_unico = f"{uuid.uuid4().hex}_{nombre_saneado}"

    ruta_destino = RUTA_ALMACENAMIENTO / nombre_unico

    archivo.save(ruta_destino)

    return ruta_destino, errores


def _leer_formulario():
    """
    Lee los campos del formulario desde la petición POST.

    ENTRADA:
        No recibe parámetros (usa request.form).

    SALIDA:
        Diccionario con todos los campos del formulario.
    """

    datos = {}

    for campo in CAMPOS_FORMULARIO:
        datos[campo] = request.form.get(campo, "").strip()

    # Campos de control que no son texto libre.
    datos["requiere_revision_manual"] = (
        request.form.get("requiere_revision_manual") == "on"
    )

    datos["observaciones_procesamiento"] = request.form.get(
        "observaciones_procesamiento",
        "",
    )

    return datos


# ============================================================================
# 3. LISTA DE DOCUMENTOS
# ============================================================================

@bp_documentos.route("/")
def lista():
    """
    Muestra la lista de trabajos registrados.

    ENTRADA:
        No recibe parámetros.

    SALIDA:
        Plantilla documentos_lista.html con los documentos.
    """

    redireccion = _verificar_usuario()

    if redireccion:
        return redireccion

    return render_template(
        "documentos_lista.html",
        documentos=obtener_documentos(limite=500),
    )


# ============================================================================
# 4. FORMULARIO DE REGISTRO
# ============================================================================

@bp_documentos.route("/nuevo", methods=["GET"])
def nuevo():
    """
    Muestra el formulario vacío de registro.

    ENTRADA:
        No recibe parámetros.

    SALIDA:
        Plantilla documento_formulario.html en modo creación.
    """

    redireccion = _verificar_usuario()

    if redireccion:
        return redireccion

    # Los datos en blanco se distinguen de un formulario precargado
    # mediante la variable "precargado".
    return render_template(
        "documento_formulario.html",
        datos=formulario_vacio(),
        errores=[],
        advertencias=[],
        precargado=False,
        modo_edicion=False,
        id_documento=None,
    )


# ============================================================================
# 5. PRECARGA DESDE EL PDF
# ============================================================================

@bp_documentos.route("/precargar", methods=["POST"])
def precargar():
    """
    Sube un PDF y devuelve el formulario con los metadatos extraídos.

    ENTRADA:
        archivo_pdf: archivo PDF enviado en el formulario.
        modo_edicion / id_documento: contexto para mantener la página
                                     en edición si corresponde.

    SALIDA:
        Plantilla documento_formulario.html precargada.

    PROCESO:
        1. Guardar el archivo en storage/pdf/.
        2. Ejecutar validación, extracción e identificación de metadatos.
        3. Transformar el resultado en campos del formulario.
        4. Renderizar el formulario para revisión del usuario.
    """

    redireccion = _verificar_usuario()

    if redireccion:
        return redireccion

    archivo = request.files.get("archivo_pdf")

    ruta_pdf, errores = _guardar_archivo_pdf(archivo)

    if errores:

        return render_template(
            "documento_formulario.html",
            datos=formulario_vacio(),
            errores=errores,
            advertencias=[],
            precargado=False,
            modo_edicion=False,
            id_documento=None,
        ), 400

    datos, errores_proceso, advertencias = precargar_desde_pdf(ruta_pdf)

    # Se conserva el nombre original del archivo y la ruta en disco.
    datos["nombre_archivo_original"] = archivo.filename
    datos["ruta_archivo"] = str(ruta_pdf)

    if errores_proceso:

        return render_template(
            "documento_formulario.html",
            datos=datos,
            errores=errores_proceso,
            advertencias=advertencias,
            precargado=True,
            modo_edicion=False,
            id_documento=None,
        ), 400

    flash(
        "Datos extraídos del PDF. Revise y corrija el formulario antes "
        "de guardar.",
        "informacion",
    )

    return render_template(
        "documento_formulario.html",
        datos=datos,
        errores=[],
        advertencias=advertencias,
        precargado=True,
        modo_edicion=False,
        id_documento=None,
    )


# ============================================================================
# 6. GUARDAR DOCUMENTO NUEVO
# ============================================================================

@bp_documentos.route("/guardar", methods=["POST"])
def guardar():
    """
    Guarda un documento nuevo.

    ENTRADA:
        Campos del formulario enviados por POST.

    SALIDA:
        Redirección a la lista de documentos si se guardó, o el mismo
        formulario con los errores.

    PROCESO:
        1. Leer los campos.
        2. Validar y calcular campos normalizados y texto combinado.
        3. Insertar el documento y sus personas.
    """

    redireccion = _verificar_usuario()

    if redireccion:
        return redireccion

    datos = _leer_formulario()

    id_documento, errores = guardar_documento(datos, id_documento=None)

    if errores:

        return render_template(
            "documento_formulario.html",
            datos=datos,
            errores=errores,
            advertencias=[],
            precargado=True,
            modo_edicion=False,
            id_documento=None,
        ), 400

    flash(
        "Trabajo de grado registrado correctamente.",
        "informacion",
    )

    return redirect(url_for("documentos.lista"))


# ============================================================================
# 7. EDITAR DOCUMENTO
# ============================================================================

@bp_documentos.route("/<int:id_documento>/editar", methods=["GET"])
def editar(id_documento):
    """
    Muestra el formulario con los datos de un documento existente.

    ENTRADA:
        id_documento: documento a editar.

    SALIDA:
        Plantilla documento_formulario.html en modo edición, o 404.
    """

    redireccion = _verificar_usuario()

    if redireccion:
        return redireccion

    datos = obtener_documento_para_edicion(id_documento)

    if not datos:

        return render_template(
            "documento_formulario.html",
            datos=formulario_vacio(),
            errores=["El documento solicitado no existe."],
            advertencias=[],
            precargado=False,
            modo_edicion=False,
            id_documento=None,
        ), 404

    return render_template(
        "documento_formulario.html",
        datos=datos,
        errores=[],
        advertencias=[],
        precargado=True,
        modo_edicion=True,
        id_documento=id_documento,
    )


@bp_documentos.route("/<int:id_documento>/guardar", methods=["POST"])
def modificar(id_documento):
    """
    Aplica los cambios del formulario sobre un documento existente.

    ENTRADA:
        id_documento: documento a modificar.
        Campos del formulario enviados por POST.

    SALIDA:
        Redirección a la lista si se modificó, o el formulario con errores.
    """

    redireccion = _verificar_usuario()

    if redireccion:
        return redireccion

    datos = _leer_formulario()

    _, errores = guardar_documento(datos, id_documento=id_documento)

    if errores:

        return render_template(
            "documento_formulario.html",
            datos=datos,
            errores=errores,
            advertencias=[],
            precargado=True,
            modo_edicion=True,
            id_documento=id_documento,
        ), 400

    flash(
        "Trabajo de grado modificado correctamente.",
        "informacion",
    )

    return redirect(url_for("documentos.lista"))


# ============================================================================
# 8. ELIMINAR DOCUMENTO
# ============================================================================

@bp_documentos.route("/<int:id_documento>/eliminar", methods=["POST"])
def eliminar(id_documento):
    """
    Elimina un documento del repositorio.

    ENTRADA:
        id_documento: documento a eliminar.

    SALIDA:
        Redirección a la lista con un mensaje de resultado.

    IMPORTANTE:
        Si el documento tiene resultados de búsqueda o juicios de
        relevancia asociados, la eliminación se rechaza para no perder
        la evidencia experimental de la tesis.
    """

    redireccion = _verificar_usuario()

    if redireccion:
        return redireccion

    try:

        eliminado = eliminar_documento(id_documento)

        if eliminado:
            flash("Trabajo de grado eliminado.", "informacion")
        else:
            flash("El documento no existe.", "aviso")

    except ValueError as error:

        flash(str(error), "error")

    return redirect(url_for("documentos.lista"))
