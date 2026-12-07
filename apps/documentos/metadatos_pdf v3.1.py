"""
MÓDULO: metadatos_pdf.py
VERSIÓN: 3.1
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


# Patrones generales para reconocer encabezados de programas de postgrado.
# No se enumeran nombres de maestrías concretas: se reconoce su estructura.
PATRON_INICIO_PROGRAMA_POSTGRADO = re.compile(
    r"^\s*(?:PROGRAMA\s+DE\s+)?"
    r"(?:MAESTRIA|MASTER|DOCTORADO|ESPECIALIDAD)\b",
    flags=re.IGNORECASE,
)

PATRON_VERSION_PROGRAMA = re.compile(
    r"\b(?:VERSION|VERSAO)\s+(?:[IVXLCDM]+|\d+)\b"
    r"|\b\d+\s*(?:ERA|DA|RA)\s+VERSION\b",
    flags=re.IGNORECASE,
)

PATRON_GESTION_PROGRAMA = re.compile(
    r"\bGESTION\s+((?:19|20)\d{2})"
    r"(?:\s*[-–—]\s*((?:19|20)\d{2}))?\b",
    flags=re.IGNORECASE,
)

PATRON_PARALELO_PROGRAMA = re.compile(
    r"\bPARALELO\s+(?:[\"“”']\s*[A-Z0-9]+\s*[\"“”']|[A-Z0-9]+)\b",
    flags=re.IGNORECASE,
)


# ============================================================
# 3. FUNCIONES DE LIMPIEZA Y NORMALIZACIÓN
# ============================================================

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
# 8. IDENTIFICACIÓN DEL TÍTULO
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

    if any(
        _coincidir_etiqueta_persona(linea, rol)
        for rol in ("AUTOR", "TUTOR", "ASESOR", "REVISOR")
    ):
        return False

    if any(re.search(patron, normalizada) for patron in PATRONES_FINALIDAD):
        return False

    if re.search(r"(?<!\w)LA\s+PAZ(?!\w)|(?<!\w)BOLIVIA(?!\w)", normalizada):
        return False

    return True


def identificar_programa_postgrado(lineas):
    """
    La función identificar_programa_postgrado reconoce el encabezado
    general de un programa de postgrado y separa sus datos de versión,
    paralelo y gestión cuando aparecen en la misma línea.

    ENTRADA:
        lineas: líneas de texto extraídas de la primera página.

    SALIDA:
        Campo estructurado con:
        - valor: nombre del programa, sin versión/gestión/paralelo.
        - version_original: versión identificada, si existe.
        - gestion_original: periodo de gestión, si existe.
        - paralelo_original: paralelo identificado, si existe.
        - indices_lineas: líneas que pertenecen al encabezado.
        - residuos_titulo: texto posterior al encabezado que puede ser título.

    IMPORTANTE:
        La función no utiliza una lista cerrada de nombres de maestrías.
        Si el nombre del programa y el título aparecen unidos sin un
        delimitador reconocible, no intenta adivinar dónde separarlos.
    """
    resultado = crear_campo(metodo="No se identificó un programa de postgrado")
    resultado.update({
        "version_original": "",
        "gestion_original": "",
        "paralelo_original": "",
        "indices_lineas": [],
        "residuos_titulo": {},
    })

    for indice, linea in enumerate(lineas):
        normalizada = normalizar_para_comparacion(linea)

        if not PATRON_INICIO_PROGRAMA_POSTGRADO.search(normalizada):
            continue

        # Buscar los componentes variables en el texto normalizado.
        coincidencia_version = PATRON_VERSION_PROGRAMA.search(normalizada)
        coincidencia_gestion = PATRON_GESTION_PROGRAMA.search(normalizada)
        coincidencia_paralelo = PATRON_PARALELO_PROGRAMA.search(normalizada)

        coincidencias_inicio = [
            coincidencia.start()
            for coincidencia in (
                coincidencia_version,
                coincidencia_gestion,
                coincidencia_paralelo,
            )
            if coincidencia
        ]

        # El nombre base del programa termina antes del primer dato
        # administrativo (versión, paralelo o gestión).
        fin_nombre = min(coincidencias_inicio) if coincidencias_inicio else len(linea)
        nombre_programa = limpiar_linea(linea[:fin_nombre]).strip(" :-–—")

        # El encabezado completo termina en el último dato administrativo
        # reconocido. Si hay gestión, esta suele ser el último componente.
        finales = [
            coincidencia.end()
            for coincidencia in (
                coincidencia_version,
                coincidencia_gestion,
                coincidencia_paralelo,
            )
            if coincidencia
        ]
        fin_encabezado = max(finales) if finales else len(linea)

        version_original = (
            limpiar_linea(linea[coincidencia_version.start():coincidencia_version.end()])
            if coincidencia_version else ""
        )
        gestion_original = (
            limpiar_linea(linea[coincidencia_gestion.start():coincidencia_gestion.end()])
            if coincidencia_gestion else ""
        )
        paralelo_original = (
            limpiar_linea(linea[coincidencia_paralelo.start():coincidencia_paralelo.end()])
            if coincidencia_paralelo else ""
        )

        residuo = limpiar_linea(linea[fin_encabezado:]).strip(" :;,.–—-")
        residuos_titulo = {indice: residuo} if residuo else {}

        observaciones = []
        if not nombre_programa:
            observaciones.append(
                "Se detectó un encabezado de postgrado, pero no se pudo aislar "
                "con seguridad el nombre del programa."
            )

        return {
            **crear_campo(
                valor=nombre_programa,
                evidencia=linea[:fin_encabezado],
                confianza=0.95 if nombre_programa else 0.0,
                metodo="Reconocimiento estructural de encabezado de postgrado",
                observaciones=observaciones,
            ),
            "version_original": version_original,
            "gestion_original": gestion_original,
            "paralelo_original": paralelo_original,
            "indices_lineas": [indice],
            "residuos_titulo": residuos_titulo,
        }

    return resultado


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

    if PATRON_INICIO_PROGRAMA_POSTGRADO.search(normalizada):
        return False

    if any(
        _coincidir_etiqueta_persona(linea, rol)
        for rol in ("AUTOR", "TUTOR", "ASESOR", "REVISOR")
    ):
        return False

    if any(re.search(patron, normalizada) for patron in PATRONES_FINALIDAD):
        return False

    if re.search(r"(?<!\w)LA\s+PAZ(?!\w)|(?<!\w)BOLIVIA(?!\w)", normalizada):
        return False

    return True


def identificar_titulo(lineas, programa_postgrado=None):
    """
    La función identificar_titulo intenta recuperar el título completo
    y excluye los encabezados de programas de postgrado previamente
    identificados.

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

    # Método 1: acumula las líneas posteriores al tipo de trabajo,
    # omitiendo el encabezado del programa académico.
    if indice_tipo >= 0:
        lineas_titulo = []

        for indice in range(indice_tipo + 1, len(lineas)):
            linea = lineas[indice]
            normalizada = normalizar_para_comparacion(linea)

            if indice in indices_programa:
                residuo = residuos_titulo.get(indice, "")
                if residuo and es_linea_de_titulo(residuo):
                    lineas_titulo.append(residuo)
                continue

            if any(re.search(patron, normalizada) for patron in PATRONES_FINALIDAD):
                break

            if any(
                _coincidir_etiqueta_persona(linea, rol)
                for rol in ("AUTOR", "TUTOR", "ASESOR", "REVISOR")
            ):
                break

            if re.search(r"(?<!\w)LA\s+PAZ(?!\w)|(?<!\w)BOLIVIA(?!\w)", normalizada):
                break

            if es_linea_de_titulo(linea):
                lineas_titulo.append(linea)

        titulo = limpiar_linea(" ".join(lineas_titulo))
        if titulo:
            return crear_campo(
                valor=titulo,
                evidencia=" | ".join(lineas_titulo),
                confianza=0.90 if indices_programa else 0.85,
                metodo=(
                    "Título posterior al tipo de trabajo, excluyendo "
                    "el encabezado del programa de postgrado"
                    if indices_programa
                    else "Bloque de título posterior al tipo de trabajo"
                ),
            )

    # Método 2: busca títulos delimitados por comillas.
    texto_portada = "\n".join(lineas)
    patrones_comillas = [
        r"“([^”]{10,})”",
        r'"([^"]{10,})"',
        r"«([^»]{10,})»",
    ]

    for patron in patrones_comillas:
        coincidencia = re.search(patron, texto_portada, flags=re.DOTALL)
        if coincidencia:
            return crear_campo(
                valor=limpiar_linea(coincidencia.group(1)),
                evidencia=coincidencia.group(0),
                confianza=0.75,
                metodo="Identificación de título entre comillas",
                observaciones=["Verificar visualmente el título recuperado."],
            )

    return crear_campo(metodo="No identificado")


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
        "programa_version_original": campo_programa["version_original"],
        "programa_gestion_original": campo_programa["gestion_original"],
        "programa_paralelo_original": campo_programa["paralelo_original"],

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

    requiere_revision = bool(campos_pendientes)
    for nombre in ("titulo", "autor", "tutor", "anio_publicacion"):
        if campos[nombre]["confianza"] < 0.80:
            requiere_revision = True

    estado = "PENDIENTE_REVISION" if requiere_revision else "EXTRACCION_COMPLETA"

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
        Imprime metadatos, confianza, campos pendientes y observaciones.
        También devuelve el diccionario completo de resultados.
    """
    print("\n" + "=" * 65)
    print("PRUEBA DEL MÓDULO DE IDENTIFICACIÓN DE METADATOS - VERSIÓN 3.1")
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
