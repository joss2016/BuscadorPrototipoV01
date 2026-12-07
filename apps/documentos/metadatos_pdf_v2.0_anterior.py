
"""
MÓDULO: metadatos_pdf.py
VERSIÓN: 2.0
PROYECTO: tesis_busquedav01

DESCRIPCIÓN:
    Identifica y extrae metadatos bibliográficos de la carátula
    de trabajos de grado de la Carrera de Informática de la UMSA.

    Se prioriza la primera página del PDF, porque corresponde
    a la carátula del documento.

    Los datos extraídos se conservan en su forma original y,
    cuando corresponde, también en una forma normalizada.

    Los campos dudosos o no identificados se señalan para
    revisión manual. El módulo no inventa información.

DEPENDENCIAS:
    - re: biblioteca estándar de Python para expresiones regulares.
    - unicodedata: biblioteca estándar para normalizar caracteres.
    - pathlib: biblioteca estándar para manejar rutas.
    - apps.documentos.extraccion_pdf: módulo propio del proyecto.

HISTORIAL:
    Versión 1.0: primera identificación heurística de metadatos.
    Versión 2.0: extracción orientada a la estructura de carátulas
                 de trabajos de grado de la UMSA.

FECHA:
    22/11/2026
"""

# ============================================================
# 1. IMPORTACIÓN DE BIBLIOTECAS Y MÓDULOS
# ============================================================

import re
import unicodedata

from pathlib import Path

from apps.documentos.extraccion_pdf import extraer_texto_pdf


# ============================================================
# 2. CONSTANTES DEL MÓDULO
# ============================================================

# Etiquetas que indican el inicio de información académica
# y que no deben confundirse con parte del título.

EXPRESIONES_EXCLUIDAS = [
    "UNIVERSIDAD MAYOR DE SAN ANDRES",
    "UNIVERSIDAD MAYOR DE SAN ANDRÉS",
    "FACULTAD DE CIENCIAS PURAS Y NATURALES",
    "CARRERA DE INFORMATICA",
    "CARRERA DE INFORMÁTICA",
    "INFORMATICA",
    "INFORMÁTICA",
    "TESIS DE GRADO",
    "PROYECTO DE GRADO",
    "TRABAJO DIRIGIDO",
    "PARA OPTAR",
    "PARA OBTENER",
    "PARA LA OBTENCION",
    "PARA LA OBTENCIÓN",
    "POSTULANTE",
    "AUTOR",
    "AUTORA",
    "POR:",
    "TUTOR",
    "TUTORA",
    "ASESOR",
    "ASESORA",
    "REVISOR",
    "REVISORA",
    "LA PAZ",
    "BOLIVIA"
]


# Etiquetas que pueden identificar a la persona autora.

ETIQUETAS_AUTOR = [
    "AUTOR",
    "AUTORA",
    "POSTULANTE",
    "POR"
]


# Etiquetas que pueden identificar al tutor.

ETIQUETAS_TUTOR = [
    "TUTOR",
    "TUTORA",
    "TUTOR METODOLOGICO",
    "TUTOR METODOLÓGICO"
]


# Etiquetas que pueden identificar a asesores y revisores.

ETIQUETAS_ASESOR = [
    "ASESOR",
    "ASESORA",
    "ASESOR ADJUNTO",
    "ASESORA ADJUNTA"
]

ETIQUETAS_REVISOR = [
    "REVISOR",
    "REVISORA"
]


# Expresiones que indican el inicio de la finalidad académica.

PATRONES_FINALIDAD = [
    r"\bPARA\s+OPTAR\b",
    r"\bPARA\s+OBTENER\b",
    r"\bPARA\s+LA\s+OBTENCION\b",
    r"\bPARA\s+LA\s+OBTENCIÓN\b",
    r"\bCONFERIR\s+EL\s+TITULO\b",
    r"\bCONFERIR\s+EL\s+TÍTULO\b"
]


# Expresiones que identifican el tipo de trabajo.

PATRONES_TIPO_TRABAJO = [
    (r"\bTESIS\s+DE\s+GRADO\b", "TESIS DE GRADO"),
    (r"\bPROYECTO\s+DE\s+GRADO\b", "PROYECTO DE GRADO"),
    (r"\bTRABAJO\s+DIRIGIDO\b", "TRABAJO DIRIGIDO"),
    (r"\bTRABAJO\s+DE\s+GRADO\b", "TRABAJO DE GRADO"),
    (r"\bTESIS\s+DE\s+MAESTRIA\b", "TESIS DE MAESTRÍA"),
    (r"\bTESIS\s+DE\s+MAESTRÍA\b", "TESIS DE MAESTRÍA")
]


# ============================================================
# 3. FUNCIONES DE LIMPIEZA Y NORMALIZACIÓN
# ============================================================

def limpiar_linea(texto):
    """
    La función limpiar_linea elimina espacios innecesarios
    al inicio y al final de una línea y reemplaza los espacios
    consecutivos por un solo espacio.

    ENTRADA:
        texto: cadena de caracteres que contiene una línea.

    SALIDA:
        Cadena de caracteres limpia.

    EJEMPLO:
        Entrada: "   Motor   de búsqueda   "
        Salida:  "Motor de búsqueda"
    """

    if not texto:
        return ""

    return re.sub(r"\s+", " ", str(texto)).strip()


def normalizar_para_comparacion(texto):
    """
    La función normalizar_para_comparacion prepara un texto
    para realizar comparaciones sin distinguir mayúsculas,
    minúsculas ni tildes.

    También elimina comillas exteriores y normaliza espacios.

    IMPORTANTE:
        Esta función no reemplaza al texto original.
        Su resultado se utiliza para comparar e identificar
        información.

    ENTRADA:
        texto: cadena de caracteres original.

    SALIDA:
        Cadena normalizada en mayúsculas y sin tildes.

    EJEMPLO:
        Entrada: "Título de Búsqueda TF-IDF"
        Salida:  "TITULO DE BUSQUEDA TF-IDF"
    """

    if not texto:
        return ""

    texto = limpiar_linea(texto)

    # Elimina las comillas únicamente de los extremos.
    texto = texto.strip(" \"'“”‘’")

    # Descompone los caracteres para separar las tildes.
    texto = unicodedata.normalize("NFD", texto)

    # Elimina los caracteres que representan marcas diacríticas.
    texto = "".join(
        caracter
        for caracter in texto
        if unicodedata.category(caracter) != "Mn"
    )

    return texto.upper()


def normalizar_titulo(texto):
    """
    La función normalizar_titulo prepara un título para su
    almacenamiento y posterior búsqueda.

    Convierte el texto a minúsculas, elimina las tildes,
    quita las comillas exteriores y normaliza los espacios.

    Conserva signos técnicos importantes como guiones,
    puntos, números y siglas.

    ENTRADA:
        texto: título original extraído del PDF.

    SALIDA:
        Título normalizado en minúsculas.

    EJEMPLO:
        Entrada: "“BÚSQUEDA CON TF-IDF Y BM25”"
        Salida:  "busqueda con tf-idf y bm25"
    """

    if not texto:
        return ""

    texto = limpiar_linea(texto)
    texto = texto.strip(" \"'“”‘’")

    texto = unicodedata.normalize("NFD", texto)

    texto = "".join(
        caracter
        for caracter in texto
        if unicodedata.category(caracter) != "Mn"
    )

    texto = texto.lower()

    return re.sub(r"\s+", " ", texto).strip()



def limpiar_nombre_persona(texto):
    """
    La función limpiar_nombre_persona elimina espacios y
    puntuación sobrante de un nombre de persona.

    Conserva temporalmente las designaciones académicas
    (Ph.D., M.Sc., Lic., Ing., etc.), porque otras funciones
    necesitan identificarlas y separarlas del nombre.

    ENTRADA:
        texto: nombre extraído de la carátula.

    SALIDA:
        Nombre limpio, conservando la designación académica
        cuando exista.
    """

    if not texto:
        return ""

    texto = limpiar_linea(texto)

    # Elimina únicamente el prefijo UNIV., si aparece.
    texto = re.sub(
        r"^UNIV\.?\s+",
        "",
        texto,
        flags=re.IGNORECASE
    )

    # Elimina puntuación sobrante de los extremos.
    texto = texto.strip(" :;,.–-")

    return texto



def obtener_lineas(texto):
    """
    La función obtener_lineas divide el texto de la carátula
    en líneas individuales y elimina las líneas vacías.

    ENTRADA:
        texto: texto completo de la primera página del PDF.

    SALIDA:
        Lista de líneas limpias, manteniendo su orden original.
    """

    if not texto:
        return []

    lineas = []

    for linea in texto.splitlines():

        linea_limpia = limpiar_linea(linea)

        if linea_limpia:
            lineas.append(linea_limpia)

    return lineas


# ============================================================
# 4. FUNCIONES AUXILIARES PARA IDENTIFICAR ETIQUETAS
# ============================================================

def buscar_etiqueta(linea, etiquetas):
    """
    La función buscar_etiqueta comprueba si una línea comienza
    con alguna de las etiquetas proporcionadas.

    ENTRADA:
        linea: línea de texto que se desea analizar.
        etiquetas: lista de etiquetas que se desean reconocer.

    SALIDA:
        Devuelve la etiqueta encontrada o None si no encuentra
        ninguna.

    EJEMPLO:
        Línea: "TUTOR: Ph.D. JUAN PEREZ"
        Etiquetas: ["TUTOR", "TUTORA"]
        Resultado: "TUTOR"
    """

    linea_normalizada = normalizar_para_comparacion(linea)

    for etiqueta in etiquetas:

        etiqueta_normalizada = normalizar_para_comparacion(etiqueta)

        patron = r"^" + re.escape(etiqueta_normalizada) + r"\b"

        if re.search(patron, linea_normalizada):
            return etiqueta

    return None


def extraer_dato_etiquetado(lineas, etiquetas):
    """
    La función extraer_dato_etiquetado identifica un dato
    asociado a una etiqueta, como AUTOR, POSTULANTE o TUTOR.

    Puede encontrar el dato en la misma línea de la etiqueta
    o en la línea inmediatamente posterior.

    ENTRADA:
        lineas: lista de líneas de la carátula.
        etiquetas: lista de etiquetas que se desean buscar.

    SALIDA:
        Diccionario con:
            valor: contenido identificado.
            evidencia: línea o líneas utilizadas.
            etiqueta: etiqueta que permitió identificarlo.

        Si no encuentra el dato, devuelve valores vacíos.
    """

    resultado = {
        "valor": "",
        "evidencia": "",
        "etiqueta": ""
    }

    for indice, linea in enumerate(lineas):

        etiqueta = buscar_etiqueta(linea, etiquetas)

        if not etiqueta:
            continue

        etiqueta_normalizada = normalizar_para_comparacion(etiqueta)

        linea_normalizada = normalizar_para_comparacion(linea)

        # Localiza el texto que aparece después de la etiqueta.
        posicion = linea_normalizada.find(etiqueta_normalizada)

        contenido = linea[posicion + len(etiqueta):]

        contenido = contenido.lstrip(" :.-")

        # Si la etiqueta está sola, revisa la siguiente línea.
        if not contenido and indice + 1 < len(lineas):

            siguiente = lineas[indice + 1]

            # No toma otra etiqueta como si fuera un nombre.
            if not buscar_etiqueta(
                siguiente,
                ETIQUETAS_AUTOR
                + ETIQUETAS_TUTOR
                + ETIQUETAS_ASESOR
                + ETIQUETAS_REVISOR
            ):
                contenido = siguiente

        contenido = limpiar_nombre_persona(contenido)

        if contenido:

            resultado = {
                "valor": contenido,
                "evidencia": linea,
                "etiqueta": etiqueta
            }

            return resultado

    return resultado


# ============================================================
# 5. IDENTIFICACIÓN DEL TIPO DE TRABAJO
# ============================================================

def identificar_tipo_trabajo(texto):
    """
    La función identificar_tipo_trabajo reconoce la
    denominación del trabajo académico en el texto de
    la carátula.

    ENTRADA:
        texto: texto de la primera página del PDF.

    SALIDA:
        Diccionario con el tipo identificado, su evidencia
        y un nivel de confianza.

        Si no identifica el tipo, devuelve un valor vacío.
    """

    texto_normalizado = normalizar_para_comparacion(texto)

    for patron, denominacion in PATRONES_TIPO_TRABAJO:

        patron_normalizado = normalizar_para_comparacion(patron)

        if re.search(patron_normalizado, texto_normalizado):

            return crear_campo(
                valor=denominacion,
                evidencia=denominacion,
                confianza=0.95,
                metodo="Coincidencia con denominación académica"
            )

    return crear_campo(
        valor="",
        evidencia="",
        confianza=0.0,
        metodo="No identificado"
    )


# ============================================================
# 6. IDENTIFICACIÓN DEL NIVEL ACADÉMICO
# ============================================================

def identificar_nivel_academico(texto):
    """
    La función identificar_nivel_academico determina si el
    trabajo corresponde a PREGRADO o POSTGRADO.

    Utiliza principalmente las expresiones de finalidad
    académica de la carátula.

    ENTRADA:
        texto: texto de la primera página del PDF.

    SALIDA:
        Diccionario con el nivel académico identificado,
        evidencia, confianza y método.

        Si no existen indicios suficientes, devuelve vacío.
    """

    texto_normalizado = normalizar_para_comparacion(texto)

    # Indicadores de pregrado.
    indicadores_pregrado = [
        "LICENCIATURA",
        "LICENCIADO",
        "LICENCIADA",
        "LICENCIATURA EN INFORMATICA"
    ]

    # Indicadores de postgrado.
    indicadores_postgrado = [
        "MAESTRIA",
        "MASTER",
        "DOCTORADO",
        "DOCTOR",
        "DOCTORA",
        "ESPECIALIDAD",
        "DIPLOMADO",
        "POSTGRADO"
    ]

    for indicador in indicadores_postgrado:

        if indicador in texto_normalizado:

            return crear_campo(
                valor="POSTGRADO",
                evidencia=indicador,
                confianza=0.95,
                metodo="Identificación por finalidad académica"
            )

    for indicador in indicadores_pregrado:

        if indicador in texto_normalizado:

            return crear_campo(
                valor="PREGRADO",
                evidencia=indicador,
                confianza=0.95,
                metodo="Identificación por finalidad académica"
            )

    return crear_campo(
        valor="",
        evidencia="",
        confianza=0.0,
        metodo="No identificado"
    )


# ============================================================
# 7. IDENTIFICACIÓN DE AUTOR, TUTOR, ASESOR Y REVISOR
# ============================================================

def identificar_autor(lineas):
    """
    La función identificar_autor busca el nombre de la persona
    autora mediante etiquetas como AUTOR, AUTORA, POR y
    POSTULANTE.

    ENTRADA:
        lineas: lista de líneas de la carátula.

    SALIDA:
        Diccionario con el nombre identificado, evidencia,
        etiqueta y confianza.
    """

    resultado = extraer_dato_etiquetado(
        lineas,
        ETIQUETAS_AUTOR
    )

    confianza = 0.95 if resultado["valor"] else 0.0

    return crear_campo(
        valor=resultado["valor"],
        evidencia=resultado["evidencia"],
        confianza=confianza,
        metodo="Identificación mediante etiqueta de autor",
        etiqueta=resultado["etiqueta"]
    )


def identificar_tutor(lineas):
    """
    La función identificar_tutor identifica el nombre del tutor
    y conserva su designación académica original.

    Ejemplos:
        Ph.D. JUAN PEREZ
        M.Sc. MARIA LOPEZ
        Lic. CARLOS GARCIA

    ENTRADA:
        lineas: lista de líneas de la carátula.

    SALIDA:
        Diccionario con:
            valor: nombre del tutor.
            designacion_original: título o grado académico.
            evidencia: texto original identificado.
            confianza: nivel de confianza.
    """

    resultado = extraer_dato_etiquetado(
        lineas,
        ETIQUETAS_TUTOR
    )

    texto_original = resultado["valor"]

    designacion = ""

    # Detecta designaciones académicas antes del nombre.
    patron_designacion = (
        r"^(Ph\.?\s*D\.?|M\.?\s*Sc\.?|"
        r"Lic\.?|Ing\.?|Dr\.?|Dra\.?)\s+"
    )

    coincidencia = re.match(
        patron_designacion,
        texto_original,
        flags=re.IGNORECASE
    )

    if coincidencia:

        designacion = coincidencia.group(1)

        nombre = texto_original[coincidencia.end():].strip()

    else:

        nombre = texto_original

    return {
        "valor": nombre,
        "designacion_original": designacion,
        "evidencia": resultado["evidencia"],
        "etiqueta": resultado["etiqueta"],
        "confianza": 0.95 if nombre else 0.0,
        "metodo": "Identificación mediante etiqueta de tutor"
    }


def identificar_persona_opcional(lineas, etiquetas, rol):
    """
    La función identificar_persona_opcional identifica personas
    asociadas a roles opcionales, como asesor o revisor.

    ENTRADA:
        lineas: lista de líneas de la carátula.
        etiquetas: etiquetas correspondientes al rol.
        rol: nombre del rol que se está identificando.

    SALIDA:
        Diccionario con el nombre, evidencia, rol y confianza.

        La ausencia de asesor o revisor no constituye un error.
    """

    resultado = extraer_dato_etiquetado(
        lineas,
        etiquetas
    )

    return crear_campo(
        valor=resultado["valor"],
        evidencia=resultado["evidencia"],
        confianza=0.90 if resultado["valor"] else 0.0,
        metodo="Identificación mediante etiqueta de " + rol,
        etiqueta=resultado["etiqueta"]
    )


# ============================================================
# 8. IDENTIFICACIÓN DE FINALIDAD ACADÉMICA
# ============================================================

def identificar_finalidad_academica(lineas):
    """
    La función identificar_finalidad_academica extrae el texto
    que explica para qué grado o título se presenta el trabajo.

    Ejemplo:
        PARA OPTAR AL TÍTULO DE LICENCIATURA EN INFORMÁTICA

    Este texto se mantiene separado del título del trabajo.

    ENTRADA:
        lineas: lista de líneas de la carátula.

    SALIDA:
        Diccionario con el texto original, evidencia y confianza.
    """

    for indice, linea in enumerate(lineas):

        linea_normalizada = normalizar_para_comparacion(linea)

        if any(
            re.search(patron, linea_normalizada)
            for patron in PATRONES_FINALIDAD
        ):

            bloque = []

            # La finalidad académica puede ocupar varias líneas.
            for siguiente in lineas[indice:]:

                # Se detiene cuando encuentra una etiqueta
                # de persona o una ubicación.
                if buscar_etiqueta(
                    siguiente,
                    ETIQUETAS_AUTOR
                    + ETIQUETAS_TUTOR
                    + ETIQUETAS_ASESOR
                    + ETIQUETAS_REVISOR
                ):
                    break

                if re.search(
                    r"\bLA\s+PAZ\b|\bBOLIVIA\b",
                    normalizar_para_comparacion(siguiente)
                ):
                    break

                bloque.append(siguiente)

            valor = limpiar_linea(" ".join(bloque))

            return crear_campo(
                valor=valor,
                evidencia=linea,
                confianza=0.90,
                metodo="Identificación de finalidad académica"
            )

    return crear_campo(
        valor="",
        evidencia="",
        confianza=0.0,
        metodo="No identificado"
    )


# ============================================================
# 9. IDENTIFICACIÓN DEL TÍTULO
# ============================================================

def es_linea_de_titulo(linea):
    """
    La función es_linea_de_titulo comprueba si una línea puede
    formar parte de un título académico.

    Descarta líneas institucionales, etiquetas de personas,
    denominaciones del tipo de trabajo y datos de ubicación.

    ENTRADA:
        linea: línea de texto de la carátula.

    SALIDA:
        True si la línea puede formar parte del título.
        False si corresponde a otro elemento conocido.
    """

    normalizada = normalizar_para_comparacion(linea)

    if len(normalizada) < 3:
        return False

    # Descarta líneas que son únicamente etiquetas o encabezados.
    for expresion in EXPRESIONES_EXCLUIDAS:

        expresion_normalizada = normalizar_para_comparacion(
            expresion
        )

        if normalizada == expresion_normalizada:
            return False

    # Descarta líneas que comienzan con etiquetas de persona.
    if buscar_etiqueta(
        linea,
        ETIQUETAS_AUTOR
        + ETIQUETAS_TUTOR
        + ETIQUETAS_ASESOR
        + ETIQUETAS_REVISOR
    ):
        return False

    # Descarta líneas que contienen la finalidad académica.
    for patron in PATRONES_FINALIDAD:

        if re.search(patron, normalizada):
            return False

    # Descarta líneas que parecen contener ubicación y año.
    if re.search(
        r"\bLA\s+PAZ\b.*\b(?:19|20)\d{2}\b",
        normalizada
    ):
        return False

    return True


def identificar_titulo(lineas):
    """
    La función identificar_titulo intenta recuperar el título
    completo de la carátula, incluso cuando ocupa varias líneas.

    PROCEDIMIENTO:
        1. Busca la denominación del tipo de trabajo.
        2. Comienza a revisar las líneas posteriores.
        3. Acumula líneas que pueden formar parte del título.
        4. Se detiene al encontrar la finalidad académica,
           autor, tutor, asesor, revisor o ubicación.
        5. Como alternativa, busca un título entre comillas.

    ENTRADA:
        lineas: lista de líneas de la primera página del PDF.

    SALIDA:
        Diccionario con el título original, evidencia,
        confianza y método de identificación.

    IMPORTANTE:
        La extracción es heurística. El resultado debe
        verificarse visualmente antes de aprobar el registro.
    """

    indice_tipo = -1

    # Busca la posición de la denominación del trabajo.
    for indice, linea in enumerate(lineas):

        tipo = identificar_tipo_trabajo(linea)

        if tipo["valor"]:

            indice_tipo = indice
            break

    # --------------------------------------------------------
    # MÉTODO 1: TÍTULO POSTERIOR AL TIPO DE TRABAJO
    # --------------------------------------------------------

    if indice_tipo >= 0:

        lineas_titulo = []

        for linea in lineas[indice_tipo + 1:]:

            normalizada = normalizar_para_comparacion(linea)

            # Detiene la captura cuando comienza la finalidad.
            es_finalidad = any(
                re.search(patron, normalizada)
                for patron in PATRONES_FINALIDAD
            )

            if es_finalidad:
                break

            # Detiene la captura al encontrar una persona.
            if buscar_etiqueta(
                linea,
                ETIQUETAS_AUTOR
                + ETIQUETAS_TUTOR
                + ETIQUETAS_ASESOR
                + ETIQUETAS_REVISOR
            ):
                break

            # Detiene la captura ante una ubicación.
            if re.search(
                r"\bLA\s+PAZ\b|\bBOLIVIA\b",
                normalizada
            ):
                break

            # Descarta encabezados institucionales.
            if not es_linea_de_titulo(linea):
                continue

            lineas_titulo.append(linea)

        titulo = limpiar_linea(" ".join(lineas_titulo))

        if titulo:

            # Conserva el texto original, incluyendo comillas
            # si aparecen en el bloque completo.
            return crear_campo(
                valor=titulo,
                evidencia=" | ".join(lineas_titulo),
                confianza=0.85,
                metodo="Bloque de título posterior al tipo de trabajo"
            )

    # --------------------------------------------------------
    # MÉTODO 2: TÍTULO ENTRE COMILLAS EN LA CARÁTULA
    # --------------------------------------------------------

    texto_carátula = "\n".join(lineas)

    patrones_comillas = [
        r"“([^”]{10,})”",
        r'"([^"]{10,})"',
        r"«([^»]{10,})»"
    ]

    for patron in patrones_comillas:

        coincidencia = re.search(
            patron,
            texto_carátula,
            flags=re.DOTALL
        )

        if coincidencia:

            titulo = limpiar_linea(coincidencia.group(1))

            return crear_campo(
                valor=titulo,
                evidencia=coincidencia.group(0),
                confianza=0.75,
                metodo="Identificación de título entre comillas"
            )

    return crear_campo(
        valor="",
        evidencia="",
        confianza=0.0,
        metodo="No identificado"
    )


# ============================================================
# 10. IDENTIFICACIÓN DEL AÑO DE PUBLICACIÓN
# ============================================================

def identificar_anio(lineas):
    """
    La función identificar_anio identifica el año de publicación
    dando prioridad a la parte inferior de la carátula.

    Reconoce años entre 1900 y 2100.

    También contempla el caso en que una línea contiene
    'LA PAZ - 2026', interpretando el año y registrando una
    observación sobre la ausencia del país.

    ENTRADA:
        lineas: lista de líneas de la carátula.

    SALIDA:
        Diccionario con el año, evidencia, confianza y método.
    """

    # Se revisa prioritariamente la parte inferior de la carátula.
    lineas_inferiores = lineas[-12:]

    # Se revisa desde la última línea hacia arriba.
    for linea in reversed(lineas_inferiores):

        normalizada = normalizar_para_comparacion(linea)

        coincidencia = re.search(
            r"\b((?:19|20)\d{2})\b",
            normalizada
        )

        if coincidencia:

            anio = int(coincidencia.group(1))

            if 1900 <= anio <= 2100:

                return crear_campo(
                    valor=anio,
                    evidencia=linea,
                    confianza=0.90,
                    metodo="Año identificado en la parte inferior de la carátula"
                )

    return crear_campo(
        valor=None,
        evidencia="",
        confianza=0.0,
        metodo="No identificado"
    )


# ============================================================
# 11. IDENTIFICACIÓN DE UBICACIÓN
# ============================================================

def identificar_ubicacion(lineas):
    """
    La función identificar_ubicacion identifica referencias
    geográficas de la carátula, especialmente LA PAZ y BOLIVIA.

    También detecta el caso en el que el año aparece en lugar
    de la palabra BOLIVIA.

    ENTRADA:
        lineas: lista de líneas de la carátula.

    SALIDA:
        Diccionario con ubicación, evidencia, confianza
        y observaciones.
    """

    for linea in reversed(lineas):

        normalizada = normalizar_para_comparacion(linea)

        if "LA PAZ" in normalizada:

            if "BOLIVIA" in normalizada:

                return crear_campo(
                    valor="LA PAZ - BOLIVIA",
                    evidencia=linea,
                    confianza=0.95,
                    metodo="Identificación de ciudad y país"
                )

            if re.search(r"\b(?:19|20)\d{2}\b", normalizada):

                return crear_campo(
                    valor="LA PAZ",
                    evidencia=linea,
                    confianza=0.80,
                    metodo="Identificación de ciudad; año presente en la misma línea",
                    observaciones=[
                        "La línea contiene LA PAZ y un año, pero no identifica BOLIVIA."
                    ]
                )

            return crear_campo(
                valor="LA PAZ",
                evidencia=linea,
                confianza=0.80,
                metodo="Identificación de ciudad"
            )

    return crear_campo(
        valor="",
        evidencia="",
        confianza=0.0,
        metodo="No identificado"
    )


# ============================================================
# 12. FUNCIÓN AUXILIAR PARA ESTRUCTURAR LOS RESULTADOS
# ============================================================

def crear_campo(
    valor,
    evidencia="",
    confianza=0.0,
    metodo="",
    etiqueta="",
    observaciones=None
):
    """
    La función crear_campo construye una estructura uniforme
    para almacenar el resultado de cada campo identificado.

    ENTRADA:
        valor: dato extraído.
        evidencia: texto original que respalda el dato.
        confianza: estimación de confianza entre 0 y 1.
        metodo: procedimiento utilizado para identificarlo.
        etiqueta: etiqueta que permitió encontrarlo.
        observaciones: lista opcional de observaciones.

    SALIDA:
        Diccionario estructurado con los datos anteriores.
    """

    return {
        "valor": valor,
        "evidencia": evidencia,
        "confianza": confianza,
        "metodo": metodo,
        "etiqueta": etiqueta,
        "observaciones": observaciones or []
    }


# ============================================================
# 13. FUNCIÓN PRINCIPAL DE IDENTIFICACIÓN DE METADATOS
# ============================================================

def identificar_metadatos(ruta_pdf, resultado_extraccion=None):
    """
    La función identificar_metadatos coordina la identificación
    de los metadatos bibliográficos de un trabajo de grado.

    Utiliza la primera página del PDF como fuente principal
    para identificar la información de la carátula.

    ENTRADA:
        ruta_pdf:
            Ruta del archivo PDF que se desea analizar.

        resultado_extraccion:
            Resultado opcional de extraer_texto_pdf().
            Si no se proporciona, esta función realiza
            la extracción del PDF.

    SALIDA:
        Diccionario que contiene:

            exito:
                Indica si fue posible procesar la información.

            metadatos:
                Datos identificados de la carátula.

            confianza:
                Nivel de confianza de cada campo.

            evidencia:
                Texto original que respalda cada identificación.

            metodo:
                Procedimiento utilizado para cada campo.

            campos_pendientes:
                Campos obligatorios que no pudieron identificarse
                con suficiente confianza.

            requiere_revision_manual:
                Indica si el documento necesita revisión humana.

            observaciones:
                Advertencias detectadas durante el proceso.
    """

    ruta = Path(ruta_pdf)

    # --------------------------------------------------------
    # PASO 1. OBTENER EL RESULTADO DE EXTRACCIÓN
    # --------------------------------------------------------

    if resultado_extraccion is None:

        resultado_extraccion = extraer_texto_pdf(str(ruta))

    if not resultado_extraccion or not resultado_extraccion.get("exito"):

        return {
            "exito": False,
            "estado": "ERROR_EXTRACCION",
            "nombre_archivo": ruta.name,
            "ruta_archivo": str(ruta),
            "metadatos": {},
            "confianza": {},
            "evidencia": {},
            "metodo": {},
            "campos_pendientes": [],
            "requiere_revision_manual": True,
            "observaciones": [
                "No fue posible obtener el texto del PDF."
            ]
        }

    # --------------------------------------------------------
    # PASO 2. OBTENER EL TEXTO DE LA PRIMERA PÁGINA
    # --------------------------------------------------------

    paginas = resultado_extraccion.get(
        "paginas_extraidas",
        []
    )

    texto_portada = ""

    for pagina in paginas:

        if pagina.get("numero_pagina") == 1:

            texto_portada = pagina.get("texto", "")
            break

    # No se busca el título en páginas posteriores.
    # La ausencia de texto en la portada requiere revisión.
    if not texto_portada.strip():

        return {
            "exito": False,
            "estado": "PORTADA_SIN_TEXTO",
            "nombre_archivo": ruta.name,
            "ruta_archivo": str(ruta),
            "metadatos": {},
            "confianza": {},
            "evidencia": {},
            "metodo": {},
            "campos_pendientes": [
                "titulo_original",
                "autor",
                "tipo_trabajo",
                "anio_publicacion"
            ],
            "requiere_revision_manual": True,
            "observaciones": [
                "La primera página no contiene texto extraíble.",
                "Se requiere verificar si la carátula está escaneada o incompleta.",
                "No se buscará automáticamente el título en otras páginas."
            ]
        }

    lineas = obtener_lineas(texto_portada)

    observaciones_generales = []

    # --------------------------------------------------------
    # PASO 3. IDENTIFICAR LOS CAMPOS DE LA CARÁTULA
    # --------------------------------------------------------

    campo_titulo = identificar_titulo(lineas)

    campo_tipo = identificar_tipo_trabajo(texto_portada)

    campo_nivel = identificar_nivel_academico(texto_portada)

    campo_autor = identificar_autor(lineas)

    campo_tutor = identificar_tutor(lineas)

    campo_asesor = identificar_persona_opcional(
        lineas,
        ETIQUETAS_ASESOR,
        "asesor"
    )

    campo_revisor = identificar_persona_opcional(
        lineas,
        ETIQUETAS_REVISOR,
        "revisor"
    )

    campo_finalidad = identificar_finalidad_academica(lineas)

    campo_anio = identificar_anio(lineas)

    campo_ubicacion = identificar_ubicacion(lineas)

    # --------------------------------------------------------
    # PASO 4. CONSTRUIR EL DICCIONARIO DE METADATOS
    # --------------------------------------------------------

    metadatos = {

        # Título original y normalizado.
        "titulo_original": campo_titulo["valor"],

        "titulo_normalizado": normalizar_titulo(
            campo_titulo["valor"]
        ),

        # Tipo de trabajo.
        "tipo_trabajo_original": campo_tipo["valor"],

        "tipo_trabajo_normalizado": normalizar_para_comparacion(
            campo_tipo["valor"]
        ),

        # Nivel académico.
        "nivel_academico": campo_nivel["valor"],

        # Autor.
        "autor_original": campo_autor["valor"],

        "autor_normalizado": normalizar_titulo(
            campo_autor["valor"]
        ),

        # Tutor.
        "tutor_original": campo_tutor["valor"],

        "tutor_normalizado": normalizar_titulo(
            campo_tutor["valor"]
        ),

        "tutor_designacion_original": campo_tutor[
            "designacion_original"
        ],

        # Asesor y revisor opcionales.
        "asesor_original": campo_asesor["valor"],

        "asesor_normalizado": normalizar_titulo(
            campo_asesor["valor"]
        ),

        "revisor_original": campo_revisor["valor"],

        "revisor_normalizado": normalizar_titulo(
            campo_revisor["valor"]
        ),

        # Finalidad académica.
        "finalidad_academica_original": campo_finalidad["valor"],

        # Año y ubicación.
        "anio_publicacion": campo_anio["valor"],

        "ubicacion_original": campo_ubicacion["valor"]
    }

    # --------------------------------------------------------
    # PASO 5. CONSTRUIR LOS DICCIONARIOS DE CONTROL
    # --------------------------------------------------------

    campos = {

        "titulo": campo_titulo,

        "tipo_trabajo": campo_tipo,

        "nivel_academico": campo_nivel,

        "autor": campo_autor,

        "tutor": campo_tutor,

        "asesor": campo_asesor,

        "revisor": campo_revisor,

        "finalidad_academica": campo_finalidad,

        "anio_publicacion": campo_anio,

        "ubicacion": campo_ubicacion
    }

    confianza = {
        nombre: campo["confianza"]
        for nombre, campo in campos.items()
    }

    evidencia = {
        nombre: campo["evidencia"]
        for nombre, campo in campos.items()
    }

    metodo = {
        nombre: campo["metodo"]
        for nombre, campo in campos.items()
    }

    # --------------------------------------------------------
    # PASO 6. IDENTIFICAR CAMPOS PENDIENTES
    # --------------------------------------------------------

    campos_obligatorios = [
        "titulo",
        "tipo_trabajo",
        "autor",
        "tutor",
        "anio_publicacion"
    ]

    campos_pendientes = []

    for nombre in campos_obligatorios:

        if not campos[nombre]["valor"]:

            campos_pendientes.append(nombre)

    # El nivel académico es importante, pero puede requerir
    # revisión si la carátula no declara la finalidad.
    if not campo_nivel["valor"]:

        campos_pendientes.append("nivel_academico")

    # --------------------------------------------------------
    # PASO 7. RECOPILAR OBSERVACIONES
    # --------------------------------------------------------

    for nombre, campo in campos.items():

        for observacion in campo.get("observaciones", []):

            observaciones_generales.append(
                nombre + ": " + observacion
            )

    if not campo_titulo["valor"]:

        observaciones_generales.append(
            "No se pudo identificar el título completo en la carátula."
        )

    if campo_titulo["valor"] and campo_titulo["confianza"] < 0.80:

        observaciones_generales.append(
            "El título fue identificado mediante un método alternativo; verificarlo."
        )

    if not campo_finalidad["valor"]:

        observaciones_generales.append(
            "No se identificó la finalidad académica."
        )

    # --------------------------------------------------------
    # PASO 8. DETERMINAR SI SE NECESITA REVISIÓN MANUAL
    # --------------------------------------------------------

    requiere_revision = bool(campos_pendientes)

    if campo_titulo["confianza"] < 0.80:
        requiere_revision = True

    if campo_autor["confianza"] < 0.80:
        requiere_revision = True

    if campo_tutor["confianza"] < 0.80:
        requiere_revision = True

    if campo_anio["confianza"] < 0.80:
        requiere_revision = True

    estado = (
        "PENDIENTE_REVISION"
        if requiere_revision
        else "EXTRACCION_COMPLETA"
    )

    # --------------------------------------------------------
    # PASO 9. DEVOLVER EL RESULTADO
    # --------------------------------------------------------

    return {

        "exito": True,

        "estado": estado,

        "nombre_archivo": ruta.name,

        "ruta_archivo": str(ruta),

        "metadatos": metadatos,

        "confianza": confianza,

        "evidencia": evidencia,

        "metodo": metodo,

        "campos_pendientes": campos_pendientes,

        "requiere_revision_manual": requiere_revision,

        "observaciones": observaciones_generales
    }


# ============================================================
# 14. FUNCIÓN DE PRUEBA DEL MÓDULO
# ============================================================

def ejecutar_prueba(ruta_pdf):
    """
    La función ejecutar_prueba permite probar directamente
    la identificación de metadatos de un archivo PDF.

    ENTRADA:
        ruta_pdf: ruta del archivo PDF que se desea probar.

    SALIDA:
        Imprime en pantalla los metadatos identificados,
        sus niveles de confianza, evidencias y observaciones.

    Esta función es de apoyo para las pruebas del módulo.
    No guarda información en la base de datos.
    """

    print("\n" + "=" * 65)

    print("PRUEBA DEL MÓDULO DE IDENTIFICACIÓN DE METADATOS")

    print("=" * 65)

    resultado = identificar_metadatos(ruta_pdf)

    print("\nARCHIVO:")
    print(resultado.get("nombre_archivo"))

    print("\nESTADO:")
    print(resultado.get("estado"))

    if not resultado.get("exito"):

        print("\nNo fue posible identificar los metadatos.")

        for observacion in resultado.get("observaciones", []):

            print("- " + observacion)

        return resultado

    print("\nMETADATOS IDENTIFICADOS:")

    for campo, valor in resultado["metadatos"].items():

        print(f"{campo}: {valor}")

    print("\nCONFIANZA DE IDENTIFICACIÓN:")

    for campo, valor in resultado["confianza"].items():

        print(f"{campo}: {valor:.2f}")

    print("\nCAMPOS PENDIENTES:")

    if resultado["campos_pendientes"]:

        for campo in resultado["campos_pendientes"]:

            print("- " + campo)

    else:

        print("No se identificaron campos obligatorios pendientes.")

    print("\n¿REQUIERE REVISIÓN MANUAL?")

    print(resultado["requiere_revision_manual"])

    print("\nOBSERVACIONES:")

    if resultado["observaciones"]:

        for observacion in resultado["observaciones"]:

            print("- " + observacion)

    else:

        print("No se registraron observaciones.")

    print("\n" + "=" * 65)

    return resultado



# ============================================================
# 15. EJECUCIÓN DIRECTA PARA PRUEBAS
# ============================================================

import argparse


if __name__ == "__main__":

    # --------------------------------------------------------
    # PASO 1. CONFIGURAR LOS ARGUMENTOS DE EJECUCIÓN
    # --------------------------------------------------------

    # ArgumentParser permite recibir información desde
    # la terminal cuando ejecutamos este módulo.

    parser = argparse.ArgumentParser(
        description=(
            "Identificación de metadatos bibliográficos "
            "de un documento PDF."
        )
    )

    # Recibe la ruta del archivo PDF que se desea analizar.
    parser.add_argument(
        "ruta_pdf",
        help="Ruta completa del archivo PDF que se desea analizar."
    )

    # --------------------------------------------------------
    # PASO 2. OBTENER LA RUTA PROPORCIONADA
    # --------------------------------------------------------

    argumentos = parser.parse_args()

    ruta_pdf = argumentos.ruta_pdf

    # --------------------------------------------------------
    # PASO 3. EJECUTAR LA PRUEBA
    # --------------------------------------------------------

    ejecutar_prueba(ruta_pdf)



# ============================================================
# 15. EJECUCIÓN DIRECTA PARA PRUEBAS (1ra version con una ruta fija dentro de la carpeta del proyecto)
# ============================================================

#if __name__ == "__main__":

#    # Cambiar esta ruta por la ubicación real del PDF de prueba.
#    ruta_pdf_prueba = "data/pdfs/T.3109_.pdf"

#    ejecutar_prueba(ruta_pdf_prueba)
