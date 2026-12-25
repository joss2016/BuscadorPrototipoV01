"""
===============================================================================
PROYECTO: Prototipo de búsqueda de trabajos de grado
SISTEMA: Comparación de los métodos Booleano, TF-IDF y BM25
BASE DE DATOS: tesis_busquedav01

ARCHIVO: apps/documentos/duplicados.py
MÓDULO: Detección de trabajos de grado duplicados
VERSIÓN: 1.0
FECHA: 10/12/2026

DESCRIPCIÓN:
    Implementa las tres señales de detección de duplicados del prototipo
    y decide, para cada caso, si el registro debe bloquearse o solo
    advertirse.

SEÑALES (en orden de prioridad):

    1. HASH SHA-256 DEL ARCHIVO (señal definitiva)
       Dos archivos idénticos byte a byte producen el mismo hash.
       La base de datos impide duplicados con un índice único parcial
       (uq_documentos_hash_sha256).

    2. CÓDIGO DE BIBLIOTECA (señal fuerte)
       El nombre del PDF (T.1526, TM-2615, PG.1316) es el código que
       asignó la biblioteca. Si el código ya existe, es el mismo trabajo,
       aunque uno provenga de una importación de Excel y otro de un PDF.
       La base de datos impide duplicados con uq_documentos_codigo_biblioteca.

    3. HUELLA DE METADATOS (señal débil, solo advierte)
       Hash de título normalizado + autor normalizado + año.
       Detecta posibles duplicados cuando el archivo cambió (dos
       digitalizaciones del mismo trabajo, un PDF corregido, etc.).

       NO se bloquea, porque puede haber falsos positivos: una tesis y
       el artículo derivado pueden compartir título, autor y año.

FUNCIONES PRINCIPALES:

    1. normalizar_codigo_biblioteca()
       Normaliza el código T.1526 / T-1526 / T_1526 -> "t 1526".

    2. extraer_codigo_de_nombre_archivo()
       Obtiene el código a partir del nombre del PDF.

    3. calcular_hash_archivo()
       SHA-256 del contenido binario.

    4. calcular_huella_metadatos()
       Hash de los metadatos bibliográficos.

    5. buscar_duplicado()
       Detecta si un documento ya existe y devuelve qué tipo de
       coincidencia se encontró.

    6. normalizar_datos_duplicados()
       Devuelve los datos del documento encontrado con la estructura del
       formulario, para que el usuario pueda revisarlos y completarlos.

DEPENDENCIAS:
    - hashlib, re, unicodedata
    - apps.db.conexion_bd
    - apps.busqueda.preprocesamiento.normalizar_texto

IMPORTANTE:
    - La base de datos es la última línea de defensa: los índices únicos
      garantizan que, incluso si la aplicación falla, nunca se almacenen
      dos documentos con el mismo hash o el mismo código.
    - Este módulo implementa la verificación previa para poder informar
      al usuario de forma útil y para poder completar registros
      incompletos en lugar de rechazarlos.
===============================================================================
"""

import hashlib
import re

from apps.busqueda.preprocesamiento import normalizar_texto
from apps.db import conexion_bd


# ============================================================================
# 1. CONSTANTES
# ============================================================================

# Tipos de coincidencia, en orden de fuerza.
TIPO_HASH = "HASH"
TIPO_CODIGO = "CODIGO"
TIPO_HUELLA = "HUELLA"

# Mensajes asociados a cada tipo.
MENSAJES_TIPO = {
    TIPO_HASH: (
        "El archivo PDF ya fue registrado anteriormente. "
        "Sus datos se muestran abajo para que pueda corregirlos o "
        "completarlos, sin crear un documento nuevo."
    ),
    TIPO_CODIGO: (
        "El código de biblioteca ya existe en el repositorio. "
        "Se trata del mismo trabajo registrado antes. "
        "Sus datos se muestran abajo para que pueda corregirlos o "
        "completarlos."
    ),
    TIPO_HUELLA: (
        "Existe un trabajo registrado con el mismo título, autor y año. "
        "Verifique si es el mismo documento antes de continuar. "
        "Si es un trabajo distinto, puede guardar de todos modos."
    ),
}

# Solo el hash y el código bloquean de forma definitiva la creación de un
# duplicado. La huella advierte, pero no impide guardar.
TIPOS_BLOQUEANTES = (TIPO_HASH, TIPO_CODIGO)


# ============================================================================
# 2. CÓDIGO DE BIBLIOTECA
# ============================================================================

def normalizar_codigo_biblioteca(codigo):
    """
    Normaliza un código de biblioteca para compararlo.

    ENTRADA:
        codigo: código original o nombre de archivo.

    SALIDA:
        Código normalizado en minúsculas con separadores uniformes, o "".

    EJEMPLOS:
        T.1526   -> t 1526
        T-1526   -> t 1526
        TM_2615  -> tm 2615
        PG 1316  -> pg 1316

    CRITERIOS:
        - Se quita la extensión .pdf si está presente.
        - Se reemplazan puntos, guiones, barras y guiones bajos por
          espacio.
        - Se colapsan espacios repetidos.

    JUSTIFICACIÓN:
        Los nombres de archivo de la biblioteca varían la puntuación
        (T.1526, T-1526, T 1526). Normalizarla evita que el mismo
        trabajo se registre tres veces.
    """

    if not codigo:
        return ""

    texto = str(codigo).strip().strip("\"'“”‘’")

    # Quitar la extensión si es el nombre de un archivo.
    texto = re.sub(r"\.(pdf|docx?|xlsx?)$", "", texto, flags=re.IGNORECASE)

    # Separadores -> espacio.
    texto = re.sub(r"[.\-_/\\]+", " ", texto)

    # Espacios uniformes.
    texto = re.sub(r"\s+", " ", texto).strip().lower()

    return texto


def extraer_codigo_de_nombre_archivo(nombre_archivo):
    """
    Obtiene el código de biblioteca a partir del nombre del PDF.

    ENTRADA:
        nombre_archivo: nombre del archivo, con o sin ruta.

    SALIDA:
        Tupla (codigo_original, codigo_normalizado).

    EJEMPLOS:
        "T.1526.pdf"                 -> ("T.1526", "t 1526")
        "C:\\docs\\TM-2615.pdf"      -> ("TM-2615", "tm 2615")
        "PG.1316 - copia.pdf"        -> ("PG.1316 - copia", "pg 1316 copia")

    CRITERIOS:
        - Se toma solo el nombre, sin la ruta ni la extensión.
        - Se conserva el nombre original para mostrarlo en la interfaz.
        - Si el nombre tiene el prefijo de unicidad que agrega el
          servidor (uuid_), se elimina antes de extraer el código.
    """

    if not nombre_archivo:
        return "", ""

    # Si el valor es una ruta completa, se toma solo el nombre.
    nombre = str(nombre_archivo).replace("\\", "/").split("/")[-1].strip()

    # Quitar el prefijo uuid_ que se agrega al guardar el archivo.
    #
    # Se repite el reemplazo porque un archivo puede arrastrar más de un
    # prefijo (por ejemplo, al volver a subir un PDF ya guardado por el
    # servidor): uuid1_uuid2_T.3131.pdf -> T.3131.pdf. Si solo se quitara
    # uno, el código quedaría como "<uuid> t 3131" y el trabajo registrado
    # no se reconocería como el mismo.
    nombre = re.sub(r"^(?:[0-9a-f]{32}_)+", "", nombre)

    # Quitar la extensión.
    codigo_original = re.sub(
        r"\.pdf$",
        "",
        nombre,
        flags=re.IGNORECASE,
    ).strip()

    return codigo_original, normalizar_codigo_biblioteca(codigo_original)


# ============================================================================
# 3. HASHES
# ============================================================================

def calcular_hash_archivo(ruta_archivo):
    """
    Calcula el SHA-256 del contenido de un archivo.

    ENTRADA:
        ruta_archivo: ruta del archivo en disco.

    SALIDA:
        Cadena hexadecimal de 64 caracteres, o None si el archivo no
        existe o no se puede leer.

    NOTA:
        La lectura se hace en bloques para no cargar un PDF entero en
        memoria.
    """

    from pathlib import Path

    if not ruta_archivo:
        return None

    ruta = Path(ruta_archivo)

    if not ruta.exists():
        return None

    hash_sha256 = hashlib.sha256()

    try:

        with open(ruta, "rb") as archivo:

            for bloque in iter(lambda: archivo.read(1024 * 1024), b""):
                hash_sha256.update(bloque)

    except OSError:
        return None

    return hash_sha256.hexdigest()


def calcular_huella_metadatos(titulo, autor, anio):
    """
    Calcula la huella de metadatos de un documento.

    ENTRADA:
        titulo: título original.
        autor: nombre del autor.
        anio: año de publicación.

    SALIDA:
        Hash SHA-256 hexadecimal, o None si faltan datos.

    CRITERIOS:
        - Si falta el título, no se calcula: cualquier trabajo sin título
          colisionaría con otro sin título.
        - El autor y el año son opcionales; si faltan, la huella sigue
          siendo útil, pero menos específica.
        - Los valores se normalizan antes de hashear, de modo que
          "Sistema de Gestión" y "SISTEMA DE GESTION" producen la misma
          huella.
    """

    titulo_normalizado = normalizar_texto(titulo)

    if not titulo_normalizado:
        return None

    autor_normalizado = normalizar_texto(autor)
    anio_normalizado = re.sub(r"\D", "", str(anio)) if anio else ""

    material = "|".join([
        titulo_normalizado,
        autor_normalizado,
        anio_normalizado,
    ])

    return hashlib.sha256(material.encode("utf-8")).hexdigest()


# ============================================================================
# 4. CONSULTAS
# ============================================================================

# Columnas que se recuperan del documento encontrado.
COLUMNAS_DUPLICADO = (
    "id_documento",
    "titulo_original",
    "tipo_trabajo_original",
    "nivel_academico",
    "programa_postgrado_original",
    "programa_version_original",
    "programa_gestion_original",
    "programa_paralelo_original",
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
    "codigo_biblioteca_original",
    "estado_registro",
    "estado_completitud",
    "origen_registro",
    "hash_sha256",
    "requiere_revision_manual",
    "observaciones_procesamiento",
    "finalidad_academica_original",
    "ubicacion_original",
)


def _buscar_por_condicion(condicion, valores):
    """
    Busca un documento por una condición SQL.

    ENTRADA:
        condicion: fragmento de la cláusula WHERE.
        valores: parámetros de la condición.

    SALIDA:
        Diccionario con los datos del documento y sus personas, o None.
    """

    with conexion_bd() as conexion:

        with conexion.cursor() as cursor:

            cursor.execute(
                f"""
                SELECT {", ".join(COLUMNAS_DUPLICADO)}
                FROM documentos
                WHERE {condicion}
                ORDER BY id_documento
                LIMIT 1
                """,
                valores,
            )

            fila = cursor.fetchone()

            if not fila:
                return None

            documento = dict(zip(COLUMNAS_DUPLICADO, fila))

            cursor.execute(
                """
                SELECT dp.rol, p.nombre_completo, dp.designacion_original,
                       dp.id_persona
                FROM documento_personas dp
                INNER JOIN personas p ON p.id_persona = dp.id_persona
                WHERE dp.id_documento = %s
                ORDER BY dp.orden
                """,
                (documento["id_documento"],),
            )

            documento["personas"] = cursor.fetchall()

    return documento


def buscar_duplicado(
    hash_archivo=None,
    codigo_normalizado=None,
    huella_metadatos=None,
):
    """
    Busca un documento duplicado con las tres señales.

    ENTRADA:
        hash_archivo: SHA-256 del archivo (opcional).
        codigo_normalizado: código de biblioteca normalizado (opcional).
        huella_metadatos: huella de título+autor+año (opcional).

    SALIDA:
        Diccionario o None:
        {
            "tipo": "HASH" | "CODIGO" | "HUELLA",
            "bloqueante": True | False,
            "mensaje": str,
            "documento": {...},
        }

    PROCESO:
        1. Si hay hash, se busca por hash: es la señal definitiva.
        2. Si no, y hay código, se busca por código.
        3. Si no, y hay huella, se busca por huella (solo advierte).

    NOTA:
        Se evalúan en orden y se devuelve la primera coincidencia,
        porque la más fuerte es la que debe informarse al usuario.
    """

    if hash_archivo:

        documento = _buscar_por_condicion(
            "hash_sha256 = %s",
            (hash_archivo,),
        )

        if documento:
            return {
                "tipo": TIPO_HASH,
                "bloqueante": True,
                "mensaje": MENSAJES_TIPO[TIPO_HASH],
                "documento": documento,
            }

    if codigo_normalizado:

        documento = _buscar_por_condicion(
            "codigo_biblioteca_normalizado = %s",
            (codigo_normalizado,),
        )

        if documento:
            return {
                "tipo": TIPO_CODIGO,
                "bloqueante": True,
                "mensaje": MENSAJES_TIPO[TIPO_CODIGO],
                "documento": documento,
            }

    if huella_metadatos:

        documento = _buscar_por_condicion(
            "huella_metadatos = %s",
            (huella_metadatos,),
        )

        if documento:
            return {
                "tipo": TIPO_HUELLA,
                "bloqueante": False,
                "mensaje": MENSAJES_TIPO[TIPO_HUELLA],
                "documento": documento,
            }

    return None


# ============================================================================
# 5. CONVERSIÓN A LA ESTRUCTURA DEL FORMULARIO
# ============================================================================

def normalizar_datos_duplicados(documento):
    """
    Convierte un documento encontrado en los datos del formulario.

    ENTRADA:
        documento: diccionario devuelto por buscar_duplicado()["documento"].

    SALIDA:
        Diccionario con los campos del formulario
        (ver apps/documentos/precarga_formulario.py).

    USO:
        Cuando el usuario carga un PDF de un trabajo que ya existe, el
        formulario se llena con LOS DATOS YA REGISTRADOS, para que el
        usuario vea lo que hay y complete lo que falte, sin crear un
        registro nuevo.

    CRITERIOS:
        - Se conservan los valores existentes (no se sobrescriben con
          los del PDF en blanco).
        - Las personas se asignan a su rol correspondiente.
    """

    from apps.documentos.precarga_formulario import formulario_vacio

    datos = formulario_vacio()

    correspondencias = {
        "titulo_original": "titulo_original",
        "tipo_trabajo_original": "tipo_trabajo_original",
        "nivel_academico": "nivel_academico",
        "programa_postgrado_original": "programa_postgrado_original",
        "programa_version_original": "programa_version_original",
        "programa_gestion_original": "programa_gestion_original",
        "programa_paralelo_original": "programa_paralelo_original",
        "anio_publicacion": "anio_publicacion",
        "resumen_original": "resumen_original",
        "palabras_clave_original": "palabras_clave_original",
        "abstract_original": "abstract_original",
        "keywords_original": "keywords_original",
        "objetivo_general_original": "objetivo_general_original",
        "hipotesis_original": "hipotesis_original",
        "resultados_original": "resultados_original",
        "conclusiones_original": "conclusiones_original",
        "nombre_archivo_original": "nombre_archivo_original",
        "ruta_archivo": "ruta_archivo",
        "estado_registro": "estado_registro",
        "finalidad_academica_original": "finalidad_academica_original",
        "ubicacion_original": "ubicacion_original",
        "observaciones_procesamiento": "observaciones_procesamiento",
    }

    for campo_base, campo_formulario in correspondencias.items():

        valor = documento.get(campo_base)

        datos[campo_formulario] = "" if valor is None else str(valor)

    datos["requiere_revision_manual"] = bool(
        documento.get("requiere_revision_manual")
    )

    # ------------------------------------------------------------------------
    # PERSONAS POR ROL.
    # ------------------------------------------------------------------------

    for rol, nombre, designacion, id_persona in documento.get("personas", []):

        clave = rol.lower()

        if not datos.get(clave + "_original"):

            datos[clave + "_original"] = nombre or ""
            datos[clave + "_designacion"] = designacion or ""

            # Identidad de la persona registrada: se conserva para que al
            # guardar se ACTUALICE su nombre en lugar de crear otra.
            # (La consulta devuelve dp.rol, p.nombre_completo,
            #  dp.designacion_original y dp.id_persona.)
            datos[clave + "_nombre_registrado"] = nombre or ""

            datos[clave + "_id_persona"] = str(id_persona)

    return datos


# ============================================================================
# 6. COMPLETITUD DEL REGISTRO
# ============================================================================

def calcular_estado_completitud(datos, tiene_archivo):
    """
    Determina el estado de completitud de un documento.

    ENTRADA:
        datos: campos del formulario.
        tiene_archivo: True si el registro cuenta con archivo PDF. Es
                       suficiente que exista el PDF: no se exige que el
                       campo nombre_archivo_original esté completo, porque
                       el archivo ya está guardado en el servidor.

    SALIDA:
        "COMPLETO", "INCOMPLETO" o "EN_REVISION".

    CRITERIOS:
        - Sin archivo -> INCOMPLETO (registro importado desde Excel).
        - Con archivo y datos obligatorios completos -> COMPLETO.
        - Con archivo pero datos obligatorios pendientes -> EN_REVISION
          (el PDF ya está asociado, pero falta revisar la información).

    IMPORTANTE:
        El estado describe la INFORMACIÓN del registro, no la existencia
        del archivo. Un trabajo importado de Excel al que después se le
        carga y guarda su PDF deja de estar INCOMPLETO y pasa a COMPLETO
        o EN_REVISION según sus datos obligatorios.
    """

    if not tiene_archivo:
        return "INCOMPLETO"

    obligatorios = (
        datos.get("titulo_original"),
        datos.get("autor_original"),
        datos.get("tutor_original"),
        datos.get("anio_publicacion"),
    )

    if any(not valor for valor in obligatorios):
        return "EN_REVISION"

    return "COMPLETO"


def campos_faltantes(datos):
    """
    Enumera los campos relevantes que están vacíos.

    ENTRADA:
        datos: campos del formulario.

    SALIDA:
        Lista de nombres de campos vacíos.

    USO:
        Se muestra en el listado y en el detalle para que el usuario
        sepa qué información falta completar.
    """

    campos = (
        ("titulo_original", "título"),
        ("tipo_trabajo_original", "tipo de trabajo"),
        ("nivel_academico", "nivel académico"),
        ("autor_original", "autor"),
        ("tutor_original", "tutor"),
        ("anio_publicacion", "año"),
        ("resumen_original", "resumen"),
        ("palabras_clave_original", "palabras clave"),
        ("ruta_archivo", "archivo PDF"),
    )

    return [
        etiqueta
        for campo, etiqueta in campos
        if not datos.get(campo)
    ]
