"""
===============================================================================
PROYECTO: Prototipo de búsqueda de trabajos de grado
SISTEMA: Comparación de los métodos Booleano, TF-IDF y BM25
BASE DE DATOS: tesis_busquedav01

ARCHIVO: apps/documentos/importacion_excel.py
MÓDULO: Importación masiva de trabajos desde Excel
VERSIÓN: 1.0
FECHA: 10/12/2026

DESCRIPCIÓN:
    Importa trabajos de grado desde un archivo Excel (.xlsx) cuyos
    listados provienen de la biblioteca y suelen estar incompletos.

    El objetivo es poblar el repositorio con los datos disponibles
    (título, autor, tutor, revisor, asesor, año, código) y completarlos
    después con el PDF desde el módulo de carga.

FILOSOFÍA DE LA IMPORTACIÓN:

    Los datos importados son INCOMPLETOS por definición: no tienen
    resumen, palabras clave ni archivo PDF. Por eso el documento se
    registra con estado_completitud = 'INCOMPLETO' y origen 'EXCEL'.

    Cuando después se cargue el PDF de ese trabajo desde el módulo de
    carga, la detección de duplicados por código de biblioteca lo
    encontrará y el formulario se abrirá con los datos ya registrados
    para completarlos.

MAPEO DE COLUMNAS:

    El archivo debe tener en la PRIMERA FILA los nombres de los campos.
    El orden de las columnas NO importa: cada columna se asocia al
    campo cuyo nombre coincida con su cabecera.

    Cabeceras aceptadas (sin distinguir mayúsculas, tildes ni espacios):

        titulo       también: título, titulo_original, nombre
        autor        también: autor_original, postulante, tesista
        tutor        también: tutor_original, docente_tutor
        revisor      también: revisor_original
        asesor       también: asesor_original
        anio         también: año, gestion, anio_publicacion, año_publicacion
        codigo       también: código, codigo_biblioteca, codigo_pdf,
                              nombre_archivo, archivo

    Cualquier otra columna se IGNORA y se informa en el resultado.

DETECCIÓN DE DUPLICADOS EN LA IMPORTACIÓN:

    Para cada fila se comprueba:

        1. ¿Existe un documento con el mismo código de biblioteca?
           -> se OMITE (es el mismo trabajo ya registrado).

        2. ¿Existe un documento con el mismo título y autor, sin código?
           -> se trata como el mismo registro: se COMPLETA con los datos
              que falten (código, tutor, revisor, año) en lugar de crear
              uno nuevo.

        3. Si no existe, se CREA con los datos disponibles.

    El resultado de la importación informa, fila por fila, qué ocurrió.

DEPENDENCIAS:
    - openpyxl: lectura de archivos .xlsx
    - apps.documentos.duplicados: normalización de códigos y personas
    - apps.documentos.repositorio_documentos: guardar_documento

IMPORTANTE:
    - La importación usa guardar_documento(), de modo que las personas
      se buscan o crean en la tabla personas exactamente igual que en
      el formulario de registro.
    - El texto_busqueda_combinado se genera también para los registros
      importados, de manera que son recuperables por los tres motores
      aunque les falte el PDF.
===============================================================================
"""

import re
import unicodedata
from pathlib import Path

from openpyxl import load_workbook

from apps.documentos.duplicados import (
    normalizar_codigo_biblioteca,
)
from apps.documentos.repositorio_documentos import guardar_documento
from apps.db import conexion_bd


# ============================================================================
# 1. MAPEO DE CABECERAS
# ============================================================================

# Cada campo lógico admite varios nombres de columna.
# Las claves ya están normalizadas (sin tildes, minúsculas, con guion bajo).
MAPEO_CABECERAS = {
    # IMPORTANTE:
    #   Las variantes están ya normalizadas: sin tildes, sin la ñ,
    #   en minúsculas y con guion bajo. Escribir "año" o "código"
    #   aquí sería un error, porque normalizar_cabecera() siempre
    #   devuelve "ano" y "codigo" respectivamente.
    "titulo_original": (
        "titulo", "titulo_original", "nombre", "tema",
        "titulo_del_trabajo", "nombre_del_trabajo",
    ),
    "autor_original": (
        "autor", "autor_original", "autores", "postulante", "tesista",
        "estudiante", "nombre_autor",
    ),
    "tutor_original": (
        "tutor", "tutor_original", "tutores", "docente_tutor", "guia",
        "nombre_tutor",
    ),
    "revisor_original": (
        "revisor", "revisor_original", "revisores", "nombre_revisor",
    ),
    "asesor_original": (
        "asesor", "asesor_original", "asesores", "nombre_asesor",
    ),
    # En los listados de la biblioteca el campo "gestión" es el AÑO de
    # defensa, no la gestión administrativa/planificación del trabajo.
    # NO se admite "fecha" ni "fecha_defensa" aquí: si la columna trae
    # una fecha (defensa, ingreso a biblioteca, catalogación), el año
    # extraído sería de un evento distinto al de la publicación del trabajo.
    "anio_publicacion": (
        "anio", "ano", "anio_publicacion", "ano_publicacion",
        "gestion", "anio_defensa", "ano_defensa",
    ),
    "codigo_biblioteca_original": (
        "codigo", "codigo_biblioteca", "codigo_pdf",
        "codigo_de_biblioteca", "nombre_archivo", "archivo", "nro",
        "numero", "num",
    ),
    # "modalidad" se excluye a propósito: en los listados puede referirse a
    # la modalidad de graduación (tesis, proyecto) o a la modalidad de
    # estudio (presencial, semipresencial), y no se puede distinguir.
    # "programa" queda reservado para el nivel académico y NO se mapea
    # a tipo de trabajo (en postgrado "Maestría"/"Doctorado" es nivel).
    "tipo_trabajo_original": (
        "tipo", "tipo_trabajo", "tipo_de_trabajo", "tipo_de_graduacion",
    ),
    "nivel_academico": (
        "nivel", "nivel_academico", "programa",
    ),
    "resumen_original": (
        "resumen", "resumen_original",
    ),
    "palabras_clave_original": (
        "palabras_clave", "palabras_claves", "keywords_es", "claves",
    ),
    "keywords_original": (
        "keywords", "keywords_en", "key_words", "key_words_en",
    ),
    "abstract_original": (
        "abstract", "abstract_en", "resumen_en",
    ),
}


# ============================================================================
# 2. NORMALIZACIÓN DE CABECERAS
# ============================================================================

def normalizar_cabecera(cabecera):
    """
    Normaliza el nombre de una columna del Excel.

    ENTRADA:
        cabecera: texto de la primera fila.

    SALIDA:
        Cadena en minúsculas, sin tildes, con guiones bajos en lugar de
        espacios.

    EJEMPLOS:
        "Título"          -> "titulo"
        "Año Publicación" -> "ano_publicacion"  (la ñ se reduce a n)
        "Código PDF"      -> "codigo_pdf"
    """

    if cabecera is None:
        return ""

    texto = unicodedata.normalize("NFD", str(cabecera))

    texto = "".join(
        caracter for caracter in texto
        if unicodedata.category(caracter) != "Mn"
    )

    texto = texto.lower().strip()

    texto = re.sub(r"[^a-z0-9]+", "_", texto)

    return texto.strip("_")


def construir_mapa_columnas(cabeceras):
    """
    Asocia cada columna del Excel con un campo lógico.

    ENTRADA:
        cabeceras: lista de textos de la primera fila.

    SALIDA:
        Tupla (mapa, columnas_ignoradas):
            mapa: { indice_columna: nombre_del_campo }
            columnas_ignoradas: lista de nombres de columna sin uso.
    """

    mapa = {}
    ignoradas = []

    for indice, cabecera in enumerate(cabeceras):

        normalizada = normalizar_cabecera(cabecera)

        if not normalizada:
            continue

        campo_encontrado = None

        for campo, variantes in MAPEO_CABECERAS.items():

            if normalizada in variantes:
                campo_encontrado = campo
                break

        if campo_encontrado and campo_encontrado not in mapa.values():

            mapa[indice] = campo_encontrado

        else:

            ignoradas.append(str(cabecera))

    return mapa, ignoradas


# ============================================================================
# 3. LECTURA DEL ARCHIVO
# ============================================================================

def leer_filas(ruta_excel, hoja=None):
    """
    Lee las filas de un archivo Excel.

    ENTRADA:
        ruta_excel: ruta del archivo .xlsx.
        hoja: nombre o índice de la hoja. Por defecto, la primera.

    SALIDA:
        Tupla (cabeceras, filas):
            cabeceras: lista de valores de la primera fila.
            filas: lista de listas con los valores de las filas de datos.

    NOTA:
        Se descartan las filas completamente vacías.
    """

    libro = load_workbook(
        filename=ruta_excel,
        read_only=True,
        data_only=True,
    )

    if hoja is None:
        hoja_activa = libro.worksheets[0]
    elif isinstance(hoja, int):
        hoja_activa = libro.worksheets[hoja]
    else:
        hoja_activa = libro[hoja]

    # Caché de fórmulas: data_only=True devuelve None cuando el archivo
    # se guardó sin que Excel calculara la fórmula (generado por script,
    # copiado, o guardado con "no recalcular"). En ese caso se abre el
    # mismo libro sin data_only y se recorre en paralelo para rescatar
    # el último resultado almacenado en el XML de la hoja.
    libro_formulas = load_workbook(
        filename=ruta_excel,
        read_only=True,
        data_only=False,
    )

    hoja_formulas = libro_formulas[hoja_activa.title]

    valores = list(hoja_activa.iter_rows(values_only=True))

    valores_formulas = list(hoja_formulas.iter_rows(values_only=True))

    libro.close()
    libro_formulas.close()

    # Reemplazar los None que provienen de una fórmula por su resultado
    # en caché cuando openpyxl lo expone (hoja con <v> guardado).
    for indice_fila, fila_formulas in enumerate(valores_formulas):

        if indice_fila >= len(valores):
            break

        for indice_columna, valor_formula in enumerate(fila_formulas):

            if indice_columna >= len(valores[indice_fila]):
                break

            if (
                valores[indice_fila][indice_columna] is None
                and valor_formula is not None
                and not (
                    isinstance(valor_formula, str)
                    and valor_formula.startswith("=")
                )
            ):

                valores[indice_fila][indice_columna] = valor_formula

    if not valores:
        return [], []

    cabeceras = list(valores[0])

    filas = []

    for fila in valores[1:]:

        # Descartar filas totalmente vacías.
        if all(
            valor is None or str(valor).strip() == ""
            for valor in fila
        ):
            continue

        filas.append(list(fila))

    return cabeceras, filas


# ============================================================================
# 4. CONVERSIÓN DE UNA FILA A DATOS DEL DOCUMENTO
# ============================================================================

def convertir_valor_texto(valor, valor_cache=None):
    """
    Convierte el valor de una celda en texto limpio.

    ENTRADA:
        valor: valor de celda (puede ser número, fecha o None).
        valor_cache: valor guardado como último resultado de la fórmula
            (opcional). Solo se usa cuando la celda es una fórmula sin
            resultado calculado.

    SALIDA:
        Cadena limpia, sin decimales innecesarios en números enteros
        y sin las comillas externas que a veces traen las celdas.

    NOTA:
        Muchos listados de biblioteca guardan el título entre comillas
        ("SISTEMA DE ..."). Esas comillas no forman parte del título y
        afectarían al texto de búsqueda, por eso se eliminan aquí.
    """

    # Si el valor es una fórmula sin caché (openpyxl devuelve el texto
    # '=SUMA(...)' o None), y el archivo guardó el último resultado, se
    # usa ese resultado. Sin esto los años calculados con fórmulas se
    # perdían al importar.
    if valor_cache not in (None, "") and (
        valor is None or (isinstance(valor, str) and valor.startswith("="))
    ):
        valor = valor_cache

    if valor is None:
        return ""

    # openpyxl devuelve números como float; 2024.0 debe ser "2024".
    if isinstance(valor, float) and valor.is_integer():
        return str(int(valor))

    texto = re.sub(r"\s+", " ", str(valor)).strip()

    # Quitar comillas externas (rectas o tipográficas), incluidas las
    # comillas de apertura sin cierre por un salto de línea.
    aperturas = ('"', "'", "\u201c", "\u2018", "\u00ab")
    cierres = ('"', "'", "\u201d", "\u2019", "\u00bb")

    cambio = True

    while cambio and len(texto) >= 2:

        cambio = False

        if texto[0] in aperturas and texto[-1] in cierres:

            interior = texto[1:-1].strip()

            if interior:
                texto = interior
                cambio = True
                continue

        if (
            texto[0] in aperturas
            and not any(caracter in texto[1:] for caracter in aperturas + cierres)
        ):

            interior = texto[1:].strip()

            if interior:
                texto = interior
                cambio = True

    return texto


def fila_a_documento(fila, mapa_columnas):
    """
    Convierte una fila del Excel en datos del formulario.

    ENTRADA:
        fila: lista de valores de una fila.
        mapa_columnas: asociación columna -> campo.

    SALIDA:
        Diccionario con los campos del documento.
    """

    from apps.documentos.precarga_formulario import formulario_vacio

    datos = formulario_vacio()

    for indice, campo in mapa_columnas.items():

        if indice >= len(fila):
            continue

        valor = convertir_valor_texto(fila[indice])

        if campo == "anio_publicacion":

            # Se extraen los 4 dígitos del año.
            coincidencia = re.search(r"(19|20)\d{2}", valor)

            datos[campo] = coincidencia.group(0) if coincidencia else ""

            continue

        if campo == "nivel_academico":

            nivel = valor.upper()

            if "POST" in nivel or "MAESTR" in nivel or "DOCTOR" in nivel:
                datos[campo] = "POSTGRADO"
            elif "PRE" in nivel or "LICENCIAT" in nivel:
                datos[campo] = "PREGRADO"
            else:
                datos[campo] = ""

            continue

        datos[campo] = valor

    # ------------------------------------------------------------------------
    # Valores derivados de la importación.
    # ------------------------------------------------------------------------

    datos["estado_registro"] = "PENDIENTE"
    datos["estado_completitud"] = "INCOMPLETO"

    return datos


# ============================================================================
# 5. BÚSQUEDA DE REGISTROS EXISTENTES
# ============================================================================

def _buscar_por_codigo(codigo_normalizado):
    """
    Busca un documento por su código de biblioteca normalizado.

    ENTRADA:
        codigo_normalizado: código normalizado.

    SALIDA:
        id_documento o None.
    """

    if not codigo_normalizado:
        return None

    with conexion_bd() as conexion:

        with conexion.cursor() as cursor:

            cursor.execute(
                """
                SELECT id_documento FROM documentos
                WHERE codigo_biblioteca_normalizado = %s
                LIMIT 1
                """,
                (codigo_normalizado,),
            )

            fila = cursor.fetchone()

    return fila[0] if fila else None


def _buscar_por_titulo_autor(titulo, autor):
    """
    Busca un documento por título normalizado y autor.

    ENTRADA:
        titulo: título del trabajo.
        autor: nombre del autor.

    SALIDA:
        id_documento o None.

    CRITERIOS:
        - El título debe coincidir exactamente (normalizado).
        - El autor es opcional: si la fila del Excel no lo trae, se
          compara solo por título, que es la señal más estable.
        - Se prefiere un registro SIN código de biblioteca, porque es
          el que la importación anterior dejó incompleto.
    """

    from apps.busqueda.preprocesamiento import normalizar_texto

    titulo_normalizado = normalizar_texto(titulo)

    if not titulo_normalizado:
        return None

    autor_normalizado = normalizar_texto(autor)

    with conexion_bd() as conexion:

        with conexion.cursor() as cursor:

            if autor_normalizado:

                cursor.execute(
                    """
                    SELECT d.id_documento
                    FROM documentos d
                    WHERE d.titulo_normalizado = %s
                      AND EXISTS (
                          SELECT 1
                          FROM documento_personas dp
                          INNER JOIN personas p
                              ON p.id_persona = dp.id_persona
                          WHERE dp.id_documento = d.id_documento
                            AND dp.rol = 'AUTOR'
                            AND p.nombre_normalizado = %s
                      )
                    ORDER BY (d.codigo_biblioteca_normalizado IS NULL) DESC,
                             d.id_documento
                    LIMIT 1
                    """,
                    (titulo_normalizado, autor_normalizado),
                )

            else:

                cursor.execute(
                    """
                    SELECT id_documento FROM documentos
                    WHERE titulo_normalizado = %s
                    ORDER BY (codigo_biblioteca_normalizado IS NULL) DESC,
                             id_documento
                    LIMIT 1
                    """,
                    (titulo_normalizado,),
                )

            fila = cursor.fetchone()

    return fila[0] if fila else None


def _completar_documento(id_documento, datos_nuevos):
    """
    Completa un documento existente con los datos que le falten.

    ENTRADA:
        id_documento: documento a completar.
        datos_nuevos: datos provenientes de la fila del Excel.

    SALIDA:
        Lista de campos que se completaron.

    CRITERIOS:
        - NUNCA se sobrescribe un valor existente: solo se rellena lo
          que está vacío. Así una importación de Excel no puede dañar
          datos ya revisados por el usuario.
    """

    from apps.documentos.repositorio_documentos import (
        obtener_documento_para_edicion,
    )

    datos_actuales = obtener_documento_para_edicion(id_documento)

    if not datos_actuales:
        return []

    completados = []

    for campo in (
        "codigo_biblioteca_original",
        "tutor_original",
        "revisor_original",
        "asesor_original",
        "anio_publicacion",
        "tipo_trabajo_original",
        "nivel_academico",
        "resumen_original",
        "palabras_clave_original",
        "abstract_original",
        "keywords_original",
        "titulo_original",
        "autor_original",
    ):

        valor_nuevo = (datos_nuevos.get(campo) or "").strip()

        if valor_nuevo and not (datos_actuales.get(campo) or "").strip():

            datos_actuales[campo] = valor_nuevo
            completados.append(campo)

    if not completados:
        return []

    # Se conserva el estado de completitud según los datos resultantes.
    from apps.documentos.duplicados import calcular_estado_completitud

    tiene_archivo = bool(datos_actuales.get("ruta_archivo"))

    datos_actuales["estado_completitud"] = calcular_estado_completitud(
        datos_actuales,
        tiene_archivo,
    )

    guardar_documento(
        datos_actuales,
        id_documento=id_documento,
        origen_registro="EXCEL",
    )

    return completados


# ============================================================================
# 6. IMPORTACIÓN COMPLETA
# ============================================================================

def importar_excel(ruta_excel, id_usuario, nombre_archivo=None, hoja=None):
    """
    Importa los trabajos de grado de un archivo Excel.

    ENTRADA:
        ruta_excel: ruta del archivo .xlsx.
        id_usuario: usuario que realiza la importación.
        nombre_archivo: nombre original del archivo (opcional).
        hoja: hoja a leer (opcional).

    SALIDA:
        Diccionario con el resultado:
        {
            "exito": bool,
            "errores": [ ... ],
            "cabeceras_reconocidas": { campo: columna },
            "columnas_ignoradas": [ ... ],
            "total_filas": int,
            "importadas": [ { fila, id_documento, titulo } ],
            "duplicadas": [ { fila, id_documento, titulo, motivo } ],
            "completadas": [ { fila, id_documento, titulo, campos } ],
            "con_error": [ { fila, motivo } ],
            "id_importacion": int,
        }

    PROCESO:
        1. Leer las cabeceras y construir el mapa de columnas.
        2. Leer las filas.
        3. Para cada fila:
           a. Convertirla en datos del documento.
           b. Buscar duplicado por código.
           c. Buscar duplicado por título y autor.
           d. Crear, completar u omitir.
        4. Registrar el resultado en la tabla importaciones_excel.
    """

    resultado = {
        "exito": False,
        "errores": [],
        "cabeceras_reconocidas": {},
        "columnas_ignoradas": [],
        "total_filas": 0,
        "importadas": [],
        "duplicadas": [],
        "completadas": [],
        "con_error": [],
        "id_importacion": None,
    }

    ruta = Path(ruta_excel)

    if not ruta.exists():
        resultado["errores"].append(
            f"No se encontró el archivo: {ruta.name}"
        )
        return resultado

    # ------------------------------------------------------------------------
    # PASO 1. Cabeceras y mapa de columnas.
    # ------------------------------------------------------------------------

    try:
        cabeceras, filas = leer_filas(ruta, hoja)

    except Exception as error:
        resultado["errores"].append(
            f"No fue posible leer el archivo Excel: {error}"
        )
        return resultado

    if not cabeceras:
        resultado["errores"].append(
            "El archivo no tiene cabeceras en la primera fila."
        )
        return resultado

    mapa, ignoradas = construir_mapa_columnas(cabeceras)

    resultado["cabeceras_reconocidas"] = {
        MAPEO_CABECERAS.get(campo, (campo,))[0]: campo
        for campo in mapa.values()
    }

    resultado["columnas_ignoradas"] = ignoradas

    if "titulo_original" not in mapa.values():
        resultado["errores"].append(
            "No se encontró la columna de título. Debe existir una "
            "cabecera llamada 'titulo' (o 'nombre')."
        )
        return resultado

    resultado["total_filas"] = len(filas)

    # ------------------------------------------------------------------------
    # PASO 2. Procesar cada fila.
    # ------------------------------------------------------------------------

    for numero_fila, fila in enumerate(filas, start=2):

        try:

            datos = fila_a_documento(fila, mapa)

            titulo = datos.get("titulo_original", "")

            if not titulo:

                resultado["con_error"].append({
                    "fila": numero_fila,
                    "motivo": "La fila no tiene título.",
                })

                continue

            codigo_normalizado = normalizar_codigo_biblioteca(
                datos.get("codigo_biblioteca_original")
            )

            # ----------------------------------------------------------------
            # a. Duplicado por código de biblioteca.
            # ----------------------------------------------------------------

            id_existente = _buscar_por_codigo(codigo_normalizado)

            if id_existente:

                resultado["duplicadas"].append({
                    "fila": numero_fila,
                    "id_documento": id_existente,
                    "titulo": titulo,
                    "motivo": "El código de biblioteca ya existe.",
                })

                continue

            # ----------------------------------------------------------------
            # b. Mismo trabajo registrado sin código: se completa.
            # ----------------------------------------------------------------

            id_existente = _buscar_por_titulo_autor(
                titulo,
                datos.get("autor_original"),
            )

            if id_existente:

                completados = _completar_documento(id_existente, datos)

                if completados:

                    resultado["completadas"].append({
                        "fila": numero_fila,
                        "id_documento": id_existente,
                        "titulo": titulo,
                        "campos": completados,
                    })

                else:

                    resultado["duplicadas"].append({
                        "fila": numero_fila,
                        "id_documento": id_existente,
                        "titulo": titulo,
                        "motivo": "El trabajo ya estaba completo.",
                    })

                continue

            # ----------------------------------------------------------------
            # c. Registro nuevo e incompleto.
            # ----------------------------------------------------------------

            datos["estado_completitud"] = "INCOMPLETO"

            id_documento, errores = guardar_documento(
                datos,
                id_documento=None,
                origen_registro="EXCEL",
            )

            if errores:

                resultado["con_error"].append({
                    "fila": numero_fila,
                    "motivo": " ".join(errores),
                })

                continue

            resultado["importadas"].append({
                "fila": numero_fila,
                "id_documento": id_documento,
                "titulo": titulo,
            })

        except Exception as error:

            resultado["con_error"].append({
                "fila": numero_fila,
                "motivo": f"{type(error).__name__}: {error}",
            })

    resultado["exito"] = True

    # ------------------------------------------------------------------------
    # PASO 3. Registrar la importación.
    # ------------------------------------------------------------------------

    resultado["id_importacion"] = _registrar_importacion(
        id_usuario,
        nombre_archivo or ruta.name,
        resultado,
    )

    return resultado


def _registrar_importacion(id_usuario, nombre_archivo, resultado):
    """
    Guarda el resultado de la importación en la base de datos.

    ENTRADA:
        id_usuario: usuario que importó.
        nombre_archivo: nombre del archivo Excel.
        resultado: diccionario devuelto por importar_excel().

    SALIDA:
        id_importacion.

    USO:
        Permite auditar de dónde provino cada documento y qué filas
        fallaron, dato útil para el capítulo de metodología.
    """

    import json

    detalle = {
        "importadas": resultado["importadas"],
        "duplicadas": resultado["duplicadas"],
        "completadas": resultado["completadas"],
        "con_error": resultado["con_error"],
        "columnas_ignoradas": resultado["columnas_ignoradas"],
    }

    with conexion_bd() as conexion:

        with conexion.cursor() as cursor:

            cursor.execute(
                """
                INSERT INTO importaciones_excel
                (
                    id_usuario,
                    nombre_archivo,
                    total_filas,
                    filas_importadas,
                    filas_duplicadas,
                    filas_completadas,
                    filas_con_error,
                    detalle_resultado
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id_importacion
                """,
                (
                    id_usuario,
                    nombre_archivo,
                    resultado["total_filas"],
                    len(resultado["importadas"]),
                    len(resultado["duplicadas"]),
                    len(resultado["completadas"]),
                    len(resultado["con_error"]),
                    json.dumps(detalle, ensure_ascii=False, default=str),
                ),
            )

            return cursor.fetchone()[0]
