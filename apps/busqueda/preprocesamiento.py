"""
===============================================================================
PROYECTO: Prototipo de búsqueda de trabajos de grado
SISTEMA: Comparación de los métodos Booleano, TF-IDF y BM25

ARCHIVO: apps/busqueda/preprocesamiento.py
MÓDULO: Preprocesamiento de texto para los motores de búsqueda
VERSIÓN: 1.0
FECHA: 08/12/2026

DESCRIPCIÓN:
    Centraliza la limpieza, normalización y tokenización de texto que
    utilizan los tres motores de recuperación. Al ser un único módulo,
    los tres métodos procesan el texto exactamente de la misma forma,
    lo que es requisito para que la comparación sea válida.

FUNCIONES PRINCIPALES:

    1. normalizar_texto():
       Minúsculas, sin tildes, sin signos de puntuación y con espacios
       uniformes. Es la normalización que se aplica al guardar los
       campos *_normalizado de la base de datos.

    2. tokenizar():
       Divide un texto normalizado en términos (tokens).

    3. quitar_palabras_vacias():
       Elimina artículos, preposiciones y conectores (stopwords) sin
       valor discriminante para la recuperación.

    4. procesar_texto():
       normalizar_texto + tokenizar + quitar stopwords, en una sola
       llamada. Es la función que usan los tres motores.

    5. extraer_terminos_consulta():
       Procesa la consulta del usuario y aplica una reducción (stemming)
       ligera del español, pensada para la morfología de las carátulas.

    6. construir_texto_busqueda_combinado():
       Concatenación ordenada de los campos normalizados de un
       documento, en el orden de prioridad definido en la base de datos.

DEPENDENCIAS:
    - unicodedata, re: bibliotecas estándar.
    - apps.documentos.metadatos_pdf.normalizar_titulo: se reutiliza
      para no duplicar la normalización del proyecto.

IMPORTANTE:
    - Las stopwords se escriben ya normalizadas (sin tildes).
    - El stemming es deliberadamente simple: no se usa una biblioteca
      externa para que el algoritmo sea explicable en la tesis.
===============================================================================
"""

import re
import unicodedata


# ============================================================================
# 1. CONSTANTES
# ============================================================================

# Palabras vacías del español más frecuentes en consultas bibliográficas.
# Se almacenan normalizadas (sin tildes, en minúsculas).
PALABRAS_VACIAS = frozenset({
    "a", "al", "algo", "algun", "alguna", "algunas", "alguno", "algunos",
    "ante", "antes", "como", "con", "contra", "cual", "cuales", "cualquier",
    "cuando", "de", "del", "desde", "donde", "durante", "e", "el", "ella",
    "ellas", "ellos", "en", "entre", "es", "esa", "esas", "ese", "eso",
    "esos", "esta", "estas", "este", "esto", "estos", "fue", "ha", "hasta",
    "hay", "la", "las", "le", "les", "lo", "los", "mas", "me", "mediante",
    "mi", "mis", "muy", "no", "nos", "o", "otra", "otras", "otro", "otros",
    "para", "pero", "por", "porque", "que", "quien", "quienes", "se", "segun",
    "ser", "si", "sido", "sin", "sobre", "son", "su", "sus", "tambien", "te",
    "tiene", "tu", "un", "una", "unas", "uno", "unos", "y", "ya", "yo",
    "asi", "cada", "todo", "toda", "todos", "todas", "sera", "seran",
    "puede", "pueden", "debe", "deben", "sino", "solo", "aqui", "all",

    # ------------------------------------------------------------------
    # OPERADORES LÓGICOS EN INGLÉS.
    #
    # El motor Booleano acepta AND, OR y NOT como operadores (además de
    # las palabras españolas Y, O y NO). Si esas palabras no figuraran
    # aquí, TF-IDF y BM25 las tratarían como TÉRMINOS DE BÚSQUEDA y la
    # consulta "redes and neuronales" buscaría el término literal
    # "and", contaminando el resultado.
    #
    # Al incluirlas como palabras vacías, los tres métodos ven la misma
    # lista de términos: ["redes", "neuronales"]. La única diferencia es
    # que el Booleano las intercepta antes como operadores.
    # ------------------------------------------------------------------
    "and", "or", "not",
})


# ============================================================================
# 2. NORMALIZACIÓN
# ============================================================================

def normalizar_texto(texto):
    """
    Normaliza un texto para almacenarlo y para el índice de búsqueda.

    ENTRADA:
        texto: cadena original.

    SALIDA:
        Cadena en minúsculas, sin tildes, sin signos de puntuación
        y con espacios uniformes.

    PROCESO:
        1. Descomponer los caracteres Unicode (NFD).
        2. Eliminar las marcas diacríticas (tildes, diéresis).
        3. Convertir a minúsculas.
        4. Reemplazar cualquier carácter que no sea letra, número
           o guion por un espacio (conserva "tf-idf", "bm25").
        5. Colapsar espacios repetidos.
    """

    if not texto:
        return ""

    texto = str(texto)

    texto = unicodedata.normalize("NFD", texto)

    texto = "".join(
        caracter
        for caracter in texto
        if unicodedata.category(caracter) != "Mn"
    )

    texto = texto.lower()

    # Se conservan letras, dígitos y guion.
    texto = re.sub(r"[^a-z0-9\-]+", " ", texto)

    return re.sub(r"\s+", " ", texto).strip()


def tokenizar(texto_normalizado):
    """
    Divide un texto ya normalizado en términos.

    ENTRADA:
        texto_normalizado: salida de normalizar_texto().

    SALIDA:
        Lista de tokens (palabras y expresiones con guion).

    CRITERIOS:
        - Los guiones internos se conservan: "tf-idf" es un término.
        - Se descartan los tokens de un solo carácter, que no aportan
          valor discriminante.
    """

    if not texto_normalizado:
        return []

    return [
        token
        for token in texto_normalizado.split()
        if len(token) > 1
    ]


def quitar_palabras_vacias(tokens):
    """
    Elimina las palabras vacías de una lista de tokens.

    ENTRADA:
        tokens: lista de términos.

    SALIDA:
        Lista sin las palabras vacías.
    """

    return [token for token in tokens if token not in PALABRAS_VACIAS]


# ============================================================================
# 3. PROCESAMIENTO COMPLETO
# ============================================================================

def procesar_texto(texto):
    """
    Normaliza, tokeniza y quita palabras vacías en una sola llamada.

    ENTRADA:
        texto: texto original (de un documento o de una consulta).

    SALIDA:
        Lista de términos útiles para los motores de búsqueda.

    EJEMPLO:
        procesar_texto("Sistemas de Información Geográfica")
        -> ["sistemas", "informacion", "geografica"]
    """

    return quitar_palabras_vacias(tokenizar(normalizar_texto(texto)))


def reducir_termino(termino):
    """
    Aplica una reducción morfológica (stemming) ligera al español.

    ENTRADA:
        termino: token normalizado.

    SALIDA:
        Raíz aproximada del término.

    REGLAS (deliberadamente simples y explicables):
        - Plural en -s: "sistemas" -> "sistema", "redes" -> "rede".
        - Plural en -es sobre consonante final: "bases" -> "base".
        - Sustantivos en -cion: "informacion" -> "informa".
        - Sufijos comunes: -mente, -idad, -ico, -ica, -ivo, -iva.

    LIMITACIONES:
        No es un stemmer lingüístico completo. Al aplicarse igual a
        los tres métodos, no introduce ventaja para ninguno, y su
        objetivo es solo reducir la dispersión de términos en consultas
        cortas (por ejemplo, "sistema" frente a "sistemas").

        "redes" produce "rede", que no es una palabra del español pero
        sí una raíz estable: cualquier forma derivada del mismo lexema
        se reduciría de forma equivalente. Lo importante para la
        recuperación es que la raíz sea consistente, no que sea
        morfológicamente correcta.
    """

    if len(termino) < 5:
        return termino

    sufijos = (
        "amientos", "imientos", "amiento", "imiento", "aciones", "ciones",
        "mente", "idad", "ivo", "iva", "icos", "icas", "ico", "ica",
        "cion", "s",
    )

    for sufijo in sufijos:

        if termino.endswith(sufijo):

            raiz = termino[: -len(sufijo)]

            # La raíz debe tener al menos 4 caracteres.
            if len(raiz) < 4:
                continue

            # Plural en -s sobre consonante final: "bases" -> "base".
            # No se aplica cuando la palabra termina en vocal + s
            # ("redes", "sistemas"), porque ahí la s es el plural.
            if (
                sufijo == "s"
                and termino.endswith("es")
                and raiz[-1] not in "aeiou"
            ):
                return raiz

            return raiz

    return termino


def extraer_terminos_consulta(consulta):
    """
    Procesa la consulta del usuario y devuelve los términos de búsqueda.

    ENTRADA:
        consulta: texto escrito por el usuario.

    SALIDA:
        Lista de raíces (términos reducidos) sin duplicados, conservando
        el orden de aparición.

    NOTA:
        La reducción solo se aplica a la consulta. Los documentos se
        indexan con los términos normalizados sin reducir, de modo que
        el motor Booleano pueda comparar prefijos. Ver base.py.
    """

    terminos = procesar_texto(consulta)
    vistos = set()
    resultado = []

    for termino in terminos:
        raiz = reducir_termino(termino)

        if raiz not in vistos:
            vistos.add(raiz)
            resultado.append(raiz)

    return resultado


# ============================================================================
# 4. TEXTO COMBINADO PARA BÚSQUEDA
# ============================================================================

# Orden de prioridad de los campos, definido en database/02_crear_tablas.sql.
CAMPOS_PRIORIDAD_1 = (
    "titulo_normalizado",
    "tipo_trabajo_normalizado",
    "nivel_academico",
    "autor_normalizado",
    "resumen_normalizado",
    "palabras_clave_normalizadas",
    "anio_publicacion",
)

CAMPOS_PRIORIDAD_2 = (
    "objetivo_general_normalizado",
    "hipotesis_normalizada",
    "resultados_normalizados",
    "conclusiones_normalizados",
)

# Palabras clave adicionales, en español e inglés, y programa de postgrado.
#
# El programa de postgrado se incluye porque es un criterio de búsqueda
# habitual ("tesis del programa de maestría en ingeniería de sistemas").
# En trabajos de pregrado el campo es NULL y no aporta nada.
CAMPOS_PROGRAMA = (
    "programa_postgrado_normalizado",
)

CAMPOS_PALABRAS_CLAVE = (
    "abstract_normalizado",
    "keywords_normalizadas",
)


def construir_texto_busqueda_combinado(campos):
    """
    Construye el campo texto_busqueda_combinado de un documento.

    ENTRADA:
        campos: diccionario con los campos del documento, donde las
                claves son los nombres de columna.

    SALIDA:
        Cadena con la concatenación normalizada de los campos, en el
        orden de prioridad. Los campos ausentes o vacíos se omiten.

    ORDEN (NIVEL 1, luego NIVEL 2 y, finalmente, programa, abstract
    y keywords):
        título, tipo de trabajo, nivel académico, autor, resumen,
        palabras clave, año, objetivo general, hipótesis, resultados,
        conclusiones, programa de postgrado, abstract, keywords.

    IMPORTANTE:
        El orden no representa por sí mismo una ponderación matemática
        para TF-IDF ni BM25: ambos métodos usan frecuencia de términos
        sobre todo el texto combinado. La prioridad afecta únicamente
        a la lectura humana del campo y a la longitud del documento.
    """

    fragmentos = []

    for nombre in (
        CAMPOS_PRIORIDAD_1
        + CAMPOS_PRIORIDAD_2
        + CAMPOS_PROGRAMA
        + CAMPOS_PALABRAS_CLAVE
    ):

        valor = campos.get(nombre)

        if not valor:
            continue

        # Las palabras clave y keywords pueden llegar como listas.
        if isinstance(valor, (list, tuple)):
            valor = ", ".join(str(elemento) for elemento in valor)

        fragmento = normalizar_texto(valor)

        if fragmento:
            fragmentos.append(fragmento)

    return " ".join(fragmentos)
