"""
MÓDULO: metadatos_pdf.py
VERSIÓN: 3.3
PROYECTO: tesis_busquedav01

DESCRIPCIÓN:
    Identifica metadatos bibliográficos de la carátula de trabajos
    de grado de la Carrera de Informática de la UMSA.

    La identificación prioriza la primera página del PDF. Conserva
    los valores originales y genera valores normalizados para búsqueda.
    Los datos dudosos o ausentes se marcan para revisión manual.

CRITERIOS DE IDENTIFICACIÓN:
    - El tipo de trabajo se identifica independientemente del nivel académico.
    - TESIS DE GRADO se normaliza como TESIS.
    - Las variantes de Tutor/Tutora se clasifican como TUTOR.
    - Las variantes de Asesor/Asesora se clasifican como ASESOR.
    - Las variantes de Revisor/Revisora se clasifican como REVISOR.
    - Autor, Autora, Postulante y Tesista se clasifican como AUTOR.
    - Las designaciones académicas se separan del nombre.
    - No se inventan datos; los casos dudosos requieren revisión.
    - En postgrado, se separa el nombre del programa académico del título.

DEPENDENCIAS:
    - re, unicodedata, argparse: bibliotecas estándar de Python.
    - pathlib: manejo de rutas.
    - apps.documentos.extraccion_pdf: módulo propio del proyecto.

HISTORIAL:
    Versión 1.0: primera identificación heurística.
    Versión 2.0: identificación orientada a carátulas UMSA.
    Versión 3.0: reconocimiento flexible de roles, designaciones
                 académicas y corrección de patrones del tipo de trabajo.
    Versión 3.1: identificación del programa de postgrado y separación
                 de sus datos de versión, paralelo y gestión.
     Versión 3.2: mejoras en la identificación de metadatos de
                 trabajos de grado y programas de postgrado.
    Versión 3.3: identificación de resumen, abstract y palabras
                 clave mediante encabezados de página y continuidad
                 entre páginas, evitando referencias de los índices.

FECHA:
    22/11/2026
"""

# ============================================================
# 1. IMPORTACIÓN DE BIBLIOTECAS Y MÓDULOS
# ============================================================

import argparse
import re
import unicodedata
from pathlib import Path

from apps.documentos.extraccion_pdf import extraer_texto_pdf


# ============================================================
# 2. CONSTANTES Y PATRONES
# ============================================================

# Los patrones se escriben sin tildes porque el texto que se compara
# se normaliza previamente. No se deben normalizar las expresiones
# regulares: hacerlo puede alterar caracteres especiales como \b.

PATRONES_TIPO_TRABAJO = [
    (r"(?<!\w)TESIS\s+DE\s+GRADO(?!\w)", "TESIS DE GRADO", "TESIS"),
    (r"(?<!\w)TRABAJO\s+DE\s+TESIS(?!\w)", "TRABAJO DE TESIS", "TESIS"),
    (r"(?<!\w)TESIS(?!\w)", "TESIS", "TESIS"),
    (r"(?<!\w)PROYECTO\s+DE\s+GRADO(?!\w)", "PROYECTO DE GRADO", "PROYECTO DE GRADO"),
    (r"(?<!\w)TRABAJO\s+DIRIGIDO(?!\w)", "TRABAJO DIRIGIDO", "TRABAJO DIRIGIDO"),
    (r"(?<!\w)TRABAJO\s+DE\s+GRADO(?!\w)", "TRABAJO DE GRADO", "TRABAJO DE GRADO"),
    (r"(?<!\w)TESIS\s+DE\s+MAESTRIA(?!\w)", "TESIS DE MAESTRÍA", "TESIS DE MAESTRÍA"),
]

PATRONES_FINALIDAD = [
    r"(?<!\w)PARA\s+OPTAR(?!\w)",
    r"(?<!\w)PARA\s+OBTENER(?!\w)",
    r"(?<!\w)PARA\s+LA\s+OBTENCION(?!\w)",
    r"(?<!\w)CONFERIR\s+EL\s+TITULO(?!\w)",
]

# Se reconocen títulos o grados antes del nombre. La detección es
# deliberadamente conservadora: si no coincide, se conserva el texto.
PATRON_DESIGNACION = re.compile(
    r"^(?P<designacion>"
    r"PH\s*\.?\s*D\s*\.?|PHD|"
    r"M\s*\.?\s*SC\s*\.?|MSC|"
    r"LICENCIAD[OA]|LIC\s*\.?|"
    r"INGENIER[OA]|ING\s*\.?|"
    r"DOCTOR[OA]|DR\s*\.?|DRA\s*\.?|"
    r"UNIV\s*\.?"
    r")(?=\s|$)\s*",
    flags=re.IGNORECASE,
)

# Etiquetas fijas para la persona autora.
PATRON_ETIQUETA_AUTOR = re.compile(
    r"^\s*(?P<etiqueta>AUTOR(?:A)?|POSTULANTE|TESISTA|POR)"
    r"\s*:\s*(?P<contenido>.*)$",
    flags=re.IGNORECASE,
)

# Para tutor, asesor y revisor se admite texto descriptivo entre el
# rol y los dos puntos: "Tutora metodológica:", "Asesor externo:", etc.
PATRONES_ETIQUETAS_ROLES = {
    "TUTOR": re.compile(
        r"^\s*(?P<etiqueta>TUTOR(?:A)?(?:\s+[A-Z0-9ÁÉÍÓÚÜÑ.-]+)*)"
        r"\s*:\s*(?P<contenido>.*)$",
        flags=re.IGNORECASE,
    ),
    "ASESOR": re.compile(
        r"^\s*(?P<etiqueta>ASESOR(?:A)?(?:\s+[A-Z0-9ÁÉÍÓÚÜÑ.-]+)*)"
        r"\s*:\s*(?P<contenido>.*)$",
        flags=re.IGNORECASE,
    ),
    "REVISOR": re.compile(
        r"^\s*(?P<etiqueta>REVISOR(?:A)?(?:\s+[A-Z0-9ÁÉÍÓÚÜÑ.-]+)*)"
        r"\s*:\s*(?P<contenido>.*)$",
        flags=re.IGNORECASE,
    ),
}

EXPRESIONES_EXCLUIDAS_TITULO = [
    "UNIVERSIDAD MAYOR DE SAN ANDRES",
    "FACULTAD DE CIENCIAS PURAS Y NATURALES",
    "CARRERA DE INFORMATICA",
    "INFORMATICA",
    "TESIS DE GRADO",
    "PROYECTO DE GRADO",
    "TRABAJO DIRIGIDO",
    "TRABAJO DE GRADO",
    "TRABAJO DE TESIS",
    "PARA OPTAR",
    "PARA OBTENER",
    "PARA LA OBTENCION",
    "POSTULANTE",
    "AUTOR",
    "AUTORA",
    "TUTOR",
    "TUTORA",
    "ASESOR",
    "ASESORA",
    "REVISOR",
    "REVISORA",
    "LA PAZ",
    "BOLIVIA",
]


# ============================================================
# PATRONES PARA PROGRAMAS DE POSTGRADO - VERSIÓN 3.2
# ============================================================

# Reconoce el comienzo de un encabezado de programa de postgrado.
# No se enumeran nombres concretos de programas.
PATRON_INICIO_PROGRAMA_POSTGRADO = re.compile(
    r"^\s*(?:PROGRAMA\s+DE\s+)?"
    r"(?:MAESTRIA|MASTER|DOCTORADO|ESPECIALIDAD)\b",
    flags=re.IGNORECASE,
)

# Reconoce las diferentes formas de indicar una versión.
PATRON_VERSION_PROGRAMA = re.compile(
    r"\b(?:VERSION|VERSAO)\s+(?:[IVXLCDM]+|\d+)\b"
    r"|\b\d+\s*(?:ERA|DA|RA)\s+VERSION\b",
    flags=re.IGNORECASE,
)

# Reconoce una gestión o periodo académico.
PATRON_GESTION_PROGRAMA = re.compile(
    r"\bGESTION\s+((?:19|20)\d{2})"
    r"(?:\s*[-–—]\s*((?:19|20)\d{2}))?",
    flags=re.IGNORECASE,
)

# Reconoce el paralelo.
PATRON_PARALELO_PROGRAMA = re.compile(
    r"\bPARALELO\s+"
    r"(?:[\"“”']\s*[A-Z0-9]+\s*[\"“”']|[A-Z0-9]+)\b",
    flags=re.IGNORECASE,
)


# ============================================================
# 3. FUNCIONES DE LIMPIEZA Y NORMALIZACIÓN
# ============================================================

def quitar_comillas_externas(texto):
    """
    La función quitar_comillas_externas elimina las comillas que
    rodean completamente un texto de la portada.

    ENTRADA:
        texto: título o fragmento extraído del PDF.

    SALIDA:
        El mismo texto sin las comillas externas.

    JUSTIFICACIÓN:
        Las portadas suelen escribir el título entre comillas
        («SISTEMA DE...», "MODELO DE..."). Esas comillas no son parte
        del título: los listados de Excel no las traen y, si se
        conservaran, el mismo trabajo tendría dos títulos distintos y la
        comparación con el registro previo nunca coincidiría.

    CRITERIOS:
        Solo se eliminan si el texto empieza y termina con la MISMA
        pareja de comillas. Las comillas internas se conservan.
    """

    texto = (texto or "").strip()

    parejas = (
        ('"', '"'),
        ('“', '”'),
        ('«', '»'),
        ('‘', '’'),
        ("'", "'"),
    )

    cambios = True

    while cambios and len(texto) >= 2:

        cambios = False

        for apertura, cierre in parejas:

            if texto.startswith(apertura) and texto.endswith(cierre):

                interior = texto[1:-1].strip()

                if interior:
                    texto = interior
                    cambios = True
                    break

    return texto


# Alias privado para uso interno (mantiene la legibilidad del módulo).
_quitar_comillas_externas = quitar_comillas_externas

def limpiar_linea(texto):
    """
    La función limpiar_linea elimina espacios repetidos y extremos.

    ENTRADA:
        texto: línea o fragmento de texto.

    SALIDA:
        Cadena limpia; devuelve una cadena vacía si no hay contenido.
    """
    if not texto:
        return ""
    return re.sub(r"\s+", " ", str(texto)).strip()


def normalizar_para_comparacion(texto):
    """
    La función normalizar_para_comparacion convierte el texto a
    mayúsculas y elimina tildes para comparar etiquetas y patrones.

    ENTRADA:
        texto: cadena original.

    SALIDA:
        Cadena en mayúsculas, sin tildes y con espacios uniformes.
    """
    texto = limpiar_linea(texto).strip(" \"'“”‘’")
    texto = unicodedata.normalize("NFD", texto)
    texto = "".join(
        caracter for caracter in texto
        if unicodedata.category(caracter) != "Mn"
    )
    return texto.upper()


def normalizar_titulo(texto):
    """
    La función normalizar_titulo prepara un texto para almacenarlo
    y buscarlo, conservando guiones, números y siglas técnicas.

    ENTRADA:
        texto: título o nombre original.

    SALIDA:
        Cadena en minúsculas y sin tildes.
    """
    texto = limpiar_linea(texto).strip(" \"'“”‘’")
    texto = unicodedata.normalize("NFD", texto)
    texto = "".join(
        caracter for caracter in texto
        if unicodedata.category(caracter) != "Mn"
    )
    return re.sub(r"\s+", " ", texto.lower()).strip()


def limpiar_nombre_persona(texto):
    """
    La función limpiar_nombre_persona limpia el texto de una persona
    sin eliminar designaciones académicas; estas se separan después.

    ENTRADA:
        texto: contenido que aparece después de la etiqueta.

    SALIDA:
        Texto limpio, todavía con su designación si la tiene.
    """
    texto = limpiar_linea(texto)
    texto = texto.strip(" :;,.–-")
    return texto


def obtener_lineas(texto):
    """
    La función obtener_lineas divide el texto de la portada en líneas
    no vacías, conservando el orden de extracción.

    ENTRADA:
        texto: texto completo de la primera página.

    SALIDA:
        Lista de líneas limpias.
    """
    if not texto:
        return []
    return [
        limpiar_linea(linea)
        for linea in texto.splitlines()
        if limpiar_linea(linea)
    ]


def crear_campo(
    valor="",
    evidencia="",
    confianza=0.0,
    metodo="",
    etiqueta="",
    observaciones=None,
    designacion_original="",
    categoria_etiqueta="",
):
    """
    La función crear_campo construye un diccionario uniforme para
    representar un metadato identificado.

    ENTRADA:
        valor: dato identificado.
        evidencia: fragmento original que respalda el dato.
        confianza: estimación entre 0 y 1.
        metodo: procedimiento utilizado.
        etiqueta: etiqueta original detectada.
        observaciones: advertencias opcionales.
        designacion_original: grado o título académico separado.
        categoria_etiqueta: descriptor, por ejemplo METODOLOGICO.

    SALIDA:
        Diccionario con todas las claves, incluso si están vacías.
    """
    return {
        "valor": valor,
        "evidencia": evidencia,
        "confianza": confianza,
        "metodo": metodo,
        "etiqueta": etiqueta,
        "observaciones": observaciones or [],
        "designacion_original": designacion_original,
        "categoria_etiqueta": categoria_etiqueta,
    }


# ============================================================
# 4. FUNCIONES PARA IDENTIFICAR ETIQUETAS Y PERSONAS
# ============================================================

def _coincidir_etiqueta_persona(linea, rol):
    """
    La función _coincidir_etiqueta_persona reconoce la etiqueta de un
    rol y devuelve la etiqueta y el contenido que sigue a los dos puntos.

    ENTRADA:
        linea: línea de la portada.
        rol: AUTOR, TUTOR, ASESOR o REVISOR.

    SALIDA:
        Diccionario con etiqueta y contenido, o None si no coincide.
    """
    if rol == "AUTOR":
        coincidencia = PATRON_ETIQUETA_AUTOR.match(linea)
    else:
        patron = PATRONES_ETIQUETAS_ROLES.get(rol)
        coincidencia = patron.match(linea) if patron else None

    if not coincidencia:
        return None

    etiqueta = limpiar_linea(coincidencia.group("etiqueta"))
    contenido = limpiar_nombre_persona(coincidencia.group("contenido"))

    # El descriptor es el texto entre el rol principal y los dos puntos.
    if rol == "AUTOR":
        categoria = ""
    else:
        categoria = re.sub(
            r"^(TUTOR|TUTORA|ASESOR|ASESORA|REVISOR|REVISORA)\b",
            "",
            normalizar_para_comparacion(etiqueta),
        ).strip()

    return {
        "etiqueta": etiqueta,
        "contenido": contenido,
        "categoria": categoria,
    }


def buscar_etiqueta(linea, etiquetas=None):
    """
    La función buscar_etiqueta conserva compatibilidad con el código
    anterior y reconoce etiquetas de personas al inicio de una línea.

    ENTRADA:
        linea: línea de la portada.
        etiquetas: lista opcional de etiquetas tradicionales.

    SALIDA:
        Etiqueta encontrada o None.
    """
    roles = ["AUTOR", "TUTOR", "ASESOR", "REVISOR"]
    for rol in roles:
        resultado = _coincidir_etiqueta_persona(linea, rol)
        if resultado:
            return resultado["etiqueta"]

    # Compatibilidad con etiquetas sin dos puntos usadas por versiones
    # anteriores; no se utilizan para extraer un nombre en esta versión.
    if etiquetas:
        normalizada = normalizar_para_comparacion(linea)
        for etiqueta in etiquetas:
            etiqueta_norm = normalizar_para_comparacion(etiqueta)
            if normalizada == etiqueta_norm:
                return etiqueta
    return None


def _separar_designacion_y_nombre(texto):
    """
    La función _separar_designacion_y_nombre separa una designación
    académica inicial del nombre de la persona.

    ENTRADA:
        texto: contenido posterior a los dos puntos.

    SALIDA:
        Tupla (designación original, nombre), sin inventar componentes.
    """
    texto = limpiar_nombre_persona(texto)
    designaciones = []

    # Permite designaciones compuestas, por ejemplo "Lic. Ing.".
    restante = texto
    while restante:
        coincidencia = PATRON_DESIGNACION.match(restante)
        if not coincidencia:
            break

        designacion = limpiar_linea(coincidencia.group("designacion"))
        designaciones.append(designacion)
        restante = restante[coincidencia.end():].strip(" ,;.-")

    return " ".join(designaciones), limpiar_nombre_persona(restante)


def extraer_dato_etiquetado(lineas, etiquetas):
    """
    La función extraer_dato_etiquetado mantiene compatibilidad con la
    interfaz anterior para etiquetas explícitas de autoría.

    ENTRADA:
        lineas: líneas de la carátula.
        etiquetas: lista de etiquetas de autor.

    SALIDA:
        Diccionario con valor, evidencia y etiqueta.
    """
    for indice, linea in enumerate(lineas):
        coincidencia = _coincidir_etiqueta_persona(linea, "AUTOR")
        if coincidencia:
            contenido = coincidencia["contenido"]
            evidencia = linea

            if not contenido and indice + 1 < len(lineas):
                siguiente = lineas[indice + 1]
                if not any(_coincidir_etiqueta_persona(siguiente, rol)
                           for rol in ("AUTOR", "TUTOR", "ASESOR", "REVISOR")):
                    contenido = siguiente
                    evidencia += " | " + siguiente

            return {
                "valor": limpiar_nombre_persona(contenido),
                "evidencia": evidencia,
                "etiqueta": coincidencia["etiqueta"],
            }

    return {"valor": "", "evidencia": "", "etiqueta": ""}


def _identificar_persona_por_rol(lineas, rol):
    """
    La función _identificar_persona_por_rol extrae la primera persona
    asociada al rol solicitado y separa etiqueta, designación y nombre.

    ENTRADA:
        lineas: líneas de la portada.
        rol: AUTOR, TUTOR, ASESOR o REVISOR.

    SALIDA:
        Campo estructurado con nombre, designación, etiqueta y evidencia.
    """
    for indice, linea in enumerate(lineas):
        coincidencia = _coincidir_etiqueta_persona(linea, rol)
        if not coincidencia:
            continue

        contenido = coincidencia["contenido"]
        evidencia = linea

        # Si después de los dos puntos no hay contenido, se examina
        # la línea siguiente, siempre que no sea otra etiqueta de rol.
        if not contenido and indice + 1 < len(lineas):
            siguiente = lineas[indice + 1]
            es_otra_etiqueta = any(
                _coincidir_etiqueta_persona(siguiente, otro_rol)
                for otro_rol in ("AUTOR", "TUTOR", "ASESOR", "REVISOR")
            )
            if not es_otra_etiqueta:
                contenido = siguiente
                evidencia += " | " + siguiente

        designacion, nombre = _separar_designacion_y_nombre(contenido)

        observaciones = []
        if contenido and not nombre:
            observaciones.append(
                "Se encontró la etiqueta, pero no fue posible separar un nombre."
            )

        return crear_campo(
            valor=nombre,
            evidencia=evidencia,
            confianza=0.95 if nombre else 0.0,
            metodo="Identificación mediante etiqueta normalizada de " + rol,
            etiqueta=coincidencia["etiqueta"],
            observaciones=observaciones,
            designacion_original=designacion,
            categoria_etiqueta=coincidencia["categoria"],
        )

    return crear_campo(
        metodo="No identificado",
        observaciones=[],
    )


# ============================================================
# 5. IDENTIFICACIÓN DEL TIPO DE TRABAJO Y NIVEL ACADÉMICO
# ============================================================

def identificar_tipo_trabajo(texto):
    """
    La función identificar_tipo_trabajo reconoce la denominación
    del trabajo en el texto de la portada.

    ENTRADA:
        texto: texto extraído de la primera página.

    SALIDA:
        Campo con denominación original, valor normalizado y evidencia.
        TESIS DE GRADO se normaliza como TESIS.
    """
    texto_normalizado = normalizar_para_comparacion(texto)

    for patron, denominacion, normalizado in PATRONES_TIPO_TRABAJO:
        coincidencia = re.search(patron, texto_normalizado)
        if coincidencia:
            return crear_campo(
                valor=denominacion,
                evidencia=coincidencia.group(0),
                confianza=0.98,
                metodo="Coincidencia con denominación académica de portada",
                observaciones=[],
            )

    return crear_campo(metodo="No identificado")


def identificar_nivel_academico(texto):
    """
    La función identificar_nivel_academico determina PREGRADO o
    POSTGRADO usando principalmente la finalidad académica.

    ENTRADA:
        texto: texto de la primera página.

    SALIDA:
        Campo con el nivel académico o vacío si no hay evidencia.
    """
    normalizado = normalizar_para_comparacion(texto)

    # Se priorizan expresiones explícitas de finalidad de grado.
    indicadores_postgrado = [
        "MAESTRIA", "MASTER", "DOCTORADO", "ESPECIALIDAD",
        "DIPLOMADO", "POSTGRADO",
    ]
    indicadores_pregrado = [
        "LICENCIATURA", "TITULO DE LICENCIADO",
        "TITULO DE LICENCIADA", "LICENCIADO EN",
        "LICENCIADA EN",
    ]

    for indicador in indicadores_postgrado:
        if indicador in normalizado:
            return crear_campo(
                valor="POSTGRADO",
                evidencia=indicador,
                confianza=0.95,
                metodo="Identificación mediante finalidad académica",
            )

    for indicador in indicadores_pregrado:
        if indicador in normalizado:
            return crear_campo(
                valor="PREGRADO",
                evidencia=indicador,
                confianza=0.95,
                metodo="Identificación mediante finalidad académica",
            )

    return crear_campo(metodo="No identificado")


# ============================================================
# 6. IDENTIFICACIÓN DE AUTOR, TUTOR, ASESOR Y REVISOR
# ============================================================

def identificar_autor(lineas):
    """
    La función identificar_autor identifica AUTOR/A, POSTULANTE,
    TESISTA o POR y elimina del nombre una designación inicial.

    ENTRADA:
        lineas: líneas de la portada.

    SALIDA:
        Campo estructurado de autor.
    """
    return _identificar_persona_por_rol(lineas, "AUTOR")


def identificar_tutor(lineas):
    """
    La función identificar_tutor clasifica como TUTOR las variantes
    Tutor, Tutora, Tutor metodológico, Tutor académico, etc.

    ENTRADA:
        lineas: líneas de la portada.

    SALIDA:
        Campo con nombre, designación académica, etiqueta y categoría.
    """
    return _identificar_persona_por_rol(lineas, "TUTOR")


def identificar_persona_opcional(lineas, etiquetas, rol):
    """
    La función identificar_persona_opcional identifica ASESOR o REVISOR,
    admitiendo variantes descriptivas antes de los dos puntos.

    ENTRADA:
        lineas: líneas de la portada.
        etiquetas: parámetro conservado por compatibilidad.
        rol: 'asesor' o 'revisor'.

    SALIDA:
        Campo estructurado de la persona, o vacío si no aparece.
    """
    rol_normalizado = normalizar_para_comparacion(rol)
    if rol_normalizado == "ASESOR":
        return _identificar_persona_por_rol(lineas, "ASESOR")
    if rol_normalizado == "REVISOR":
        return _identificar_persona_por_rol(lineas, "REVISOR")
    return crear_campo(
        metodo="Rol opcional no reconocido",
        observaciones=["El rol solicitado no está contemplado."],
    )


# ============================================================
# 7. IDENTIFICACIÓN DE FINALIDAD ACADÉMICA
# ============================================================

def identificar_finalidad_academica(lineas):
    """
    La función identificar_finalidad_academica extrae el fragmento
    que comienza con PARA OPTAR, PARA OBTENER u otra expresión similar.

    ENTRADA:
        lineas: líneas de la portada.

    SALIDA:
        Campo con la finalidad académica.
    """
    for indice, linea in enumerate(lineas):
        normalizada = normalizar_para_comparacion(linea)
        if any(re.search(patron, normalizada) for patron in PATRONES_FINALIDAD):
            bloque = []

            for siguiente in lineas[indice:]:
                if any(
                    _coincidir_etiqueta_persona(siguiente, rol)
                    for rol in ("AUTOR", "TUTOR", "ASESOR", "REVISOR")
                ):
                    break

                siguiente_norm = normalizar_para_comparacion(siguiente)
                if re.search(r"(?<!\w)LA\s+PAZ(?!\w)|(?<!\w)BOLIVIA(?!\w)", siguiente_norm):
                    break

                bloque.append(siguiente)

            return crear_campo(
                valor=limpiar_linea(" ".join(bloque)),
                evidencia=linea,
                confianza=0.90,
                metodo="Identificación de finalidad académica",
            )

    return crear_campo(metodo="No identificado")



# ============================================================
# 8. IDENTIFICACIÓN DEL TÍTULO Y PROGRAMA DE POSTGRADO
# VERSIÓN 3.2
# ============================================================

def es_linea_de_titulo(linea):
    """
    La función es_linea_de_titulo determina si una línea puede
    pertenecer al título y descarta encabezados y etiquetas conocidas.

    ENTRADA:
        linea: línea de la portada.

    SALIDA:
        True si puede pertenecer al título; False en caso contrario.
    """
    normalizada = normalizar_para_comparacion(linea)

    if len(normalizada) < 3:
        return False

    if normalizada in EXPRESIONES_EXCLUIDAS_TITULO:
        return False

    if PATRON_INICIO_PROGRAMA_POSTGRADO.match(normalizada):
        return False

    if any(
        _coincidir_etiqueta_persona(linea, rol)
        for rol in ("AUTOR", "TUTOR", "ASESOR", "REVISOR")
    ):
        return False

    if any(
        re.search(patron, normalizada)
        for patron in PATRONES_FINALIDAD
    ):
        return False

    if re.search(
        r"(?<!\w)LA\s+PAZ(?!\w)|(?<!\w)BOLIVIA(?!\w)",
        normalizada,
    ):
        return False

    return True


def _buscar_componentes_programa(texto):
    """
    La función _buscar_componentes_programa identifica los datos
    administrativos de un programa de postgrado en un fragmento.

    ENTRADA:
        texto: fragmento original de una o varias líneas.

    SALIDA:
        Diccionario con versión, gestión, paralelo y posiciones.
    """

    normalizado = normalizar_para_comparacion(texto)

    coincidencia_version = PATRON_VERSION_PROGRAMA.search(normalizado)
    coincidencia_gestion = PATRON_GESTION_PROGRAMA.search(normalizado)
    coincidencia_paralelo = PATRON_PARALELO_PROGRAMA.search(normalizado)

    componentes = [
        coincidencia
        for coincidencia in (
            coincidencia_version,
            coincidencia_gestion,
            coincidencia_paralelo,
        )
        if coincidencia
    ]

    return {
        "version": coincidencia_version,
        "gestion": coincidencia_gestion,
        "paralelo": coincidencia_paralelo,
        "componentes": componentes,
    }


def identificar_programa_postgrado(lineas):
    """
    La función identificar_programa_postgrado reconoce el encabezado
    de un programa de postgrado aunque esté distribuido en varias líneas.

    ENTRADA:
        lineas: líneas de texto extraídas de la primera página.

    SALIDA:
        Campo estructurado con:
        - valor: nombre original del programa.
        - version_original: versión identificada.
        - gestion_original: gestión o periodo académico.
        - paralelo_original: paralelo identificado.
        - indices_lineas: índices de las líneas consumidas.
        - residuos_titulo: texto que puede pertenecer al título.

    CRITERIOS:
        - No utiliza una lista cerrada de nombres de programas.
        - Agrupa líneas consecutivas del encabezado.
        - Reconoce versión, gestión y paralelo aunque estén separados.
        - Conserva el nombre del programa y sus siglas.
        - No utiliza posiciones de texto normalizado para cortar
          el texto original.
        - No consume la siguiente línea cuando no hay evidencia
          suficiente de que pertenezca al encabezado.
    """

    resultado = crear_campo(
        metodo="No se identificó un programa de postgrado"
    )

    resultado.update({
        "version_original": "",
        "gestion_original": "",
        "paralelo_original": "",
        "indices_lineas": [],
        "residuos_titulo": {},
    })

    # --------------------------------------------------------
    # 1. Buscar el inicio del encabezado.
    # --------------------------------------------------------

    indice_inicio = None

    for indice, linea in enumerate(lineas):
        normalizada = normalizar_para_comparacion(linea)

        if PATRON_INICIO_PROGRAMA_POSTGRADO.match(normalizada):
            indice_inicio = indice
            break

    if indice_inicio is None:
        return resultado

    # --------------------------------------------------------
    # 2. Recoger líneas consecutivas del encabezado.
    # --------------------------------------------------------

    indices_encabezado = []
    fragmentos = []

    version_original = ""
    gestion_original = ""
    paralelo_original = ""

    ultima_linea_con_dato = None
    fin_encabezado = None

    for indice in range(indice_inicio, len(lineas)):

        linea = lineas[indice]
        normalizada = normalizar_para_comparacion(linea)

        # La primera línea debe contener el inicio del programa.
        # Las siguientes se aceptan mientras continúen el encabezado.
        if indice == indice_inicio:
            if not PATRON_INICIO_PROGRAMA_POSTGRADO.match(normalizada):
                break
        else:
            # Si aparece una etiqueta de persona, se termina el bloque.
            if any(
                _coincidir_etiqueta_persona(linea, rol)
                for rol in ("AUTOR", "TUTOR", "ASESOR", "REVISOR")
            ):
                break

            # Si aparece la finalidad académica, ya no es encabezado.
            if any(
                re.search(patron, normalizada)
                for patron in PATRONES_FINALIDAD
            ):
                break

            # Si aparece una ubicación geográfica, se termina el bloque.
            if re.search(
                r"(?<!\w)LA\s+PAZ(?!\w)|(?<!\w)BOLIVIA(?!\w)",
                normalizada,
            ):
                break

            # Si aparece una línea claramente correspondiente
            # a otro tipo de trabajo, se termina el encabezado.
            if identificar_tipo_trabajo(linea)["valor"]:
                break

        # Se incorpora la línea al bloque provisional.
        indices_encabezado.append(indice)
        fragmentos.append(linea)

        texto_bloque = " ".join(fragmentos)
        componentes = _buscar_componentes_programa(texto_bloque)

        if componentes["version"]:
            coincidencia = componentes["version"]
            version_original = coincidencia.group(0)

        if componentes["gestion"]:
            coincidencia = componentes["gestion"]
            gestion_original = coincidencia.group(0)

        if componentes["paralelo"]:
            coincidencia = componentes["paralelo"]
            paralelo_original = coincidencia.group(0)

        # Se considera delimitado el encabezado cuando se encuentra
        # al menos un marcador administrativo.
        if componentes["componentes"]:
            ultima_linea_con_dato = indice
            fin_encabezado = indice

        # Si ya se identificó un marcador administrativo y la línea
        # actual contiene texto posterior a ese marcador, se conserva
        # ese texto como posible título.
        if componentes["componentes"]:

            ultimo_componente = max(
                componentes["componentes"],
                key=lambda coincidencia: coincidencia.end(),
            )

            # El bloque se analiza con el texto original.
            # La posición se obtiene del texto original mediante
            # una búsqueda equivalente sin depender de offsets
            # de la cadena normalizada.
            texto_original_bloque = " ".join(fragmentos)

            marcador_original = ultimo_componente.group(0)

            posicion_marcador = normalizar_para_comparacion(
                texto_original_bloque
            ).rfind(normalizar_para_comparacion(marcador_original))

            if posicion_marcador >= 0:
                # Se determina la posición equivalente en el texto
                # original de forma conservadora.
                partes_originales = texto_original_bloque.split()
                partes_normalizadas = [
                    normalizar_para_comparacion(parte)
                    for parte in partes_originales
                ]

                marcador_partes = normalizar_para_comparacion(
                    marcador_original
                ).split()

                if marcador_partes:
                    cantidad = len(marcador_partes)

                    for inicio in range(
                        max(0, len(partes_normalizadas) - cantidad + 1)
                    ):
                        if (
                            partes_normalizadas[inicio:inicio + cantidad]
                            == marcador_partes
                        ):
                            residuo_partes = partes_originales[
                                inicio + cantidad:
                            ]
                            residuo = limpiar_linea(
                                " ".join(residuo_partes)
                            )

                            if residuo:
                                # El texto posterior al marcador
                                # se conserva como posible título.
                                break

            # Si el marcador aparece en una línea independiente,
            # el siguiente bloque ya no se debe consumir si comienza
            # claramente un título.
            if indice + 1 < len(lineas):
                siguiente = lineas[indice + 1]
                siguiente_normalizada = normalizar_para_comparacion(
                    siguiente
                )

                if (
                    es_linea_de_titulo(siguiente)
                    and not PATRON_INICIO_PROGRAMA_POSTGRADO.match(
                        siguiente_normalizada
                    )
                ):
                    break

    if not indices_encabezado:
        return resultado

    # --------------------------------------------------------
    # 3. Construir el nombre completo del programa.
    # --------------------------------------------------------

    texto_encabezado = limpiar_linea(" ".join(fragmentos))

    # Se eliminan los marcadores administrativos del nombre base.
    # Se trabaja sobre una copia normalizada para localizar los
    # componentes, pero se conserva el texto original.
    nombre_programa = texto_encabezado

    patrones_administrativos = [
        PATRON_VERSION_PROGRAMA,
        PATRON_GESTION_PROGRAMA,
        PATRON_PARALELO_PROGRAMA,
    ]

    posiciones = []

    texto_normalizado = normalizar_para_comparacion(
        texto_encabezado
    )

    for patron in patrones_administrativos:
        coincidencia = patron.search(texto_normalizado)

        if coincidencia:
            posiciones.append(coincidencia.start())

    if posiciones:
        posicion_inicio_datos = min(posiciones)

        # El nombre del programa termina antes del primer marcador.
        # Para evitar alterar posiciones por tildes, se reconstruye
        # el nombre a partir de las palabras originales.
        palabras_originales = texto_encabezado.split()
        palabras_normalizadas = [
            normalizar_para_comparacion(palabra)
            for palabra in palabras_originales
        ]

        nombre_palabras = []

        for indice_palabra, palabra in enumerate(palabras_normalizadas):

            acumulado = normalizar_para_comparacion(
                " ".join(nombre_palabras)
            )

            # Se identifica el inicio de los datos administrativos
            # mediante las palabras iniciales de los marcadores.
            if palabra in ("VERSION", "GESTION", "PARALELO"):
                break

            nombre_palabras.append(
                palabras_originales[indice_palabra]
            )

        nombre_programa = limpiar_linea(
            " ".join(nombre_palabras)
        ).strip(" :-–—")

    # --------------------------------------------------------
    # 4. Recuperar el texto posterior al encabezado.
    # --------------------------------------------------------

    residuos_titulo = {}

    if fin_encabezado is not None:
        ultima_linea = lineas[fin_encabezado]
        componentes_ultima = _buscar_componentes_programa(
            " ".join(fragmentos)
        )

        if componentes_ultima["componentes"]:
            # Si el título aparece en una línea posterior, se conserva
            # la línea completa como posible título.
            siguiente_indice = fin_encabezado + 1

            if siguiente_indice < len(lineas):
                siguiente = lineas[siguiente_indice]

                if es_linea_de_titulo(siguiente):
                    residuos_titulo[siguiente_indice] = siguiente

    # --------------------------------------------------------
    # 5. Preparar observaciones y confianza.
    # --------------------------------------------------------

    observaciones = []

    if not nombre_programa:
        observaciones.append(
            "Se detectó un encabezado de postgrado, pero no se pudo "
            "aislar con seguridad el nombre del programa."
        )

    if not version_original and not gestion_original and not paralelo_original:
        observaciones.append(
            "El programa no contiene marcadores administrativos "
            "reconocibles. Verificar visualmente la separación "
            "entre el programa y el título."
        )

    confianza = 0.95 if nombre_programa else 0.0

    if not version_original and not gestion_original and not paralelo_original:
        confianza = 0.75

    return {
        **crear_campo(
            valor=nombre_programa,
            evidencia=texto_encabezado,
            confianza=confianza,
            metodo=(
                "Reconocimiento estructural de encabezado de postgrado "
                "con agrupación de líneas consecutivas"
            ),
            observaciones=observaciones,
        ),
        "version_original": version_original,
        "gestion_original": gestion_original,
        "paralelo_original": paralelo_original,
        "indices_lineas": indices_encabezado,
        "residuos_titulo": residuos_titulo,
    }


def identificar_titulo(lineas, programa_postgrado=None):
    """
    La función identificar_titulo recupera el título del trabajo,
    excluyendo el encabezado completo del programa de postgrado.

    ENTRADA:
        lineas: líneas de la primera página.
        programa_postgrado: resultado de identificar_programa_postgrado().

    SALIDA:
        Campo con título, evidencia, confianza y método.
    """

    indice_tipo = -1

    for indice, linea in enumerate(lineas):
        if identificar_tipo_trabajo(linea)["valor"]:
            indice_tipo = indice
            break

    indices_programa = set(
        (programa_postgrado or {}).get("indices_lineas", [])
    )

    residuos_titulo = (
        programa_postgrado or {}
    ).get("residuos_titulo", {})

    # --------------------------------------------------------
    # MÉTODO 1: buscar el bloque del título después del tipo.
    # --------------------------------------------------------

    if indice_tipo >= 0:

        lineas_titulo = []

        for indice in range(indice_tipo + 1, len(lineas)):

            linea = lineas[indice]
            normalizada = normalizar_para_comparacion(linea)

            # No incorporar ninguna línea perteneciente al programa.
            if indice in indices_programa:

                residuo = residuos_titulo.get(indice, "")

                if residuo and es_linea_de_titulo(residuo):
                    lineas_titulo.append(residuo)

                continue

            # No continuar cuando comienza la finalidad académica.
            if any(
                re.search(patron, normalizada)
                for patron in PATRONES_FINALIDAD
            ):
                break

            # No continuar cuando comienza una etiqueta de persona.
            if any(
                _coincidir_etiqueta_persona(linea, rol)
                for rol in ("AUTOR", "TUTOR", "ASESOR", "REVISOR")
            ):
                break

            # No incorporar ubicación geográfica.
            if re.search(
                r"(?<!\w)LA\s+PAZ(?!\w)|(?<!\w)BOLIVIA(?!\w)",
                normalizada,
            ):
                break

            if es_linea_de_titulo(linea):
                lineas_titulo.append(linea)

        # Las portadas suelen abrir la comilla en una línea y cerrarla en
        # otra ("EXPLORADOR... / AUMENTADA"). Por eso la limpieza se aplica
        # sobre el bloque YA UNIDO, no línea por línea.
        titulo = quitar_comillas_externas(
            limpiar_linea(" ".join(lineas_titulo))
        )

        if titulo:
            return crear_campo(
                valor=titulo,
                evidencia=" | ".join(lineas_titulo),
                confianza=(
                    0.90 if indices_programa else 0.85
                ),
                metodo=(
                    "Título posterior al tipo de trabajo, "
                    "excluyendo el bloque del programa de postgrado"
                    if indices_programa
                    else "Bloque de título posterior al tipo de trabajo"
                ),
            )

    # --------------------------------------------------------
    # MÉTODO 2: buscar títulos delimitados por comillas.
    # --------------------------------------------------------

    texto_portada = "\n".join(lineas)

    patrones_comillas = [
        r"“([^”]{10,})”",
        r'"([^"]{10,})"',
        r"«([^»]{10,})»",
    ]

    for patron in patrones_comillas:

        coincidencia = re.search(
            patron,
            texto_portada,
            flags=re.DOTALL,
        )

        if coincidencia:

            return crear_campo(
                valor=_quitar_comillas_externas(
                    limpiar_linea(coincidencia.group(1))
                ),
                evidencia=coincidencia.group(0),
                confianza=0.75,
                metodo="Identificación de título entre comillas",
                observaciones=[
                    "Verificar visualmente el título recuperado."
                ],
            )

    return crear_campo(
        metodo="No identificado"
    )



# ============================================================
# 9. IDENTIFICACIÓN DEL AÑO Y UBICACIÓN
# ============================================================

def identificar_anio(lineas):
    """
    La función identificar_anio busca un año entre 1900 y 2100,
    dando prioridad a las últimas líneas de la portada.

    ENTRADA:
        lineas: líneas de la portada.

    SALIDA:
        Campo con el año o None si no se identifica.
    """
    for linea in reversed(lineas[-12:]):
        coincidencia = re.search(
            r"(?<!\d)((?:19|20)\d{2})(?!\d)",
            normalizar_para_comparacion(linea),
        )
        if coincidencia:
            anio = int(coincidencia.group(1))
            if 1900 <= anio <= 2100:
                return crear_campo(
                    valor=anio,
                    evidencia=linea,
                    confianza=0.90,
                    metodo="Año identificado en la parte inferior de la portada",
                )

    return crear_campo(valor=None, metodo="No identificado")


def identificar_ubicacion(lineas):
    """
    La función identificar_ubicacion identifica la ubicación geográfica
    cuando la portada contiene LA PAZ y, opcionalmente, BOLIVIA.

    ENTRADA:
        lineas: líneas de la portada.

    SALIDA:
        Campo con ubicación o vacío si no se identifica.
    """
    for linea in reversed(lineas):
        normalizada = normalizar_para_comparacion(linea)
        if "LA PAZ" in normalizada:
            if "BOLIVIA" in normalizada:
                return crear_campo(
                    valor="LA PAZ - BOLIVIA",
                    evidencia=linea,
                    confianza=0.95,
                    metodo="Identificación de ciudad y país",
                )

            return crear_campo(
                valor="LA PAZ",
                evidencia=linea,
                confianza=0.80,
                metodo="Identificación de ciudad",
                observaciones=["No se encontró el país en la misma línea."],
            )

    return crear_campo(metodo="No identificado")




# ============================================================
# 9. EXTRACCIÓN DE RESUMEN Y PALABRAS CLAVE
# VERSIÓN 3.3
# ============================================================

def normalizar_encabezado_seccion(texto):
    """
    La función normalizar_encabezado_seccion prepara un texto
    para comparar títulos y encabezados de un documento.

    ENTRADA:
        texto: cadena original.

    SALIDA:
        Cadena en mayúsculas, sin tildes y con espacios uniformes.
    """

    if not texto:
        return ""

    texto = unicodedata.normalize("NFD", str(texto))

    texto = "".join(
        caracter
        for caracter in texto
        if unicodedata.category(caracter) != "Mn"
    )

    texto = texto.upper().strip()

    return re.sub(r"\s+", " ", texto)


def _obtener_lineas_pagina(pagina):
    """
    La función _obtener_lineas_pagina obtiene las líneas de texto
    de una página individual del PDF.

    ENTRADA:
        pagina: diccionario correspondiente a una página extraída.

    SALIDA:
        Lista de líneas originales, conservando los espacios
        entre párrafos para facilitar la identificación de secciones.
    """

    texto = pagina.get("texto", "")

    if not texto:
        return []

    return [
        limpiar_linea(linea)
        for linea in texto.splitlines()
    ]


def _es_linea_decorativa(linea):
    """
    La función _es_linea_decorativa identifica líneas que contienen
    únicamente números, puntos o caracteres decorativos.

    ENTRADA:
        linea: línea extraída del PDF.

    SALIDA:
        True si la línea no contiene texto significativo.
    """

    texto = limpiar_linea(linea)

    if not texto:
        return True

    return not bool(re.search(r"[A-ZÁÉÍÓÚÜÑa-záéíóúüñ]", texto))


def _es_pagina_indice(lineas):
    """
    La función _es_pagina_indice identifica páginas cuyo título
    corresponde a un índice o listado de contenido.

    ENTRADA:
        lineas: líneas de una página individual.

    SALIDA:
        True si la página comienza con un título de índice.
    """

    titulos_indice = {
        "INDICE",
        "INDICE GENERAL",
        "INDICE ESPECIFICO",
        "INDICE DE CONTENIDO",
        "INDICE DE FIGURAS",
        "INDICE DE TABLAS",
        "INDICE DE CUADROS",
        "TABLA DE CONTENIDO",
        "TABLA DE CONTENIDOS",
        "CONTENIDO",
        "TABLE OF CONTENTS",
        "LIST OF FIGURES",
        "LIST OF TABLES",
    }

    # Examinar únicamente las primeras líneas de la página.
    # No se busca el título del índice en cualquier lugar,
    # porque podría aparecer mencionado dentro del contenido.
    for linea in lineas[:5]:

        if not linea:
            continue

        if _es_linea_decorativa(linea):
            continue

        texto = normalizar_encabezado_seccion(linea)

        if texto in titulos_indice:
            return True

        return False

    return False


def identificar_tipo_encabezado_resumen(linea):
    """
    La función identificar_tipo_encabezado_resumen reconoce
    los encabezados independientes de resumen, abstract
    y palabras clave.

    ENTRADA:
        linea: línea individual extraída del documento.

    SALIDA:
        RESUMEN, ABSTRACT, PALABRAS_CLAVE, KEYWORDS o None.
    """

    texto = normalizar_encabezado_seccion(linea)

    if texto in ("RESUMEN", "RESUMEN EJECUTIVO"):
        return "RESUMEN"

    if texto == "ABSTRACT":
        return "ABSTRACT"

    if re.match(
        r"^PALABRAS?\s+CLAVES?\s*:",
        texto
    ):
        return "PALABRAS_CLAVE"

    if re.match(
        r"^KEY\s*WORDS?\s*:",
        texto
    ):
        return "KEYWORDS"

    return None


def _identificar_titulo_inicio_pagina(lineas):
    """
    La función _identificar_titulo_inicio_pagina determina si el
    encabezado inicial de una página corresponde realmente a
    RESUMEN o ABSTRACT.

    ENTRADA:
        lineas: líneas de una página individual.

    SALIDA:
        RESUMEN, ABSTRACT o None.

    CRITERIOS:
        - Ignora páginas que comienzan con títulos de índices.
        - Examina el primer texto significativo de la página.
        - No acepta referencias con puntos y números de página.
        - Exige que el título sea independiente.
    """

    if not lineas:
        return None

    if _es_pagina_indice(lineas):
        return None

    for linea in lineas[:5]:

        if not linea:
            continue

        if _es_linea_decorativa(linea):
            continue

        # El primer texto significativo debe ser el título.
        return identificar_tipo_encabezado_resumen(linea)

    return None


def es_encabezado_seccion_principal(linea):
    """
    La función es_encabezado_seccion_principal identifica títulos
    que indican el comienzo de otra sección del documento.

    ENTRADA:
        linea: línea de texto extraída del PDF.

    SALIDA:
        True si representa otra sección principal.
        False en caso contrario.
    """

    texto = normalizar_encabezado_seccion(linea)

    if not texto:
        return False

    encabezados = {
        "INTRODUCCION",
        "INTRODUCCION GENERAL",
        "MARCO TEORICO",
        "MARCO REFERENCIAL",
        "MARCO METODOLOGICO",
        "MARCO APLICATIVO",
        "PLANTEAMIENTO DEL PROBLEMA",
        "JUSTIFICACION",
        "JUSTIFICACION TEORICA",
        "JUSTIFICACION PRACTICA",
        "OBJETIVOS",
        "OBJETIVO GENERAL",
        "OBJETIVOS ESPECIFICOS",
        "HIPOTESIS",
        "CONCLUSIONES",
        "RECOMENDACIONES",
        "BIBLIOGRAFIA",
        "REFERENCIAS BIBLIOGRAFICAS",
        "REFERENCIAS",
        "ANEXOS",
        "LICENCIA DE USO",
        "DEDICATORIA",
        "AGRADECIMIENTOS",
        "AGRADECIMIENTO",
        "INDICE",
        "INDICE GENERAL",
        "INDICE ESPECIFICO",
        "INDICE DE FIGURAS",
        "INDICE DE TABLAS",
        "TABLA DE CONTENIDO",
        "CONTENIDO",
        "TABLE OF CONTENTS",
    }

    if texto in encabezados:
        return True

    # Reconocer encabezados de capítulos.
    if re.match(
        r"^CAPITULO\s+(?:[IVXLCDM]+|\d+)\b",
        texto
    ):
        return True

    # Reconocer encabezados numerados:
    # 1 INTRODUCCION
    # 1. INTRODUCCION
    # 1.1 MARCO TEORICO
    if re.match(
        r"^\d+(?:\.\d+)*\.?\s+[A-Z]",
        texto
    ):
        return True

    return False


def _extraer_etiqueta_palabras_clave(linea, tipo_seccion):
    """
    La función _extraer_etiqueta_palabras_clave obtiene el contenido
    que aparece después de la etiqueta de palabras clave.

    ENTRADA:
        linea: línea original del documento.
        tipo_seccion: PALABRAS_CLAVE o KEYWORDS.

    SALIDA:
        Texto posterior a los dos puntos o None.
    """

    if tipo_seccion == "PALABRAS_CLAVE":

        patron = (
            r"^\s*PALABRAS?\s+CLAVES?\s*:\s*(.*)$"
        )

    elif tipo_seccion == "KEYWORDS":

        patron = (
            r"^\s*KEY\s*WORDS?\s*:\s*(.*)$"
        )

    else:
        return None

    coincidencia = re.match(
        patron,
        linea,
        flags=re.IGNORECASE
    )

    if coincidencia:
        return coincidencia.group(1).strip()

    return None


def _separar_palabras_clave(texto):
    """
    La función _separar_palabras_clave divide el contenido
    de palabras clave en elementos individuales.

    ENTRADA:
        texto: cadena con términos separados principalmente por comas.

    SALIDA:
        Lista de palabras o expresiones clave.
    """

    if not texto:
        return []

    palabras = [
        palabra.strip().strip(" .;")
        for palabra in texto.split(",")
        if palabra.strip().strip(" .;")
    ]

    return palabras


def _extraer_seccion_y_palabras_clave(paginas, tipo_seccion):
    """
    La función _extraer_seccion_y_palabras_clave localiza una sección
    real de resumen o abstract y recupera su contenido y palabras clave.

    ENTRADA:
        paginas: lista de páginas extraídas del PDF.
        tipo_seccion: RESUMEN o ABSTRACT.

    SALIDA:
        Tupla:
            (contenido de la sección, lista de palabras clave).

    CRITERIOS:
        - Busca el título al inicio de una página.
        - Ignora páginas de índices.
        - Continúa la extracción en páginas posteriores.
        - Termina al encontrar palabras clave u otra sección.
        - No exige que existan palabras clave.
    """

    contenido = []
    palabras_clave = []

    if tipo_seccion == "RESUMEN":
        tipo_palabras = "PALABRAS_CLAVE"
        tipo_opuesto = "ABSTRACT"

    elif tipo_seccion == "ABSTRACT":
        tipo_palabras = "KEYWORDS"
        tipo_opuesto = "RESUMEN"

    else:
        return "", []

    # --------------------------------------------------------
    # PASO 1. LOCALIZAR LA PÁGINA REAL DEL ENCABEZADO
    # --------------------------------------------------------

    indice_inicio = None

    for indice_pagina, pagina in enumerate(paginas):

        lineas = _obtener_lineas_pagina(pagina)

        tipo_inicio = _identificar_titulo_inicio_pagina(lineas)

        if tipo_inicio == tipo_seccion:
            indice_inicio = indice_pagina
            break

    if indice_inicio is None:
        return "", []

    # --------------------------------------------------------
    # PASO 2. RECORRER LA SECCIÓN Y LAS PÁGINAS SIGUIENTES
    # --------------------------------------------------------

    dentro_palabras_clave = False

    for indice_pagina in range(indice_inicio, len(paginas)):

        pagina = paginas[indice_pagina]
        lineas = _obtener_lineas_pagina(pagina)

        if not lineas:
            continue

        # No continuar dentro de una página de índice.
        if _es_pagina_indice(lineas):
            break

        # Si una página posterior comienza con otro resumen,
        # abstract u otra sección principal, detener la extracción.
        if indice_pagina > indice_inicio:

            tipo_inicio = _identificar_titulo_inicio_pagina(lineas)

            if tipo_inicio in ("RESUMEN", "ABSTRACT"):
                break

            primera_linea = next(
                (
                    linea for linea in lineas
                    if linea and not _es_linea_decorativa(linea)
                ),
                ""
            )

            if primera_linea and es_encabezado_seccion_principal(
                primera_linea
            ):
                break

        # En la página inicial se omite el título RESUMEN o ABSTRACT.
        inicio_linea = 0

        if indice_pagina == indice_inicio:

            for indice_linea, linea in enumerate(lineas):

                if not linea:
                    continue

                if _es_linea_decorativa(linea):
                    continue

                if identificar_tipo_encabezado_resumen(linea) == tipo_seccion:
                    inicio_linea = indice_linea + 1
                    break

        # ----------------------------------------------------
        # PASO 3. PROCESAR LAS LÍNEAS DEL CONTENIDO
        # ----------------------------------------------------

        for linea in lineas[inicio_linea:]:

            if not linea:
                continue

            tipo_encabezado = identificar_tipo_encabezado_resumen(
                linea
            )

            # Si comienza la etiqueta de palabras clave,
            # se termina la extracción del resumen o abstract.
            if tipo_encabezado == tipo_palabras:

                dentro_palabras_clave = True

                texto_claves = _extraer_etiqueta_palabras_clave(
                    linea,
                    tipo_palabras
                )

                if texto_claves:
                    palabras_clave.append(texto_claves)

                continue

            # No incorporar la otra sección de resumen.
            if tipo_encabezado in ("RESUMEN", "ABSTRACT"):
                if tipo_encabezado == tipo_opuesto:
                    return (
                        "\n".join(contenido).strip(),
                        _separar_palabras_clave(
                            " ".join(palabras_clave)
                        )
                    )

                break

            # Las etiquetas de palabras clave del otro idioma
            # también indican el final de la sección actual.
            if tipo_encabezado in (
                "PALABRAS_CLAVE",
                "KEYWORDS"
            ):
                if tipo_encabezado != tipo_palabras:
                    return (
                        "\n".join(contenido).strip(),
                        _separar_palabras_clave(
                            " ".join(palabras_clave)
                        )
                    )

            # No incorporar el contenido de otra sección principal.
            if es_encabezado_seccion_principal(linea):
                return (
                    "\n".join(contenido).strip(),
                    _separar_palabras_clave(
                        " ".join(palabras_clave)
                    )
                )

            # Recuperar las palabras clave que puedan continuar
            # en la línea siguiente cuando la etiqueta termina
            # inmediatamente después de los dos puntos.
            if dentro_palabras_clave:
                palabras_clave.append(linea.strip())
            else:
                contenido.append(linea.strip())

    return (
        "\n".join(contenido).strip(),
        _separar_palabras_clave(
            " ".join(palabras_clave)
        )
    )


def extraer_seccion_documento(paginas, tipo_seccion):
    """
    La función extraer_seccion_documento recupera el contenido
    de una sección RESUMEN o ABSTRACT.

    ENTRADA:
        paginas: lista de páginas del documento.
        tipo_seccion: RESUMEN o ABSTRACT.

    SALIDA:
        Texto completo de la sección identificada.
    """

    contenido, palabras = _extraer_seccion_y_palabras_clave(
        paginas,
        tipo_seccion
    )

    return contenido


def extraer_palabras_clave_documento(paginas, tipo_seccion):
    """
    La función extraer_palabras_clave_documento recupera las palabras
    clave correspondientes a una sección del documento.

    ENTRADA:
        paginas: lista de páginas del documento.
        tipo_seccion: PALABRAS_CLAVE o KEYWORDS.

    SALIDA:
        Lista de palabras clave.
    """

    if tipo_seccion == "PALABRAS_CLAVE":
        _, palabras = _extraer_seccion_y_palabras_clave(
            paginas,
            "RESUMEN"
        )

    elif tipo_seccion == "KEYWORDS":
        _, palabras = _extraer_seccion_y_palabras_clave(
            paginas,
            "ABSTRACT"
        )

    else:
        palabras = []

    return palabras


def extraer_resumenes_y_palabras_clave(paginas):
    """
    La función extraer_resumenes_y_palabras_clave coordina
    la extracción del resumen, abstract y palabras clave.

    ENTRADA:
        paginas: lista de páginas devuelta por extraer_texto_pdf().

    SALIDA:
        Diccionario con:
            resumen_original
            palabras_clave_original
            abstract_original
            keywords_original
    """

    # --------------------------------------------------------
    # PASO 1. EXTRAER EL RESUMEN EN ESPAÑOL
    # --------------------------------------------------------

    resumen, palabras_clave = _extraer_seccion_y_palabras_clave(
        paginas,
        "RESUMEN"
    )

    # --------------------------------------------------------
    # PASO 2. EXTRAER EL ABSTRACT EN INGLÉS
    # --------------------------------------------------------

    abstract, keywords = _extraer_seccion_y_palabras_clave(
        paginas,
        "ABSTRACT"
    )

    # --------------------------------------------------------
    # PASO 3. DEVOLVER LOS RESULTADOS
    # --------------------------------------------------------

    return {
        "resumen_original": resumen,
        "palabras_clave_original": palabras_clave,
        "abstract_original": abstract,
        "keywords_original": keywords,
    }




# ============================================================
# 10. FUNCIÓN PRINCIPAL DE IDENTIFICACIÓN
# ============================================================

def identificar_metadatos(ruta_pdf, resultado_extraccion=None):
    """
    La función identificar_metadatos coordina la identificación de
    metadatos bibliográficos usando la primera página del PDF.

    ENTRADA:
        ruta_pdf: ruta del archivo PDF.
        resultado_extraccion: resultado opcional de extraer_texto_pdf().

    SALIDA:
        Diccionario con metadatos, confianza, evidencias, métodos,
        campos pendientes, observaciones y estado de revisión.
    """
    ruta = Path(ruta_pdf)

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
            "observaciones": ["No fue posible obtener el texto del PDF."],
        }

    paginas = resultado_extraccion.get("paginas_extraidas", [])
    texto_portada = ""

    # --------------------------------------------------------
    # EXTRAER RESUMEN, ABSTRACT Y PALABRAS CLAVE
    # --------------------------------------------------------

    # Esta extracción utiliza todas las páginas del documento.
    # No modifica la identificación de los datos de la carátula.

    campos_resumen = extraer_resumenes_y_palabras_clave(paginas)

    for pagina in paginas:
        if pagina.get("numero_pagina") == 1:
            texto_portada = pagina.get("texto", "")
            break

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
                "titulo_original", "autor", "tipo_trabajo", "anio_publicacion"
            ],
            "requiere_revision_manual": True,
            "observaciones": [
                "La primera página no contiene texto extraíble.",
                "Verificar si la carátula está escaneada o incompleta.",
                "No se buscará automáticamente el título en otras páginas.",
            ],
        }

    lineas = obtener_lineas(texto_portada)

    campo_tipo = identificar_tipo_trabajo(texto_portada)
    campo_nivel = identificar_nivel_academico(texto_portada)
    campo_programa = (
        identificar_programa_postgrado(lineas)
        if campo_nivel["valor"] == "POSTGRADO"
        else crear_campo(metodo="No aplica: documento de pregrado")
    )
    campo_titulo = identificar_titulo(lineas, campo_programa)
    campo_autor = identificar_autor(lineas)
    campo_tutor = identificar_tutor(lineas)
    campo_asesor = identificar_persona_opcional(lineas, [], "asesor")
    campo_revisor = identificar_persona_opcional(lineas, [], "revisor")
    campo_finalidad = identificar_finalidad_academica(lineas)
    campo_anio = identificar_anio(lineas)
    campo_ubicacion = identificar_ubicacion(lineas)

    metadatos = {
         # Resumen y palabras clave.
        "resumen_original": campos_resumen["resumen_original"],
        "palabras_clave_original": campos_resumen["palabras_clave_original"],
        "abstract_original": campos_resumen["abstract_original"],
        "keywords_original": campos_resumen["keywords_original"],


        "titulo_original": campo_titulo["valor"],
        "titulo_normalizado": normalizar_titulo(campo_titulo["valor"]),

        "tipo_trabajo_original": campo_tipo["valor"],
        "tipo_trabajo_normalizado": (
            "TESIS"
            if normalizar_para_comparacion(campo_tipo["valor"]) in
               ("TESIS", "TESIS DE GRADO", "TRABAJO DE TESIS")
            else normalizar_para_comparacion(campo_tipo["valor"])
        ),

        "nivel_academico": campo_nivel["valor"],
        "programa_postgrado_original": campo_programa["valor"],
        "programa_postgrado_normalizado": normalizar_titulo(campo_programa["valor"]),
        "programa_version_original": campo_programa.get("version_original"),
        "programa_gestion_original": campo_programa.get("gestion_original"),
        "programa_paralelo_original": campo_programa.get("paralelo_original"),

        "autor_original": campo_autor["valor"],
        "autor_normalizado": normalizar_titulo(campo_autor["valor"]),
        "autor_designacion_original": campo_autor["designacion_original"],
        "autor_etiqueta_original": campo_autor["etiqueta"],

        "tutor_original": campo_tutor["valor"],
        "tutor_normalizado": normalizar_titulo(campo_tutor["valor"]),
        "tutor_designacion_original": campo_tutor["designacion_original"],
        "tutor_etiqueta_original": campo_tutor["etiqueta"],
        "tutor_categoria_original": campo_tutor["categoria_etiqueta"],

        "asesor_original": campo_asesor["valor"],
        "asesor_normalizado": normalizar_titulo(campo_asesor["valor"]),
        "asesor_designacion_original": campo_asesor["designacion_original"],
        "asesor_etiqueta_original": campo_asesor["etiqueta"],
        "asesor_categoria_original": campo_asesor["categoria_etiqueta"],

        "revisor_original": campo_revisor["valor"],
        "revisor_normalizado": normalizar_titulo(campo_revisor["valor"]),
        "revisor_designacion_original": campo_revisor["designacion_original"],
        "revisor_etiqueta_original": campo_revisor["etiqueta"],
        "revisor_categoria_original": campo_revisor["categoria_etiqueta"],

        "finalidad_academica_original": campo_finalidad["valor"],
        "anio_publicacion": campo_anio["valor"],
        "ubicacion_original": campo_ubicacion["valor"],
    }

    campos = {
        "titulo": campo_titulo,
        "tipo_trabajo": campo_tipo,
        "nivel_academico": campo_nivel,
        "programa_postgrado": campo_programa,
        "autor": campo_autor,
        "tutor": campo_tutor,
        "asesor": campo_asesor,
        "revisor": campo_revisor,
        "finalidad_academica": campo_finalidad,
        "anio_publicacion": campo_anio,
        "ubicacion": campo_ubicacion,
    }

    confianza = {
        nombre: campo.get("confianza", 0.0)
        for nombre, campo in campos.items()
    }
    evidencia = {
        nombre: campo.get("evidencia", "")
        for nombre, campo in campos.items()
    }
    metodo = {
        nombre: campo.get("metodo", "")
        for nombre, campo in campos.items()
    }

    campos_obligatorios = [
        "titulo", "tipo_trabajo", "autor", "tutor", "anio_publicacion"
    ]
    campos_pendientes = [
        nombre for nombre in campos_obligatorios
        if not campos[nombre].get("valor")
    ]

    if not campo_nivel["valor"]:
        campos_pendientes.append("nivel_academico")

    observaciones_generales = []
    for nombre, campo in campos.items():
        for observacion in campo.get("observaciones", []):
            observaciones_generales.append(nombre + ": " + observacion)

    if not campo_finalidad["valor"]:
        observaciones_generales.append(
            "No se identificó la finalidad académica."
        )

    if campo_titulo["valor"] and campo_titulo["confianza"] < 0.80:
        observaciones_generales.append(
            "El título fue identificado mediante un método alternativo; verificarlo."
        )

    # ========================================================
    # DETERMINACIÓN DE LA REVISIÓN MANUAL
    # ========================================================

    # Inicializar la variable antes de utilizarla.
    # Si existen campos obligatorios pendientes, se requiere revisión.
    requiere_revision = bool(campos_pendientes)

    # Verificar la confianza de los campos obligatorios.
    for nombre in (
        "titulo",
        "autor",
        "tutor",
        "anio_publicacion",
    ):
        if campos[nombre].get("confianza", 0.0) < 0.80:
            requiere_revision = True

    # En documentos de postgrado se verifica también
    # la identificación del programa académico.
    if campo_nivel.get("valor") == "POSTGRADO":

        if campo_programa.get("valor"):

            tiene_datos_administrativos = any([
                campo_programa.get("version_original"),
                campo_programa.get("gestion_original"),
                campo_programa.get("paralelo_original"),
            ])

            # Si no se reconocieron los datos administrativos,
            # se solicita verificar visualmente el encabezado.
            if not tiene_datos_administrativos:
                requiere_revision = True

            # Una confianza inferior a 0.80 también requiere revisión.
            if campo_programa.get("confianza", 0.0) < 0.80:
                requiere_revision = True

        else:
            # No se pudo identificar el programa de postgrado.
            requiere_revision = True

    # Determinar el estado final de la extracción.
    estado = (
        "PENDIENTE_REVISION"
        if requiere_revision
        else "EXTRACCION_COMPLETA"
    )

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
        "observaciones": observaciones_generales,
    }



# ============================================================
# 11. FUNCIÓN DE PRUEBA
# ============================================================

def ejecutar_prueba(ruta_pdf):
    """
    La función ejecutar_prueba ejecuta la identificación de metadatos
    e imprime los resultados sin guardarlos en la base de datos.

    ENTRADA:
        ruta_pdf: ruta del PDF que se desea analizar.

    SALIDA:
        Imprime metadatos, resumen, palabras clave, abstract,
        keywords, confianza, campos pendientes y observaciones.
        También devuelve el diccionario completo de resultados.
    """

    print("\n" + "=" * 65)
    print("PRUEBA DEL MÓDULO DE IDENTIFICACIÓN DE METADATOS - VERSIÓN 3.3")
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

    # --------------------------------------------------------
    # METADATOS GENERALES
    # --------------------------------------------------------

    print("\nMETADATOS IDENTIFICADOS:")

    for campo, valor in resultado["metadatos"].items():
        print(f"{campo}: {valor}")

    # --------------------------------------------------------
    # RESUMEN Y PALABRAS CLAVE
    # --------------------------------------------------------

    metadatos = resultado["metadatos"]

    print("\n" + "=" * 65)
    print("RESUMEN Y PALABRAS CLAVE")
    print("=" * 65)

    # Resumen en español.
    print("\nRESUMEN EN ESPAÑOL:")

    resumen = metadatos.get("resumen_original")

    if resumen:
        print(resumen)
    else:
        print("No identificado.")

    # Palabras clave en español.
    print("\nPALABRAS CLAVE EN ESPAÑOL:")

    palabras_clave = metadatos.get("palabras_clave_original")

    if palabras_clave:
        if isinstance(palabras_clave, list):
            for indice, palabra in enumerate(palabras_clave, start=1):
                print(f"{indice}. {palabra}")
        else:
            print(palabras_clave)
    else:
        print("No identificadas.")

    # Abstract en inglés.
    print("\nABSTRACT EN INGLÉS:")

    abstract = metadatos.get("abstract_original")

    if abstract:
        print(abstract)
    else:
        print("Not identified.")

    # Keywords en inglés.
    print("\nKEYWORDS EN INGLÉS:")

    keywords = metadatos.get("keywords_original")

    if keywords:
        if isinstance(keywords, list):
            for indice, palabra in enumerate(keywords, start=1):
                print(f"{indice}. {palabra}")
        else:
            print(keywords)
    else:
        print("Not identified.")

    # --------------------------------------------------------
    # CONFIANZA DE IDENTIFICACIÓN
    # --------------------------------------------------------

    print("\nCONFIANZA DE IDENTIFICACIÓN:")

    for campo, valor in resultado["confianza"].items():
        print(f"{campo}: {valor:.2f}")

    # --------------------------------------------------------
    # CAMPOS PENDIENTES
    # --------------------------------------------------------

    print("\nCAMPOS PENDIENTES:")

    if resultado["campos_pendientes"]:
        for campo in resultado["campos_pendientes"]:
            print("- " + campo)
    else:
        print("No se identificaron campos obligatorios pendientes.")

    # --------------------------------------------------------
    # REVISIÓN MANUAL
    # --------------------------------------------------------

    print("\n¿REQUIERE REVISIÓN MANUAL?")
    print(resultado["requiere_revision_manual"])

    # --------------------------------------------------------
    # OBSERVACIONES
    # --------------------------------------------------------

    print("\nOBSERVACIONES:")

    if resultado["observaciones"]:
        for observacion in resultado["observaciones"]:
            print("- " + observacion)
    else:
        print("No se registraron observaciones.")

    print("\n" + "=" * 65)

    return resultado



# ============================================================
# 12. EJECUCIÓN DESDE LA TERMINAL
# ============================================================

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description=(
            "Identificación de metadatos bibliográficos "
            "de la carátula de un documento PDF."
        )
    )
    parser.add_argument(
        "ruta_pdf",
        help="Ruta completa del archivo PDF que se desea analizar.",
    )
    argumentos = parser.parse_args()
    ejecutar_prueba(argumentos.ruta_pdf)
