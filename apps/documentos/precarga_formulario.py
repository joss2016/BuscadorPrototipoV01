"""
===============================================================================
PROYECTO: Prototipo de búsqueda de trabajos de grado
SISTEMA: Comparación de los métodos Booleano, TF-IDF y BM25

ARCHIVO: apps/documentos/precarga_formulario.py
MÓDULO: Precarga del formulario de carga desde metadatos_pdf.py
VERSIÓN: 1.0
FECHA: 08/12/2026

DESCRIPCIÓN:
    Convierte el resultado de identificar_metadatos() en un diccionario
    con exactamente los campos del formulario de carga de trabajos.

    Este módulo es la única frontera entre el módulo de identificación
    (que trabaja con estructuras anidadas de "campos" con valor,
    evidencia, confianza y método) y la interfaz web (que trabaja con
    valores de texto planos).

FUNCIONES PRINCIPALES:

    1. precargar_desde_pdf():
       Ejecuta la validación, la extracción y la identificación de
       metadatos, y devuelve los datos del formulario.

    2. resultado_a_formulario():
       Transforma el resultado de identificar_metadatos() en el
       diccionario del formulario.

    3. formulario_vacio():
       Devuelve la estructura vacía del formulario, para que la vista
       siempre reciba todas las claves.

DEPENDENCIAS:
    - apps.documentos.validacion_pdf.validar_pdf
    - apps.documentos.extraccion_pdf.extraer_texto_pdf
    - apps.documentos.metadatos_pdf.identificar_metadatos
    - apps.busqueda.preprocesamiento (para calcular el texto combinado)

IMPORTANTE:
    - La interfaz muestra los valores ORIGINALES (sin normalizar).
    - Los valores normalizados se calculan al guardar, en
      repositorio_documentos.guardar_documento().
    - Si el PDF no se puede procesar, se devuelve el formulario vacío
      junto con una lista de errores: el usuario siempre puede llenar
      el formulario a mano.
===============================================================================
"""

from pathlib import Path

from apps.busqueda.preprocesamiento import (
    construir_texto_busqueda_combinado,
    normalizar_texto,
)
from apps.documentos.extraccion_pdf import extraer_texto_pdf
from apps.documentos.metadatos_pdf import identificar_metadatos
from apps.documentos.validacion_pdf import validar_pdf


# ============================================================================
# 1. ESTRUCTURA DEL FORMULARIO
# ============================================================================

# Campos del formulario en el orden en que se muestran.
CAMPOS_FORMULARIO = (
    "titulo_original",
    "tipo_trabajo_original",
    "nivel_academico",
    "programa_postgrado_original",
    "programa_version_original",
    "programa_gestion_original",
    "programa_paralelo_original",
    "autor_original",
    "autor_designacion",
    "tutor_original",
    "tutor_designacion",
    "asesor_original",
    "asesor_designacion",
    "revisor_original",
    "revisor_designacion",
    "anio_publicacion",
    "resumen_original",
    "palabras_clave_original",
    "abstract_original",
    "keywords_original",
    "objetivo_general_original",
    "hipotesis_original",
    "resultados_original",
    "conclusiones_original",
    "nombre_archivo_original",
    "ruta_archivo",
    "estado_registro",
    "finalidad_academica_original",
    "ubicacion_original",
)


def formulario_vacio():
    """
    Devuelve la estructura vacía del formulario.

    ENTRADA:
        No recibe parámetros.

    SALIDA:
        Diccionario con todos los campos del formulario y sus valores
        por defecto, más requiere_revision_manual y
        observaciones_procesamiento.

    USO:
        Garantiza que la plantilla Jinja2 siempre encuentre las claves,
        evitando errores cuando el PDF no aporta algún dato.
    """

    datos = {nombre: "" for nombre in CAMPOS_FORMULARIO}

    datos["estado_registro"] = "PENDIENTE"
    datos["requiere_revision_manual"] = False
    datos["observaciones_procesamiento"] = ""

    # Valores calculados, de solo lectura en la interfaz.
    datos["texto_busqueda_combinado"] = ""

    return datos


# ============================================================================
# 2. TRANSFORMACIÓN DEL RESULTADO
# ============================================================================

def _texto(valor):
    """
    Convierte un valor de metadatos en texto para el formulario.

    ENTRADA:
        valor: número, cadena o lista.

    SALIDA:
        Cadena limpia. Las listas se unen con ", ".
    """

    if valor is None:
        return ""

    if isinstance(valor, (list, tuple)):

        elementos = [str(elemento).strip() for elemento in valor]

        return ", ".join(elemento for elemento in elementos if elemento)

    return str(valor).strip()


def resultado_a_formulario(resultado):
    """
    Convierte el resultado de identificar_metadatos() en el formulario.

    ENTRADA:
        resultado: diccionario devuelto por identificar_metadatos().

    SALIDA:
        Diccionario con los campos del formulario y dos campos de
        control (requiere_revision_manual, observaciones_procesamiento).

    CRITERIOS:
        - Se usan los valores ORIGINALES. Los normalizados se calculan
          al guardar.
        - Las designaciones académicas (Lic., Ing., M.Sc.) se separan
          del nombre y se muestran en un campo propio, para que el
          usuario pueda revisarlas.
        - Si el resultado contiene errores, se devuelve el formulario
          vacío con los datos que sí se hayan podido recuperar.
    """

    datos = formulario_vacio()

    if not resultado:
        return datos

    metadatos = resultado.get("metadatos", {})

    if not metadatos:
        datos["observaciones_procesamiento"] = "\n".join(
            resultado.get("observaciones", [])
        )
        datos["requiere_revision_manual"] = True
        return datos

    # ------------------------------------------------------------------------
    # Campos directos.
    # ------------------------------------------------------------------------

    correspondencias = {
        "titulo_original": "titulo_original",
        "tipo_trabajo_original": "tipo_trabajo_original",
        "nivel_academico": "nivel_academico",
        "programa_postgrado_original": "programa_postgrado_original",
        "programa_version_original": "programa_version_original",
        "programa_gestion_original": "programa_gestion_original",
        "programa_paralelo_original": "programa_paralelo_original",
        "autor_original": "autor_original",
        "tutor_original": "tutor_original",
        "asesor_original": "asesor_original",
        "revisor_original": "revisor_original",
        "anio_publicacion": "anio_publicacion",
        "resumen_original": "resumen_original",
        "palabras_clave_original": "palabras_clave_original",
        "abstract_original": "abstract_original",
        "keywords_original": "keywords_original",
        "finalidad_academica_original": "finalidad_academica_original",
        "ubicacion_original": "ubicacion_original",
        "nombre_archivo_original": "nombre_archivo",
    }

    for campo_formulario, campo_metadatos in correspondencias.items():
        datos[campo_formulario] = _texto(metadatos.get(campo_metadatos))

    # ------------------------------------------------------------------------
    # Designaciones académicas separadas del nombre.
    # ------------------------------------------------------------------------

    for rol in ("autor", "tutor", "asesor", "revisor"):

        datos[rol + "_designacion"] = _texto(
            metadatos.get(rol + "_designacion_original")
        )

    # ------------------------------------------------------------------------
    # Ruta del archivo.
    # ------------------------------------------------------------------------

    datos["ruta_archivo"] = _texto(resultado.get("ruta_archivo"))

    # ------------------------------------------------------------------------
    # Estado del registro según el resultado de la identificación.
    # ------------------------------------------------------------------------

    if resultado.get("estado") == "EXTRACCION_COMPLETA":
        datos["estado_registro"] = "PROCESADO"
    elif resultado.get("requiere_revision_manual"):
        datos["estado_registro"] = "OBSERVADO"
    else:
        datos["estado_registro"] = "PENDIENTE"

    datos["requiere_revision_manual"] = bool(
        resultado.get("requiere_revision_manual")
    )

    # ------------------------------------------------------------------------
    # Observaciones, incluyendo los campos pendientes.
    # ------------------------------------------------------------------------

    observaciones = list(resultado.get("observaciones", []))

    campos_pendientes = resultado.get("campos_pendientes", [])

    if campos_pendientes:
        observaciones.insert(
            0,
            "Campos pendientes de revisión: "
            + ", ".join(campos_pendientes),
        )

    datos["observaciones_procesamiento"] = "\n".join(observaciones)

    # ------------------------------------------------------------------------
    # Texto combinado PREVISUALIZADO.
    #
    # Se calcula a partir de los valores originales para que el usuario
    # vea cómo quedará el índice. Al guardar se recalcula de nuevo con
    # los valores definitivos que el usuario haya corregido.
    # ------------------------------------------------------------------------

    datos["texto_busqueda_combinado"] = construir_texto_busqueda_combinado({
        "titulo_normalizado": normalizar_texto(datos["titulo_original"]),
        "tipo_trabajo_normalizado": normalizar_texto(datos["tipo_trabajo_original"]),
        "nivel_academico": normalizar_texto(datos["nivel_academico"]),
        "autor_normalizado": normalizar_texto(datos["autor_original"]),
        "resumen_normalizado": normalizar_texto(datos["resumen_original"]),
        "palabras_clave_normalizadas": datos["palabras_clave_original"],
        "anio_publicacion": datos["anio_publicacion"],
        "abstract_normalizado": normalizar_texto(datos["abstract_original"]),
        "keywords_normalizadas": datos["keywords_original"],
    })

    return datos


# ============================================================================
# 3. PRECARGA COMPLETA DESDE EL PDF
# ============================================================================

def precargar_desde_pdf(ruta_pdf):
    """
    Procesa un PDF y devuelve los datos para el formulario.

    ENTRADA:
        ruta_pdf: ruta del archivo PDF (ya guardado en el servidor).

    SALIDA:
        Tupla (datos, errores, advertencias):
            datos: diccionario del formulario, posiblemente parcial.
            errores: problemas que impidieron procesar el PDF.
            advertencias: observaciones del proceso de identificación.

    PROCESO:
        1. Validar el PDF (existencia, apertura, integridad).
        2. Extraer el texto página por página.
        3. Identificar los metadatos bibliográficos.
        4. Transformar el resultado en campos del formulario.

    IMPORTANTE:
        Aunque el PDF sea válido, la identificación puede quedar
        incompleta: el formulario se abre igual y el usuario corrige.
        Solo se considera error cuando no hay texto legible, porque en
        ese caso no se puede precargar nada (el documento podría ser un
        PDF escaneado sin OCR).
    """

    ruta = Path(ruta_pdf)

    datos = formulario_vacio()
    errores = []
    advertencias = []

    if not ruta.exists():
        errores.append(f"No se encontró el archivo: {ruta.name}")
        return datos, errores, advertencias

    # ------------------------------------------------------------------------
    # PASO 1. Validación.
    # ------------------------------------------------------------------------

    validacion = validar_pdf(ruta)

    if not validacion.get("valido"):
        errores.append(
            "El PDF no pudo validarse: "
            + str(validacion.get("estado", "estado desconocido"))
        )

        for error in validacion.get("errores", []):
            errores.append(str(error))

        datos["nombre_archivo_original"] = ruta.name
        datos["ruta_archivo"] = str(ruta)
        datos["estado_registro"] = "ERROR"

        return datos, errores, advertencias

    # ------------------------------------------------------------------------
    # PASO 2. Extracción del texto.
    # ------------------------------------------------------------------------

    extraccion = extraer_texto_pdf(ruta, validacion)

    if not extraccion.get("exito"):
        errores.append(
            "No fue posible extraer el texto del PDF. "
            "Si el documento es una imagen escaneada, requiere OCR "
            "antes de registrarlo."
        )

        datos["nombre_archivo_original"] = ruta.name
        datos["ruta_archivo"] = str(ruta)
        datos["estado_registro"] = "ERROR"

        return datos, errores, advertencias

    advertencias.extend(
        str(observacion)
        for observacion in extraccion.get("observaciones", [])
    )

    # ------------------------------------------------------------------------
    # PASO 3. Identificación de metadatos.
    # ------------------------------------------------------------------------

    resultado = identificar_metadatos(ruta, extraccion)

    datos = resultado_a_formulario(resultado)

    # Los datos del archivo se fijan con la ruta real del servidor.
    datos["nombre_archivo_original"] = ruta.name
    datos["ruta_archivo"] = str(ruta)

    if resultado.get("requiere_revision_manual"):
        advertencias.append(
            "La identificación automática dejó campos pendientes. "
            "Revise y corrija los datos antes de guardar."
        )

    return datos, errores, advertencias
