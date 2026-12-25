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
from apps.documentos.duplicados import normalizar_codigo_biblioteca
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
    "codigo_biblioteca_original",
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


def _normalizar_para_comparar(valor):
    """
    Normaliza un valor para comparar dos textos del formulario.

    ENTRADA:
        valor: texto del formulario.

    SALIDA:
        Texto en minúsculas, sin tildes y con espacios uniformes.

    USO:
        Decide si el valor extraído del PDF es realmente distinto del que
        ya estaba registrado. Diferir solo en mayúsculas o tildes no es una
        diferencia que el usuario deba revisar.
    """

    return normalizar_texto(_texto(valor))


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

# Campos de control que NUNCA se comparan con lo extraído del PDF.
#
# estado_registro: es técnico (PENDIENTE/PROCESADO/OBSERVADO/ERROR) y el
#                  PDF no aporta información sobre él.
# nombre_archivo_original y ruta_archivo: dependen del archivo y siempre
#                  cambian al cargar uno nuevo.
CAMPOS_SIN_COMPARAR = frozenset({
    "estado_registro",
    "nombre_archivo_original",
    "ruta_archivo",
    "observaciones_procesamiento",
    "requiere_revision_manual",
})

# Datos del trabajo que SÍ se comparan: son los campos del formulario que
# muestran un valor bajo su etiqueta cuando el trabajo ya estaba registrado.
CAMPOS_COMPARABLES = (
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
    "finalidad_academica_original",
    "ubicacion_original",
    "codigo_biblioteca_original",
)

def precargar_desde_pdf(ruta_pdf, codigo_original=None):
    """
    Procesa un PDF y devuelve los datos para el formulario.

    ENTRADA:
        ruta_pdf: ruta del archivo PDF (ya guardado en el servidor).
        codigo_original: nombre original del archivo (código de biblioteca,
                         por ejemplo T.1526). Es opcional.

    SALIDA:
        Diccionario con:
            datos:         campos del formulario, posiblemente parciales.
            errores:       problemas que impidieron procesar el PDF.
            advertencias:  observaciones del proceso de identificación.
            duplicado:     resultado de buscar_duplicado() o None.
            previos:       campos del registro ya existente que el PDF
                           extrajo con un valor distinto. Se envían a la
                           plantilla para mostrarse bajo la etiqueta de
                           cada campo, antes del valor extraído, y así
                           comparar lo registrado con lo extraído.

    DETECCIÓN DE DUPLICADOS:
        Antes de procesar se calculan el hash del archivo, el código de
        biblioteca y la huella de metadatos. Si el documento ya existe, se
        reconoce el registro y el PDF se procesa de todos modos, porque es
        la única forma de complementar los datos de un registro
        incompleto (habitualmente importado desde Excel):

            1. Se extraen los metadatos del PDF.
            2. Se fusionan con los datos ya registrados: el PDF completa
               los campos vacíos, pero NO reemplaza en el formulario los
               valores que ya existen.
            3. Los valores que ya existían y que el PDF también trajo (con
               un valor distinto) se devuelven en 'previos', para que el
               usuario los vea bajo la etiqueta y decida si los conserva o
               los reemplaza.
            4. El código de biblioteca se toma del nombre del PDF, que es
               el que asigna la biblioteca.

    IMPORTANTE:
        Aunque el PDF sea válido, la identificación puede quedar
        incompleta: el formulario se abre igual y el usuario corrige.
        Solo se considera error cuando no hay texto legible o cuando el
        PDF no supera la validación (por ejemplo, un escaneo sin OCR).
    """

    from apps.documentos.duplicados import (
        buscar_duplicado,
        calcular_hash_archivo,
        calcular_huella_metadatos,
        extraer_codigo_de_nombre_archivo,
        normalizar_datos_duplicados,
    )
    from apps.documentos.repositorio_documentos import fusionar_datos

    ruta = Path(ruta_pdf)

    datos = formulario_vacio()
    errores = []
    advertencias = []
    duplicado = None
    previos = {}

    if not ruta.exists():
        errores.append(f"No se encontró el archivo: {ruta.name}")
        return datos, errores, advertencias, duplicado, previos

    # ------------------------------------------------------------------------
    # PASO 0. Detección de duplicados por hash, código y huella.
    #
    # El código se extrae con extraer_codigo_de_nombre_archivo(), que quita
    # la ruta, la extensión y el prefijo uuid_ que agrega el servidor al
    # guardar. Si se normalizara el nombre completo, el código quedaría
    # "<uuid> t 3131" y el trabajo registrado NUNCA se reconocería.
    # ------------------------------------------------------------------------

    codigo_original_archivo, codigo_normalizado = extraer_codigo_de_nombre_archivo(
        codigo_original or ruta.name
    )

    hash_archivo = calcular_hash_archivo(ruta)

    huella_metadatos = calcular_huella_metadatos(
        _titulo_de_portada(ruta),
        None,
        None,
    )

    duplicado = buscar_duplicado(
        hash_archivo=hash_archivo,
        codigo_normalizado=codigo_normalizado,
        huella_metadatos=huella_metadatos,
    )

    # ------------------------------------------------------------------------
    # PASO 1. Validación.
    # ------------------------------------------------------------------------

    validacion = validar_pdf(ruta)

    # Los avisos de validación (portada escaneada, pocas páginas) NO son
    # errores: la identificación los informa y el usuario corrige. Solo se
    # considera error un PDF que no se pudo abrir, que está vacío o cuya
    # extensión no es PDF. Si el archivo está PROTEGIDO con contraseña, no se
    # puede extraer nada, pero si el trabajo ya existe se conservan sus
    # datos registrados para que el usuario pueda completarlos a mano.
    errores_validacion = list(validacion.get("errores", []))

    solo_protegido = (
        validacion.get("estado") == "PROTEGIDO"
        and duplicado is not None
    )

    if not validacion.get("valido") and not solo_protegido:
        errores.append(
            "El PDF no pudo validarse: "
            + str(validacion.get("estado", "estado desconocido"))
        )

        errores.extend(errores_validacion)

        # Si el trabajo existe, se muestran sus datos ya registrados
        # aunque el PDF no se haya podido procesar.
        if duplicado:
            datos = normalizar_datos_duplicados(duplicado["documento"])

        datos["nombre_archivo_original"] = ruta.name
        datos["ruta_archivo"] = str(ruta)
        datos["estado_registro"] = "ERROR"

        return datos, errores, advertencias, duplicado, previos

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

        if duplicado:
            datos = normalizar_datos_duplicados(duplicado["documento"])

        datos["nombre_archivo_original"] = ruta.name
        datos["ruta_archivo"] = str(ruta)
        datos["estado_registro"] = "ERROR"

        return datos, errores, advertencias, duplicado, previos

    advertencias.extend(
        str(observacion)
        for observacion in validacion.get("observaciones", [])
    )

    advertencias.extend(
        str(observacion)
        for observacion in extraccion.get("observaciones", [])
    )

    # ------------------------------------------------------------------------
    # PASO 3. Identificación de metadatos.
    # ------------------------------------------------------------------------

    resultado = identificar_metadatos(ruta, extraccion)

    datos_pdf = resultado_a_formulario(resultado)

    if duplicado:

        # -------------------------------------------------------------------
        # TRABAJO YA REGISTRADO.
        #
        # CRITERIO DEL FORMULARIO (definido por el usuario):
        #
        #   1. El campo de texto de cada dato se llena NORMALMENTE con lo
        #      extraído del PDF. No se conserva el valor anterior en el
        #      campo: así el usuario sabe siempre qué rescató el sistema.
        #   2. El valor que ya existía en la base de datos se envía aparte
        #      (diccionario 'previos') y la plantilla lo muestra debajo de
        #      la etiqueta de ese campo, para comparar manualmente.
        #   3. Si el PDF no extrajo nada para un campo pero la base tenía
        #      un valor, ese valor se usa (se fusiona) para no perder
        #      información.
        #   4. Si el campo no tenía valor previo, debajo de la etiqueta no
        #      se muestra nada y solo aparece lo extraído del PDF.
        # -------------------------------------------------------------------

        datos_registrados = normalizar_datos_duplicados(
            duplicado["documento"]
        )

        # Valores ya registrados que se mostrarán bajo cada etiqueta.
        #
        # Se incluyen aunque coincidan con lo extraído del PDF, porque el
        # usuario debe ver siempre qué había registrado antes. Los campos
        # de control (estado de registro, nombre y ruta del archivo) se
        # excluyen: son técnicos y no se corrigen desde el formulario.
        previos = {}

        for campo in CAMPOS_COMPARABLES:

            valor_previo = _texto(datos_registrados.get(campo))

            if valor_previo:
                previos[campo] = valor_previo

        # El formulario parte de lo extraído del PDF; los campos que el PDF
        # no supo obtener se completan con lo ya registrado.
        datos = fusionar_datos(datos_registrados, datos_pdf)

    else:

        datos = datos_pdf

    # Los datos del archivo se fijan con la ruta real del servidor.
    datos["nombre_archivo_original"] = ruta.name
    datos["ruta_archivo"] = str(ruta)

    # ------------------------------------------------------------------------
    # CÓDIGO DE BIBLIOTECA EN EL FORMULARIO.
    #
    # El código lo asigna la biblioteca y viaja en el nombre del PDF
    # (T.3131.pdf). Se muestra así, SIN el prefijo uuid_ con que el servidor
    # guarda el archivo ni la extensión: el usuario no debe ver ni editar el
    # nombre interno. guardar_documento() vuelve a extraerlo del archivo.
    # ------------------------------------------------------------------------

    codigo_visible = extraer_codigo_de_nombre_archivo(ruta.name)[0]

    if codigo_visible:
        datos["codigo_biblioteca_original"] = codigo_visible

    if resultado.get("requiere_revision_manual"):
        advertencias.append(
            "La identificación automática dejó campos pendientes. "
            "Revise y corrija los datos antes de guardar."
        )

    return datos, errores, advertencias, duplicado, previos


def _titulo_de_portada(ruta_pdf):
    """
    Obtiene un título aproximado de la portada para la huella de metadatos.

    ENTRADA:
        ruta_pdf: ruta del archivo PDF.

    SALIDA:
        Texto de la portada o "" si no se puede extraer.

    USO:
        Permite detección por huella sin duplicar la lógica de extracción
        de metadatos. La huella solo advierte, nunca bloquea.
    """

    try:
        extraccion = extraer_texto_pdf(Path(ruta_pdf))

        for pagina in extraccion.get("paginas_extraidas", []):
            if pagina.get("numero_pagina") == 1:
                return pagina.get("texto", "") or ""

    except Exception:
        return ""

    return ""
