"""
===============================================================================
PROYECTO: Prototipo de búsqueda de trabajos de grado
ARCHIVO: ejemplos/generar_ejemplo_trazado.py
VERSIÓN: 1.0
FECHA: 11/12/2026

DESCRIPCIÓN:
    Genera la TRAZA COMPLETA de una búsqueda, paso a paso, con todos los
    valores intermedios que calcula el prototipo:

        1. Texto original de cada documento.
        2. Preprocesamiento: normalización, tokenización, stopwords y
           reducción morfológica.
        3. Índice invertido y longitudes de documento.
        4. Recuperación con cada método, mostrando la fórmula aplicada y
           los valores de cada término.
        5. Conteos de evaluación (VP, FP, FN) y métricas P, R, F1.
        6. Prueba estadística de Friedman y Wilcoxon con sus valores.

    La salida se escribe en ejemplos/sprint03/salida_traza.txt para que
    pueda incluirse como anexo de la tesis y contrastarse a mano.

USO:
    .venv\\Scripts\\python.exe ejemplos/generar_ejemplo_trazado.py
===============================================================================
"""

import math
import sys
from pathlib import Path

RUTA_PROYECTO = Path(__file__).resolve().parents[1]

if str(RUTA_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RUTA_PROYECTO))

from apps.busqueda.base import construir_indice_invertido
from apps.busqueda.bm25 import MotorBM25
from apps.busqueda.booleano import MotorBooleano
from apps.busqueda.preprocesamiento import (
    PALABRAS_VACIAS,
    extraer_terminos_consulta,
    normalizar_texto,
    procesar_texto,
    reducir_termino,
    tokenizar,
)
from apps.busqueda.tfidf import MotorTFIDF
from apps.evaluacion.metricas import (
    calcular_conteos,
    calcular_f1,
    calcular_precision,
    calcular_recall,
)
from apps.evaluacion.estadistica import ajuste_holm, prueba_friedman, prueba_wilcoxon


# ============================================================================
# 1. CORPUS DE EJEMPLO (5 documentos, elegido para poder calcular a mano)
# ============================================================================

DOCUMENTOS = [
    {
        "id_documento": 1,
        "titulo": "Redes neuronales para clasificación",
        "autor": "Ana Quispe",
        "anio": 2020,
        "texto": (
            "redes neuronales aprendizaje profundo clasificacion imagenes"
        ),
    },
    {
        "id_documento": 2,
        "titulo": "Redes de computadoras",
        "autor": "Luis Mamani",
        "anio": 2021,
        "texto": (
            "redes computadoras protocolos tcp ip seguridad perimetral"
        ),
    },
    {
        "id_documento": 3,
        "titulo": "Visión artificial con redes convolucionales",
        "autor": "Carla Soria",
        "anio": 2022,
        "texto": (
            "redes convolucionales vision artificial reconocimiento patrones"
        ),
    },
    {
        "id_documento": 4,
        "titulo": "Bases de datos relacionales",
        "autor": "Pedro Ticona",
        "anio": 2023,
        "texto": (
            "bases datos relacionales sql consultas optimizacion indices"
        ),
    },
    {
        "id_documento": 5,
        "titulo": "Recuperación de información",
        "autor": "María Chura",
        "anio": 2024,
        "texto": (
            "recuperacion informacion modelos vectoriales probabilisticos "
            "evaluacion"
        ),
    },
]

CONSULTA = "redes neuronales"


# ============================================================================
# 2. UTILIDAD DE ESCRITURA
# ============================================================================

LINEAS = []


def escribir(texto=""):
    """Acumula una línea de salida."""
    LINEAS.append(texto)


def titulo(texto):
    """Escribe un título de sección."""
    escribir()
    escribir("=" * 78)
    escribir(texto)
    escribir("=" * 78)


def subtitulo(texto):
    """Escribe un subtítulo."""
    escribir()
    escribir("-" * 78)
    escribir(texto)
    escribir("-" * 78)


# ============================================================================
# 3. PASO 1: TEXTO ORIGINAL
# ============================================================================

def paso_texto_original():
    """Muestra los documentos tal como están almacenados."""

    titulo("PASO 1. TEXTO ORIGINAL DE LOS DOCUMENTOS")

    escribir(
        "Cada documento guarda en la columna texto_busqueda_combinado la"
    )
    escribir(
        "concatenación normalizada de sus campos: título, tipo de trabajo,"
    )
    escribir(
        "nivel académico, autor, resumen, palabras clave, año, programa de"
    )
    escribir("postgrado, abstract y keywords.")
    escribir()
    escribir("En este ejemplo, para poder verificar los cálculos a mano,")
    escribir("se usan 5 documentos con textos cortos.")
    escribir()

    for documento in DOCUMENTOS:

        escribir(f"  [d{documento['id_documento']}] {documento['titulo']}")
        escribir(f"       autor: {documento['autor']}   año: {documento['anio']}")
        escribir(f"       texto: {documento['texto']}")
        escribir()

    total = sum(len(d["texto"].split()) for d in DOCUMENTOS)

    escribir(f"  Documentos: {len(DOCUMENTOS)}")
    escribir(f"  Palabras totales (aproximadas): {total}")


# ============================================================================
# 4. PASO 2: PREPROCESAMIENTO
# ============================================================================

def paso_preprocesamiento():
    """Muestra la transformación del texto paso a paso."""

    titulo("PASO 2. PREPROCESAMIENTO")

    escribir("El preprocesamiento es IDÉNTICO para los tres métodos.")
    escribir("Se aplica al texto de los documentos y a la consulta.")
    escribir()
    escribir("ETAPAS:")
    escribir("  2.1 Normalización: minúsculas, sin tildes, sin puntuación.")
    escribir("  2.2 Tokenización: separar en palabras.")
    escribir("  2.3 Stopwords: eliminar palabras vacías.")
    escribir("  2.4 (solo consulta) Reducción morfológica del término.")

    # ------------------------------------------------------------------
    # 2.1 Normalización
    # ------------------------------------------------------------------
    subtitulo("2.1. NORMALIZACIÓN")

    ejemplo = "Redes Neuronales: Aprendizaje Profundo (2020)"

    escribir(f"  Original:       {ejemplo}")
    escribir(f"  Normalizado:    {normalizar_texto(ejemplo)}")
    escribir()
    escribir("  Reglas aplicadas, en este orden:")
    escribir("    1. Descomponer Unicode (NFD) y quitar marcas diacríticas.")
    escribir("       'Neuronales' -> 'Neuronales' (sin cambio de letras)")
    escribir("       'clasificación' -> 'clasificacion'")
    escribir("    2. Convertir a minúsculas.")
    escribir("    3. Reemplazar por espacio todo lo que no sea letra, dígito")
    escribir("       o guion. Se conserva el guion para 'tf-idf' y 'bm25'.")
    escribir("    4. Colapsar espacios repetidos.")

    # ------------------------------------------------------------------
    # 2.2 Tokenización
    # ------------------------------------------------------------------
    subtitulo("2.2. TOKENIZACIÓN")

    escribir("  Se divide por espacios y se descartan los tokens de un")
    escribir("  solo carácter, que no discriminan nada.")
    escribir()

    for documento in DOCUMENTOS:

        normalizado = normalizar_texto(documento["texto"])
        tokens = tokenizar(normalizado)

        escribir(f"  [d{documento['id_documento']}]")
        escribir(f"       normalizado: {normalizado}")
        escribir(f"       tokens ({len(tokens)}): {tokens}")
        escribir()

    # ------------------------------------------------------------------
    # 2.3 Stopwords
    # ------------------------------------------------------------------
    subtitulo("2.3. ELIMINACIÓN DE PALABRAS VACÍAS (STOPWORDS)")

    escribir(f"  Lista de palabras vacías: {len(PALABRAS_VACIAS)} términos.")
    escribir("  Incluye artículos, preposiciones y conectores:")
    escribir("    de, del, la, las, el, los, y, o, no, para, con, sin, ...")
    escribir()
    escribir("  IMPORTANTE para la consulta:")
    escribir("    'y', 'o' y 'no' son palabras vacías, por lo que se eliminan")
    escribir("    del texto indexado y del texto de la consulta en TF-IDF y BM25.")
    escribir("    El motor Booleano las intercepta ANTES de ese paso y las")
    escribir("    interpreta como operadores lógicos (ver paso 4 y paso 9).")
    escribir()

    for documento in DOCUMENTOS:

        procesado = procesar_texto(documento["texto"])

        escribir(
            f"  [d{documento['id_documento']}] {len(procesado)} términos: "
            f"{procesado}"
        )

    # ------------------------------------------------------------------
    # 2.4 Reducción morfológica
    # ------------------------------------------------------------------
    subtitulo("2.4. REDUCCIÓN MORFOLÓGICA (SOLO EN LA CONSULTA)")

    escribir("  Los documentos se indexan con los términos completos.")
    escribir("  La consulta se reduce para alcanzar variantes:")
    escribir()

    for palabra in ("redes", "neuronales", "sistemas", "informacion",
                    "clasificacion", "convolucionales", "datos"):
        escribir(
            f"    {palabra:18} -> {reducir_termino(palabra)}"
        )

    escribir()
    escribir("  Reglas: quita -s, -es (solo tras consonante), -cion,")
    escribir("  -mente, -idad, -ico, -ica, -ivo, -iva.")
    escribir()
    escribir(f"  Consulta original:  {CONSULTA!r}")
    escribir(f"  Términos extraídos: {extraer_terminos_consulta(CONSULTA)}")
    escribir()
    escribir("  OBSERVACIÓN: 'redes' -> 'rede' no es una palabra del español,")
    escribir("  pero sí una raíz ESTABLE. Lo importante no es que la raíz sea")
    escribir("  correcta morfológicamente, sino que todas las formas del mismo")
    escribir("  lexema se reduzcan igual.")


# ============================================================================
# 5. PASO 3: ÍNDICE INVERTIDO
# ============================================================================

def paso_indice():
    """Muestra el índice invertido y las longitudes."""

    titulo("PASO 3. ÍNDICE INVERTIDO Y LONGITUDES")

    escribir("El índice invertido es la estructura central de la recuperación.")
    escribir()
    escribir("  índice[termino] = { id_documento: frecuencia_en_ese_documento }")
    escribir()
    escribir("Es la 'matriz' que se construye UNA sola vez por consulta y se")
    escribir("comparte entre los tres motores, para que la comparación sea")
    escribir("justa: los tres ven exactamente los mismos datos.")
    escribir()

    indice, longitudes = construir_indice_invertido(DOCUMENTOS)

    subtitulo("3.1. LONGITUD DE CADA DOCUMENTO (|d|)")

    for id_documento, longitud in longitudes.items():
        escribir(f"    d{id_documento}: |d| = {longitud} términos")

    total = sum(longitudes.values())
    promedio = total / len(longitudes)

    escribir()
    escribir(f"  Total de términos: {total}")
    escribir(f"  Longitud promedio (avgdl): {promedio:.4f}")

    subtitulo("3.2. ÍNDICE INVERTIDO COMPLETO")

    escribir(f"  Términos distintos: {len(indice)}")
    escribir()

    for termino in sorted(indice):
        postings = indice[termino]
        detalle = ", ".join(
            f"d{id_documento}:{frecuencia}"
            for id_documento, frecuencia in sorted(postings.items())
        )
        escribir(f"    {termino:20} -> {{{detalle}}}")

    subtitulo("3.3. FRECUENCIA DE DOCUMENTO (df) DE CADA TÉRMINO")

    escribir("  df(t) = número de documentos que contienen el término t.")
    escribir("  Es la base del IDF: un término raro pesa más que uno común.")
    escribir()

    for termino in sorted(indice):
        escribir(f"    df({termino:20}) = {len(indice[termino])}")

    return indice, longitudes


# ============================================================================
# 6. PASO 4: MOTOR BOOLEANO
# ============================================================================

def paso_booleano(indice, longitudes):
    """Traza la recuperación booleana."""

    titulo("PASO 4. MOTOR BOOLEANO")

    escribir("El modelo booleano NO produce un ranking: un documento cumple")
    escribir("o no cumple la expresión lógica.")
    escribir()
    escribir("OPERADORES RECONOCIDOS:")
    escribir("    AND  (o Y)   intersección")
    escribir("    OR   (o O)   unión")
    escribir("    NOT  (o NO)  exclusión")
    escribir("    +  &&  |  ||  -   equivalentes simbólicos")
    escribir()
    escribir("OPERADOR POR DEFECTO: OR")
    escribir("  Se usa OR por defecto para que el método devuelva un conjunto")
    escribir("  de tamaño comparable a TF-IDF y BM25. Con AND estricto, la")
    escribir("  mayoría de las consultas devolvería muy pocos documentos y el")
    escribir("  recall sería casi siempre cero, lo que impediría comparar.")
    escribir()
    escribir("IMPORTANTE: el operador por defecto es un PARÁMETRO del motor")
    escribir("Booleano. No afecta a TF-IDF ni a BM25 (ver paso 9).")

    motor = MotorBooleano(DOCUMENTOS)
    motor.indice = indice
    motor.longitudes = longitudes

    subtitulo("4.1. ANÁLISIS DE LA CONSULTA")

    elementos = motor.analizar_consulta(CONSULTA)

    escribir(f"  Consulta: {CONSULTA!r}")
    escribir()

    for tipo, valor in elementos:
        escribir(f"    {tipo:10} {valor}")

    subtitulo("4.2. CONJUNTO DE DOCUMENTOS POR TÉRMINO")

    escribir("  Para cada término se buscan los documentos que lo contienen.")
    escribir("  Se admiten prefijos para cubrir plurales:")
    escribir("  'rede' (de la consulta) alcanza 'redes' (del documento).")
    escribir()

    universo = set(longitudes.keys())

    for tipo, valor in elementos:

        if tipo != "TERMINO":
            continue

        from apps.busqueda.base import obtener_posting_compatible

        postings = obtener_posting_compatible(indice, valor)

        escribir(f"    término {valor!r} -> documentos {sorted(postings)}")

    escribir()
    escribir(f"  Universo de documentos: {sorted(universo)}")

    subtitulo("4.3. EVALUACIÓN DE LA EXPRESIÓN (operador por defecto OR)")

    resultados = motor.buscar(CONSULTA, limite=10, operador_predeterminado="OR")

    escribir("  Al no haber operadores explícitos, se aplica OR entre los")
    escribir("  dos términos:")
    escribir()
    escribir("    {d1, d2, d3}  UNION  {d1}  =  {d1, d2, d3}")
    escribir()
    escribir("  RESULTADO (ordenado por cantidad de términos coincidentes):")
    escribir()

    for resultado in resultados:

        escribir(
            f"    posición {resultado['posicion']}: d{resultado['id_documento']} "
            f"puntaje={resultado['puntaje']}"
        )
        escribir(f"       {resultado['titulo']}")
        escribir(f"       {resultado['detalle']}")

    subtitulo("4.4. LA MISMA CONSULTA CON OPERADORES EXPLÍCITOS")

    for consulta_variante in (
        "redes y neuronales",
        "redes o neuronales",
        "redes no neuronales",
    ):

        variante = motor.buscar(
            consulta_variante,
            limite=10,
            operador_predeterminado="OR",
        )

        ids = [r["id_documento"] for r in variante]

        escribir(f"  {consulta_variante!r}")
        escribir(f"      elementos: {motor.analizar_consulta(consulta_variante)}")
        escribir(f"      documentos recuperados: {ids}")
        escribir()

    escribir("  OBSERVACIÓN CLAVE:")
    escribir("    'redes y neuronales' -> solo d1, porque AND exige que el")
    escribir("    documento contenga AMBOS términos.")
    escribir("    'redes no neuronales' -> d2 y d3 (tienen 'redes' pero no")
    escribir("    'neuronales').")

    subtitulo("4.5. CÓMO SE ORDENA SI NO HAY RANKING")

    escribir("  El modelo booleano no define un orden. Para poder mostrar una")
    escribir("  columna utilizable, se ordena por:")
    escribir()
    escribir("    1. Cantidad de términos de la consulta presentes (mayor a menor).")
    escribir("    2. A igual cantidad, COBERTURA del documento:")
    escribir("         cobertura = coincidencias / |d|")
    escribir("       Un documento corto que contiene ambos términos es más")
    escribir("       específico que uno largo.")
    escribir("    3. Identificador, para que el orden sea determinista.")
    escribir()
    escribir("  El puntaje mostrado es la cantidad de términos coincidentes.")
    escribir("  La cobertura aparece en el detalle (tooltip en la interfaz).")


# ============================================================================
# 7. PASO 5: TF-IDF
# ============================================================================

def paso_tfidf(indice, longitudes):
    """Traza la recuperación TF-IDF con todos los valores intermedios."""

    titulo("PASO 5. MOTOR TF-IDF")

    escribir("FÓRMULAS:")
    escribir()
    escribir("  tf(t,d)   = f(t,d) / |d|")
    escribir("  idf(t)    = ln( (N + 1) / (df(t) + 1) ) + 1")
    escribir("  peso      = tf * idf")
    escribir("  sim(q,d)  = (q · d) / (|q| * |d|)      (similitud coseno)")
    escribir()
    escribir("  N = número de documentos del repositorio.")

    motor = MotorTFIDF(DOCUMENTOS)
    motor.indice = indice
    motor.longitudes = longitudes

    terminos = extraer_terminos_consulta(CONSULTA)

    subtitulo("5.1. IDF DE CADA TÉRMINO DE LA CONSULTA")

    escribir(f"  N = {motor.total_documentos}")
    escribir()

    idf_por_termino = {}

    for termino in terminos:

        idf = motor.calcular_idf(termino)
        idf_por_termino[termino] = idf

        from apps.busqueda.base import obtener_posting_compatible

        df = len(obtener_posting_compatible(indice, termino))

        escribir(f"  {termino!r}")
        escribir(f"      df = {df}")
        escribir(f"      idf = ln(({motor.total_documentos} + 1) / ({df} + 1)) + 1")
        escribir(f"          = ln({(motor.total_documentos + 1) / (df + 1):.6f}) + 1")
        escribir(f"          = {math.log((motor.total_documentos + 1) / (df + 1)):.6f} + 1")
        escribir(f"          = {idf:.6f}")
        escribir()

    subtitulo("5.2. PESO TF-IDF DE CADA TÉRMINO EN CADA DOCUMENTO")

    from apps.busqueda.base import obtener_posting_compatible

    pesos = {}

    for termino in terminos:

        idf = idf_por_termino[termino]
        postings = obtener_posting_compatible(indice, termino)

        escribir(f"  Término {termino!r} (idf = {idf:.6f}):")

        for id_documento, frecuencia in sorted(postings.items()):

            longitud = longitudes[id_documento]
            tf = frecuencia / longitud
            peso = tf * idf

            pesos[(termino, id_documento)] = peso

            escribir(
                f"      d{id_documento}: f={frecuencia}, |d|={longitud}, "
                f"tf={frecuencia}/{longitud}={tf:.6f}, "
                f"peso={tf:.6f}*{idf:.6f}={peso:.6f}"
            )

        escribir()

    subtitulo("5.3. NORMA DEL VECTOR DE LA CONSULTA")

    norma_consulta = math.sqrt(sum(idf ** 2 for idf in idf_por_termino.values()))

    escribir("  El peso de cada término en la consulta es su idf.")
    escribir()
    escribir("  |q| = sqrt(" + " + ".join(
        f"{idf:.6f}^2" for idf in idf_por_termino.values()
    ) + ")")
    escribir(f"      = sqrt({sum(i ** 2 for i in idf_por_termino.values()):.6f})")
    escribir(f"      = {norma_consulta:.6f}")

    subtitulo("5.4. SIMILITUD COSENO")

    resultados = motor.buscar(CONSULTA, limite=10)

    for resultado in resultados:

        id_documento = resultado["id_documento"]

        escribir(f"  d{id_documento} ({resultado['titulo']})")

        escalar = 0.0

        for termino in terminos:

            peso = pesos.get((termino, id_documento), 0.0)
            idf = idf_por_termino[termino]

            if peso:
                escribir(
                    f"      contribución de {termino!r}: "
                    f"idf * peso = {idf:.6f} * {peso:.6f} = {idf * peso:.6f}"
                )
                escalar += idf * peso

        # Norma del vector del documento: se calcula sobre TODOS sus
        # términos, no solo sobre los de la consulta. Es la definición
        # correcta de |d| para la similitud coseno.
        norma_completa = 0.0

        for postings in indice.values():

            frecuencia = postings.get(id_documento)

            if not frecuencia:
                continue

            idf_indice = math.log(
                (motor.total_documentos + 1) / (len(postings) + 1)
            ) + 1

            tf = frecuencia / longitudes[id_documento]

            norma_completa += (tf * idf_indice) ** 2

        norma_completa = math.sqrt(norma_completa)

        escribir(f"      producto escalar = {escalar:.6f}")
        escribir(f"      |d| (norma del vector) = {norma_completa:.6f}")
        escribir(f"      |q| = {norma_consulta:.6f}")
        escribir(
            f"      sim = {escalar:.6f} / ({norma_consulta:.6f} * "
            f"{norma_completa:.6f})"
        )
        escribir(f"          = {resultado['puntaje']:.6f}")
        escribir()

    subtitulo("5.5. ORDEN FINAL")

    for resultado in resultados:
        escribir(
            f"    posición {resultado['posicion']}: "
            f"d{resultado['id_documento']} sim={resultado['puntaje']:.6f}"
        )


# ============================================================================
# 8. PASO 6: BM25
# ============================================================================

def paso_bm25(indice, longitudes):
    """Traza la recuperación BM25 con todos los valores intermedios."""

    titulo("PASO 6. MOTOR BM25")

    escribir("FÓRMULA:")
    escribir()
    escribir("                f(t,d) * (k1 + 1)")
    escribir("  BM25 = Σ idf * ------------------------------------------")
    escribir("                f(t,d) + k1 * (1 - b + b * |d| / avgdl)")
    escribir()
    escribir("  idf(t) = ln( (N - df + 0.5) / (df + 0.5) + 1 )")
    escribir()
    escribir("  PARÁMETROS: k1 = 1.5, b = 0.75")
    escribir("  (valores clásicos de Robertson y Zaragoza)")

    motor = MotorBM25(DOCUMENTOS, k1=1.5, b=0.75)
    motor.indice = indice
    motor.longitudes = longitudes

    terminos = extraer_terminos_consulta(CONSULTA)

    subtitulo("6.1. PARÁMETROS DEL CORPUS")

    escribir(f"  N = {motor.total_documentos}")
    escribir(f"  avgdl = {motor.longitud_promedio:.6f}")
    escribir(f"  k1 = {motor.k1}")
    escribir(f"  b  = {motor.b}")

    subtitulo("6.2. IDF DE CADA TÉRMINO")

    idf_por_termino = {}

    from apps.busqueda.base import obtener_posting_compatible

    for termino in terminos:

        df = len(obtener_posting_compatible(indice, termino))
        idf = motor.calcular_idf(termino)
        idf_por_termino[termino] = idf

        escribir(f"  {termino!r}")
        escribir(f"      df = {df}")
        escribir(
            f"      idf = ln(({motor.total_documentos} - {df} + 0.5) / "
            f"({df} + 0.5) + 1)"
        )
        escribir(
            f"          = ln({(motor.total_documentos - df + 0.5) / (df + 0.5):.6f} + 1)"
        )
        escribir(f"          = {idf:.6f}")
        escribir()
        escribir("      NOTA: se suma 1 dentro del logaritmo para evitar IDF")
        escribir("      negativos cuando un término aparece en más de la mitad")
        escribir("      del repositorio.")
        escribir()

    subtitulo("6.3. CONTRIBUCIÓN DE CADA TÉRMINO EN CADA DOCUMENTO")

    for termino in terminos:

        postings = obtener_posting_compatible(indice, termino)
        idf = idf_por_termino[termino]

        escribir(f"  Término {termino!r} (idf = {idf:.6f}):")

        for id_documento, frecuencia in sorted(postings.items()):

            longitud = longitudes[id_documento]

            factor = (
                frecuencia * (motor.k1 + 1.0)
                / (
                    frecuencia
                    + motor.k1 * (
                        1.0 - motor.b
                        + motor.b * (longitud / motor.longitud_promedio)
                    )
                )
            )

            aporte = idf * factor

            escribir(
                f"      d{id_documento}: f={frecuencia}, |d|={longitud}, "
                f"avgdl={motor.longitud_promedio:.2f}"
            )
            escribir(
                f"          normalización = 1 - {motor.b} + {motor.b} * "
                f"({longitud}/{motor.longitud_promedio:.2f})"
            )
            escribir(
                f"                        = {1 - motor.b + motor.b * (longitud / motor.longitud_promedio):.6f}"
            )
            escribir(
                f"          factor = ({frecuencia} * {motor.k1 + 1}) / "
                f"({frecuencia} + {motor.k1} * "
                f"{1 - motor.b + motor.b * (longitud / motor.longitud_promedio):.6f})"
            )
            escribir(f"                 = {factor:.6f}")
            escribir(f"          aporte = {idf:.6f} * {factor:.6f} = {aporte:.6f}")

        escribir()

    subtitulo("6.4. PUNTAJE TOTAL POR DOCUMENTO")

    resultados = motor.buscar(CONSULTA, limite=10)

    for resultado in resultados:
        escribir(
            f"    d{resultado['id_documento']}: {resultado['puntaje']:.6f}"
        )

    subtitulo("6.5. COMPARACIÓN CON TF-IDF")

    escribir("  BM25 se diferencia de TF-IDF en dos puntos:")
    escribir()
    escribir("    1. SATURACIÓN DE LA FRECUENCIA.")
    escribir("       En TF-IDF, duplicar la frecuencia duplica el peso.")
    escribir("       En BM25, pasar de 1 a 2 apariciones importa mucho;")
    escribir("       de 10 a 11, casi nada. El factor f/(f + k1*...) tiende")
    escribir("       a k1+1 cuando f crece.")
    escribir()
    escribir("    2. NORMALIZACIÓN SUAVE POR LONGITUD.")
    escribir("       TF-IDF divide directamente por |d|. BM25 aplica")
    escribir("       (1 - b + b*|d|/avgdl), que penaliza los documentos largos")
    escribir("       de forma gradual, no proporcional.")


# ============================================================================
# 9. PASO 7: MÉTRICAS
# ============================================================================

def paso_metricas():
    """Traza el cálculo de precisión, recall y F1."""

    titulo("PASO 7. CÁLCULO DE MÉTRICAS")

    escribir("Se necesita un juicio humano de relevancia por documento.")
    escribir("En el prototipo, el usuario asigna un valor de 1 a 10 y se")
    escribir("considera RELEVANTE si es mayor o igual al umbral (por defecto 7).")

    subtitulo("7.1. JUICIOS DEL USUARIO (escala 1 a 10, umbral 7)")

    juicios = {
        1: 9,   # redes neuronales para clasificación -> muy relevante
        2: 2,   # redes de computadoras -> nada relevante
        3: 8,   # visión artificial con redes -> relevante
        4: 1,   # bases de datos -> nada relevante
        5: 3,   # recuperación de información -> poco relevante
    }

    for id_documento, relevancia in juicios.items():
        marca = "RELEVANTE" if relevancia >= 7 else "no relevante"
        escribir(f"    d{id_documento}: juicio={relevancia}  -> {marca}")

    relevantes = {d for d, r in juicios.items() if r >= 7}

    escribir()
    escribir(f"  Conjunto relevante (Rel) = {sorted(relevantes)}")

    subtitulo("7.2. CONJUNTOS RECUPERADOS POR CADA MÉTODO")

    motor_booleano = MotorBooleano(DOCUMENTOS)
    motor_tfidf = MotorTFIDF(DOCUMENTOS)
    motor_bm25 = MotorBM25(DOCUMENTOS)

    indice, longitudes = construir_indice_invertido(DOCUMENTOS)

    for motor in (motor_booleano, motor_tfidf, motor_bm25):
        motor.indice = indice
        motor.longitudes = longitudes

    recuperados = {
        "BOOLEANO": [
            r["id_documento"]
            for r in motor_booleano.buscar(CONSULTA, limite=10,
                                           operador_predeterminado="OR")
        ],
        "TFIDF": [
            r["id_documento"]
            for r in motor_tfidf.buscar(CONSULTA, limite=10)
        ],
        "BM25": [
            r["id_documento"]
            for r in motor_bm25.buscar(CONSULTA, limite=10)
        ],
    }

    for metodo, ids in recuperados.items():
        escribir(f"    {metodo:9} R = {sorted(ids)}")

    subtitulo("7.3. VERDADEROS POSITIVOS, FALSOS POSITIVOS Y FALSOS NEGATIVOS")

    escribir("  VP = recuperados que son relevantes.")
    escribir("  FP = recuperados que NO son relevantes.")
    escribir("  FN = relevantes que NO fueron recuperados.")
    escribir()

    metricas = {}

    for metodo, ids in recuperados.items():

        conteos = calcular_conteos(ids, juicios, umbral=7)

        precision = calcular_precision(
            conteos["verdaderos_positivos"],
            conteos["falsos_positivos"],
        )

        recall = calcular_recall(
            conteos["verdaderos_positivos"],
            conteos["falsos_negativos"],
        )

        f1 = calcular_f1(precision, recall)

        metricas[metodo] = {
            "conteos": conteos,
            "precision": precision,
            "recall": recall,
            "f1": f1,
        }

        conjunto_recuperado = set(ids)

        vp = sorted(conjunto_recuperado & relevantes)
        fp = sorted(conjunto_recuperado - relevantes)
        fn = sorted(relevantes - conjunto_recuperado)

        escribir(f"  {metodo}")
        escribir(f"      VP = {vp}  -> {len(vp)}")
        escribir(f"      FP = {fp}  -> {len(fp)}")
        escribir(f"      FN = {fn}  -> {len(fn)}")
        escribir()
        escribir(f"      Precisión = VP / (VP + FP) = {len(vp)} / ({len(vp)} + {len(fp)})")
        escribir(f"                = {precision:.6f}" if precision is not None else "                = no calculable")
        escribir()

        if recall is not None:
            escribir(f"      Recall    = VP / (VP + FN) = {len(vp)} / ({len(vp)} + {len(fn)})")
            escribir(f"                = {recall:.6f}")
        else:
            escribir("      Recall    = no calculable (no hay relevantes conocidos)")

        escribir()

        if f1 is not None:
            escribir("      F1        = 2 * P * R / (P + R)")
            escribir(
                f"                = 2 * {precision:.6f} * {recall:.6f} / "
                f"({precision:.6f} + {recall:.6f})"
            )
            escribir(f"                = {f1:.6f}")
        else:
            escribir("      F1        = no calculable (falta P o R)")

        escribir()

    subtitulo("7.4. RESUMEN")

    escribir(f"    {'Método':10} {'P':>10} {'R':>10} {'F1':>10}")

    for metodo, datos in metricas.items():
        p = f"{datos['precision']:.4f}" if datos["precision"] is not None else "—"
        r = f"{datos['recall']:.4f}" if datos["recall"] is not None else "—"
        f = f"{datos['f1']:.4f}" if datos["f1"] is not None else "—"
        escribir(f"    {metodo:10} {p:>10} {r:>10} {f:>10}")

    subtitulo("7.5. MEDIA MACRO")

    escribir("  Cada CONSULTA aporta un dato al promedio, no cada documento.")
    escribir("  Con una sola consulta, el promedio es el valor de esa consulta.")
    escribir()
    escribir("  Con varias consultas, por ejemplo 3 consultas con F1 de BM25:")
    escribir("    0.80, 0.67, 0.75  ->  media = (0.80 + 0.67 + 0.75) / 3 = 0.74")
    escribir()
    escribir("  El recall y el F1 solo promedian las consultas en las que son")
    escribir("  calculables. Si en una consulta no hubo relevantes conocidos,")
    escribir("  esa consulta no entra en el promedio de recall (no se cuenta")
    escribir("  como cero, porque el problema es del conjunto de evaluación).")

    return metricas


# ============================================================================
# 10. PASO 8: ESTADÍSTICA
# ============================================================================

def paso_estadistica():
    """Traza el contraste estadístico de la hipótesis."""

    titulo("PASO 8. CONTRASTE ESTADÍSTICO DE LA HIPÓTESIS")

    escribir("HIPÓTESIS:")
    escribir("  'BM25 presenta una efectividad superior a Booleano y TF-IDF'")
    escribir()
    escribir("UNIDAD DE ANÁLISIS: la CONSULTA.")
    escribir("  Si se usara el documento, los datos no serían independientes")
    escribir("  (el mismo documento aparece en los tres métodos) y la prueba")
    escribir("  estadística no sería válida.")
    escribir()
    escribir("DISEÑO: medidas repetidas. Los tres métodos se aplican sobre")
    escribir("las mismas consultas y el mismo repositorio.")

    subtitulo("8.1. DATOS DE EJEMPLO (F1 de 8 consultas por método)")

    valores = {
        "BOOLEANO": [0.30, 0.42, 0.38, 0.35, 0.40, 0.28, 0.45, 0.33],
        "TFIDF": [0.48, 0.55, 0.52, 0.50, 0.53, 0.45, 0.58, 0.51],
        "BM25": [0.72, 0.80, 0.76, 0.78, 0.81, 0.70, 0.85, 0.74],
    }

    escribir(f"    {'Consulta':10} {'Booleano':>10} {'TF-IDF':>10} {'BM25':>10}")

    for indice_consulta in range(len(valores["BM25"])):
        escribir(
            f"    {indice_consulta + 1:<10} "
            f"{valores['BOOLEANO'][indice_consulta]:>10.2f} "
            f"{valores['TFIDF'][indice_consulta]:>10.2f} "
            f"{valores['BM25'][indice_consulta]:>10.2f}"
        )

    subtitulo("8.2. PRUEBA DE FRIEDMAN")

    escribir("  H0: los tres métodos tienen el mismo desempeño medio.")
    escribir("  H1: al menos uno difiere.")
    escribir()
    escribir("  POR QUÉ FRIEDMAN Y NO ANOVA:")
    escribir("    Las métricas están acotadas en [0, 1] y con 20 a 50 consultas")
    escribir("    no se puede suponer normalidad. Friedman es no paramétrico.")
    escribir()

    friedman = prueba_friedman(valores)

    escribir(f"  Estadístico chi-cuadrado = {friedman['estadistico']:.6f}")
    escribir(f"  Grados de libertad       = {friedman['gl']}")
    escribir(f"  n (consultas)            = {friedman['n']}")
    escribir(f"  p-valor                  = {friedman['p_valor']:.8f}")
    escribir(f"  alpha                    = {friedman['alfa']}")
    escribir()
    escribir(
        "  RESULTADO: "
        + (
            "diferencia significativa (p < alpha)"
            if friedman["significativo"]
            else "sin diferencia significativa"
        )
    )

    subtitulo("8.3. WILCOXON POR PARES")

    escribir("  Solo se ejecuta si Friedman resultó significativo.")
    escribir("  Compara cada par de métodos, consulta por consulta.")
    escribir()

    comparaciones = []

    for metodo_a, metodo_b in (
        ("BM25", "TFIDF"),
        ("BM25", "BOOLEANO"),
        ("TFIDF", "BOOLEANO"),
    ):

        comparacion = prueba_wilcoxon(
            metodo_a, metodo_b, valores[metodo_a], valores[metodo_b]
        )

        comparaciones.append(comparacion)

        escribir(f"  {metodo_a} vs {metodo_b}")
        escribir(f"      n = {comparacion['n']}")
        escribir(f"      estadístico W = {comparacion['estadistico']:.6f}")
        escribir(f"      p-valor = {comparacion['p_valor']:.8f}")
        escribir(
            f"      diferencia media = {comparacion['diferencia_media']:.6f}"
        )
        escribir()

    subtitulo("8.4. AJUSTE DE HOLM-BONFERRONI")

    escribir("  Al hacer 3 pruebas simultáneas, el riesgo de falso positivo")
    escribir("  se multiplica. Holm-Bonferroni lo controla sin ser tan")
    escribir("  conservador como Bonferroni simple.")
    escribir()
    escribir("  PROCEDIMIENTO:")
    escribir("    1. Ordenar los p-valores de menor a mayor.")
    escribir("    2. Multiplicar el i-ésimo por (m - i), con i desde 0.")
    escribir("    3. Retropropagar el máximo, para que el ajuste sea monotónico.")
    escribir("    4. Truncar en 1.")
    escribir()

    p_valores = [c["p_valor"] for c in comparaciones]
    ajustados = ajuste_holm(p_valores)

    escribir(f"  p-valores originales: {[round(p, 8) for p in p_valores]}")
    escribir(f"  p-valores ajustados:  {[round(p, 8) for p in ajustados]}")
    escribir()

    for comparacion, ajustado in zip(comparaciones, ajustados):
        escribir(
            f"    {comparacion['metodo_a']} vs {comparacion['metodo_b']}: "
            f"p ajustado = {ajustado:.8f} -> "
            + ("significativa" if ajustado < 0.05 else "no significativa")
        )

    subtitulo("8.5. INTERPRETACIÓN")

    escribir("  La interpretación automática del panel es ORIENTATIVA.")
    escribir("  La redacción final corresponde al investigador y debe")
    escribir("  acompañarse del tamaño del efecto y del contexto.")
    escribir()
    escribir("  Con estos datos:")
    escribir("    - Friedman es significativo: los métodos no rinden igual.")
    escribir("    - Wilcoxon confirma que BM25 supera a TF-IDF y a Booleano.")
    escribir("    - El orden observado es BM25 > TF-IDF > Booleano, que")
    escribir("      coincide con la hipótesis planteada.")

    subtitulo("8.6. ADVERTENCIA SOBRE EL TAMAÑO DE LA MUESTRA")

    escribir("  Con menos de 5 consultas, el contraste no es interpretable.")
    escribir("  Con pocas consultas, el p-valor de Wilcoxon pierde potencia.")
    escribir("  Se recomienda un mínimo de 20 a 30 consultas con juicios de")
    escribir("  relevancia para que el resultado sea defendible ante el jurado.")


# ============================================================================
# 11. PASO 9: EL OPERADOR Y LOS TRES MÉTODOS
# ============================================================================

def paso_operador_y_metodos(indice, longitudes):
    """Aclara el alcance del operador booleano."""

    titulo("PASO 9. ALCANCE DEL OPERADOR BOOLEANO")

    escribir("PREGUNTA FRECUENTE:")
    escribir("  ¿El operador booleano de la interfaz afecta a TF-IDF y BM25?")
    escribir()
    escribir("RESPUESTA: NO.")
    escribir()
    escribir("  El operador es un PARÁMETRO EXCLUSIVO del motor Booleano.")
    escribir("  TF-IDF y BM25 no son modelos booleanos: no aceptan ni")
    escribir("  entienden expresiones lógicas. Reciben una lista de términos")
    escribir("  y calculan un puntaje continuo para cada documento.")
    escribir()

    motor_booleano = MotorBooleano(DOCUMENTOS)
    motor_tfidf = MotorTFIDF(DOCUMENTOS)
    motor_bm25 = MotorBM25(DOCUMENTOS)

    for motor in (motor_booleano, motor_tfidf, motor_bm25):
        motor.indice = indice
        motor.longitudes = longitudes

    subtitulo("9.1. DEMOSTRACIÓN: MISMA CONSULTA, CUATRO FORMAS")

    consultas = [
        "redes neuronales",
        "redes y neuronales",
        "redes o neuronales",
        "redes no neuronales",
    ]

    for consulta in consultas:

        escribir(f"  Consulta: {consulta!r}")

        ids_booleano = [
            r["id_documento"]
            for r in motor_booleano.buscar(consulta, limite=10,
                                           operador_predeterminado="OR")
        ]

        ids_tfidf = [
            r["id_documento"]
            for r in motor_tfidf.buscar(consulta, limite=10)
        ]

        ids_bm25 = [
            r["id_documento"]
            for r in motor_bm25.buscar(consulta, limite=10)
        ]

        escribir(f"      BOOLEANO -> {sorted(ids_booleano)}")
        escribir(f"      TFIDF    -> {sorted(ids_tfidf)}")
        escribir(f"      BM25     -> {sorted(ids_bm25)}")
        escribir()

    subtitulo("9.2. POR QUÉ TF-IDF Y BM25 NO CAMBIAN")

    escribir("  Porque en su preprocesamiento 'y', 'o' y 'no' son PALABRAS")
    escribir("  VACÍAS y se eliminan antes de calcular:")
    escribir()
    escribir("    procesar_texto('redes y neuronales')  -> ['redes', 'neuronales']")
    escribir("    procesar_texto('redes o neuronales')  -> ['redes', 'neuronales']")
    escribir("    procesar_texto('redes no neuronales') -> ['redes', 'neuronales']")
    escribir()
    escribir("  Las tres consultas producen la misma lista de términos, por")
    escribir("  lo que TF-IDF y BM25 devuelven exactamente el mismo resultado.")
    escribir()
    escribir("  El motor Booleano, en cambio, intercepta esas palabras ANTES")
    escribir("  de eliminarlas como stopwords, porque las reconoce como")
    escribir("  operadores.")

    subtitulo("9.3. CONSECUENCIA METODOLÓGICA")

    escribir("  Para la comparación de la tesis esto es CORRECTO y además")
    escribir("  necesario:")
    escribir()
    escribir("    - Cada método debe operar según su propia definición.")
    escribir("    - El Booleano es un modelo de conjuntos: cumple o no cumple.")
    escribir("    - TF-IDF y BM25 son modelos de ranking: puntúan y ordenan.")
    escribir()
    escribir("  Comparar los tres con la misma consulta es válido porque todos")
    escribir("  parten del MISMO preprocesamiento y del MISMO índice.")
    escribir("  La única diferencia es el modelo de ranking, que es")
    escribir("  precisamente lo que la tesis evalúa.")


# ============================================================================
# 12. EJECUCIÓN
# ============================================================================

def main():
    """Genera el documento de traza completo."""

    paso_texto_original()
    paso_preprocesamiento()

    indice, longitudes = construir_indice_invertido(DOCUMENTOS)

    paso_indice()
    paso_booleano(indice, longitudes)
    paso_tfidf(indice, longitudes)
    paso_bm25(indice, longitudes)
    paso_metricas()
    paso_estadistica()
    paso_operador_y_metodos(indice, longitudes)

    titulo("FIN DE LA TRAZA")

    texto = "\n".join(LINEAS)

    ruta_salida = Path(__file__).resolve().parent / "sprint03" / "salida_traza.txt"

    ruta_salida.parent.mkdir(parents=True, exist_ok=True)
    ruta_salida.write_text(texto, encoding="utf-8")

    print(texto)

    print()
    print(f"[OK] Traza guardada en: {ruta_salida}")


if __name__ == "__main__":
    main()
