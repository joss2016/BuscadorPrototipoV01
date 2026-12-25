"""
===============================================================================
PROYECTO: Prototipo de búsqueda de trabajos de grado
SISTEMA: Comparación de los métodos Booleano, TF-IDF y BM25
BASE DE DATOS: tesis_busquedav01

ARCHIVO: apps/evaluacion/estadistica.py
MÓDULO: Contraste estadístico de la hipótesis
VERSIÓN: 1.0
FECHA: 10/12/2026

DESCRIPCIÓN:
    Implementa el contraste estadístico de la hipótesis de la tesis:

        "El método BM25 presenta una efectividad superior (medida a
        través de precisión, recall y F1) en comparación con los
        métodos Booleano y TF-IDF."

DISEÑO EXPERIMENTAL:

    - Unidad de análisis: la CONSULTA (no el documento).
      Cada consulta aporta un valor de precisión, uno de recall y uno
      de F1 por cada método.

    - Diseño de medidas repetidas: los tres métodos se aplican sobre
      las MISMAS consultas y el MISMO repositorio. Las muestras no son
      independientes.

PRUEBAS UTILIZADAS:

    1. FRIEDMAN
       Prueba no paramétrica para medidas repetidas con tres o más
       condiciones. Contrasta si existe alguna diferencia entre los
       tres métodos.

       ¿Por qué no ANOVA de medidas repetidas?
           Las métricas (precisión, recall, F1) están acotadas en
           [0, 1] y su distribución en muestras pequeñas (20 a 50
           consultas) no puede suponerse normal. Friedman no exige
           normalidad. Como el tribunal preguntará por esto, queda
           documentado aquí.

    2. WILCOXON (rangos con signo)
       Solo se ejecuta si Friedman encuentra diferencias significativas.
       Compara los métodos por pares para localizar dónde está la
       diferencia:
           BM25 vs TF-IDF
           BM25 vs Booleano
           TF-IDF vs Booleano

    3. AJUSTE POR COMPARACIONES MÚLTIPLES
       Con tres comparaciones por pares, el riesgo de falso positivo se
       multiplica. Se aplica la corrección de Holm-Bonferroni, que es
       más potente que Bonferroni clásico.

NIVEL DE SIGNIFICACIÓN:
    α = 0.05. Un p-valor < 0.05 se considera evidencia de diferencia.

LIMITACIÓN DOCUMENTADA:
    Con pocas consultas (< 10) el p-valor aproximado de Wilcoxon por
    muestreo exacto pierde potencia. Los resultados deben interpretarse
    junto con el tamaño del efecto, no solo con la significación.

DEPENDENCIAS:
    - scipy.stats: friedmanchisquare, wilcoxon

IMPORTANTE:
    Este módulo NO decide la hipótesis por sí solo: entrega los valores
    para que el investigador los redacte. la función interpretar()
    ofrece un texto orientativo, claramente marcado como tal.
===============================================================================
"""

import math

from apps.evaluacion.metricas import METODOS, obtener_valores_por_metodo


# ============================================================================
# 1. CONSTANTES
# ============================================================================

NIVEL_SIGNIFICACION = 0.05

# Comparaciones por pares relevantes para la hipótesis.
PARES_COMPARACION = (
    ("BM25", "TFIDF"),
    ("BM25", "BOOLEANO"),
    ("TFIDF", "BOOLEANO"),
)

# Número mínimo de consultas para considerar el contraste interpretable.
MINIMO_CONSULTAS = 5


# ============================================================================
# 2. PRUEBA DE FRIEDMAN
# ============================================================================

def prueba_friedman(valores_por_metodo):
    """
    Ejecuta la prueba de Friedman con la hipótesis nula:

        H0: los tres métodos tienen el mismo desempeño medio.
        H1: al menos un método difiere de los demás.

    ENTRADA:
        valores_por_metodo: dict { metodo: [valores] } con la misma
                            cantidad de valores por método.

    SALIDA:
        Diccionario:
        {
            "calculable": bool,
            "motivo": str (si no es calculable),
            "estadistico": float,
            "gl": int,
            "p_valor": float,
            "n": int,
            "significativo": bool,
        }

    CRITERIOS:
        - Requiere al menos 3 grupos con la misma cantidad de datos.
        - Requiere un mínimo de consultas (MINIMO_CONSULTAS).
        - Descarta los valores None antes de comparar.
    """

    from scipy.stats import friedmanchisquare

    metodos = [metodo for metodo in METODOS if metodo in valores_por_metodo]

    listas = [list(valores_por_metodo[metodo]) for metodo in metodos]

    cantidad = min((len(lista) for lista in listas), default=0)

    if cantidad < MINIMO_CONSULTAS:
        return {
            "calculable": False,
            "motivo": (
                f"Se necesitan al menos {MINIMO_CONSULTAS} consultas "
                f"evaluadas con resultados en los tres métodos. "
                f"Actualmente hay {cantidad}."
            ),
            "n": cantidad,
            "significativo": False,
        }

    # ------------------------------------------------------------------------
    # VALIDACIÓN DE VARIACIÓN (CORREGIDA)
    #
    # Friedman requiere que exista variación en las personas (consultas).
    # El caso no calculable es cuando TODAS las observaciones de las tres
    # condiciones son idénticas (por ejemplo, todo 0 o todo 1), porque en
    # ese caso scipy devuelve NaN.
    #
    # Corregido: antes se declaraba no calculable cuando cada método era
    # constante, aunque sus valores fueran distintos entre sí (por ejemplo
    # Booleano=0.1, TF-IDF=0.5, BM25=0.9 en todas las consultas). En ese
    # caso SÍ hay diferencia y Friedman la detecta (chi2=10, p=0.00674).
    # ------------------------------------------------------------------------
    todas = [valor for lista in listas for valor in lista[:cantidad]]

    if all(abs(valor - todas[0]) < 1e-12 for valor in todas):
        return {
            "calculable": False,
            "motivo": (
                "Todos los valores son idénticos; no hay variación que "
                "analizar."
            ),
            "n": cantidad,
            "significativo": False,
        }

    # Si no hay variación ENTRE métodos en cada consulta (los tres
    # métodos dan lo mismo en todas las consultas), no hay diferencia.
    hay_diferencia_entre_metodos = any(
        any(abs(lista[i] - listas[0][i]) > 1e-12 for lista in listas[1:])
        for i in range(cantidad)
    )

    if not hay_diferencia_entre_metodos:
        return {
            "calculable": False,
            "motivo": (
                "Los tres métodos producen los mismos valores en todas "
                "las consultas; no hay diferencia que analizar."
            ),
            "n": cantidad,
            "significativo": False,
        }

    try:
        estadistico, p_valor = friedmanchisquare(
            *[lista[:cantidad] for lista in listas]
        )
    except ValueError:
        return {
            "calculable": False,
            "motivo": "No fue posible calcular la prueba con estos datos.",
            "n": cantidad,
            "significativo": False,
        }

    if math.isnan(estadistico) or math.isnan(p_valor):
        return {
            "calculable": False,
            "motivo": (
                "La prueba produjo un estadístico no válido (posible "
                "falta de variación entre consultas)."
            ),
            "n": cantidad,
            "significativo": False,
        }

    return {
        "calculable": True,
        "metodo": "Friedman",
        "metodos": metodos,
        "estadistico": float(estadistico),
        "gl": len(metodos) - 1,
        "p_valor": float(p_valor),
        "n": cantidad,
        "significativo": bool(p_valor < NIVEL_SIGNIFICACION),
        "alfa": NIVEL_SIGNIFICACION,
    }


# ============================================================================
# 3. PRUEBA DE WILCOXON POR PARES
# ============================================================================

def prueba_wilcoxon(metodo_a, metodo_b, valores_a, valores_b):
    """
    Ejecuta la prueba de Wilcoxon para dos métodos emparejados.

    ENTRADA:
        metodo_a, metodo_b: nombres de los métodos.
        valores_a, valores_b: listas paralelas (misma consulta).

    SALIDA:
        Diccionario con:
            metodo_a, metodo_b, n, estadistico, p_valor, diferencia_media.

    HIPÓTESIS:
        H0: la distribución de las diferencias es simétrica respecto de 0
            (no hay diferencia sistemática entre ambos métodos).
        H1: hay diferencia.
    """

    from scipy.stats import wilcoxon

    cantidad = min(len(valores_a), len(valores_b))

    a = list(valores_a[:cantidad])
    b = list(valores_b[:cantidad])

    diferencias = [valor_a - valor_b for valor_a, valor_b in zip(a, b)]

    if cantidad < MINIMO_CONSULTAS:
        return {
            "metodo_a": metodo_a,
            "metodo_b": metodo_b,
            "n": cantidad,
            "calculable": False,
            "motivo": "Muestra insuficiente.",
        }

    if all(abs(diferencia) < 1e-12 for diferencia in diferencias):
        return {
            "metodo_a": metodo_a,
            "metodo_b": metodo_b,
            "n": cantidad,
            "calculable": True,
            "estadistico": 0.0,
            "p_valor": 1.0,
            "diferencia_media": 0.0,
            "significativo": False,
            "motivo": "No hay diferencias entre las dos muestras.",
        }

    try:

        estadistico, p_valor = wilcoxon(a, b)

    except ValueError:

        # Ocurre con muestras muy pequeñas o todas las diferencias nulas.
        return {
            "metodo_a": metodo_a,
            "metodo_b": metodo_b,
            "n": cantidad,
            "calculable": False,
            "motivo": "No fue posible calcular la prueba con estos datos.",
        }

    return {
        "metodo_a": metodo_a,
        "metodo_b": metodo_b,
        "n": cantidad,
        "calculable": True,
        "estadistico": float(estadistico),
        "p_valor": float(p_valor),
        "diferencia_media": sum(diferencias) / len(diferencias),
        "significativo": p_valor < NIVEL_SIGNIFICACION,
    }


def ajuste_holm(p_valores):
    """
    Aplica la corrección de Holm-Bonferroni a varios p-valores.

    ENTRADA:
        p_valores: lista de p-valores.

    SALIDA:
        Lista de p-valores ajustados, en el mismo orden de entrada.

    PROCESO:
        1. Ordenar los p-valores de menor a mayor.
        2. Multiplicar el i-ésimo por (m - i), donde m es el número de
           pruebas y i su posición empezando en 0.
        3. Retropropagar el máximo para que el ajuste sea monotónico.
        4. Truncar en 1.

    USO:
        Se aplica a las tres comparaciones por pares, porque al hacer
        tres pruebas simultáneas aumenta la probabilidad de falso
        positivo. Holm-Bonferroni controla esa probabilidad sin ser tan
        conservador como Bonferroni simple.
    """

    cantidad = len(p_valores)

    if cantidad == 0:
        return []

    ordenados = sorted(enumerate(p_valores), key=lambda elemento: elemento[1])

    ajustados = [None] * cantidad

    maximo_previo = 0.0

    for posicion, (indice_original, p_valor) in enumerate(ordenados):

        factor = cantidad - posicion

        ajustado = min(p_valor * factor, 1.0)

        ajustado = max(ajustado, maximo_previo)

        maximo_previo = ajustado

        ajustados[indice_original] = ajustado

    return ajustados


# ============================================================================
# 4. ANÁLISIS COMPLETO
# ============================================================================

def analizar_metrica(metrica, umbral=None):
    """
    Ejecuta el análisis completo de una métrica.

    ENTRADA:
        metrica: "precision", "recall" o "f1".
        umbral: umbral de relevancia.

    SALIDA:
        Diccionario:
        {
            "metrica": str,
            "valores": { metodo: [...] },
            "promedios": { metodo: float },
            "friedman": {...},
            "wilcoxon": [ {...}, ... ] (con p ajustado),
        }
    """

    valores = obtener_valores_por_metodo(metrica, umbral=umbral)

    promedios = {
        metodo: (
            sum(lista) / len(lista) if lista else None
        )
        for metodo, lista in valores.items()
    }

    friedman = prueba_friedman(valores)

    comparaciones = []

    # Las comparaciones por pares solo tienen sentido si Friedman
    # encontró diferencias significativas.
    if friedman.get("significativo"):

        for metodo_a, metodo_b in PARES_COMPARACION:

            comparacion = prueba_wilcoxon(
                metodo_a,
                metodo_b,
                valores.get(metodo_a, []),
                valores.get(metodo_b, []),
            )

            comparaciones.append(comparacion)

        # Ajuste de Holm sobre los p-valores calculables.
        calculables = [
            comparacion
            for comparacion in comparaciones
            if comparacion.get("calculable")
        ]

        if calculables:

            ajustados = ajuste_holm([
                comparacion["p_valor"] for comparacion in calculables
            ])

            for comparacion, ajustado in zip(calculables, ajustados):

                comparacion["p_valor_ajustado"] = ajustado
                comparacion["significativo_ajustado"] = (
                    ajustado < NIVEL_SIGNIFICACION
                )

    return {
        "metrica": metrica,
        "valores": valores,
        "promedios": promedios,
        "friedman": friedman,
        "wilcoxon": comparaciones,
        "umbral": umbral,
    }


def analizar_todo(umbral=None):
    """
    Ejecuta el análisis de las tres métricas.

    ENTRADA:
        umbral: umbral de relevancia.

    SALIDA:
        Diccionario { "precision": {...}, "recall": {...}, "f1": {...} }.
    """

    return {
        metrica: analizar_metrica(metrica, umbral=umbral)
        for metrica in ("precision", "recall", "f1")
    }


# ============================================================================
# 5. INTERPRETACIÓN ORIENTATIVA
# ============================================================================

def interpretar(resultado_metrica, hipotesis_bm25=True):
    """
    Genera un texto orientativo a partir del análisis estadístico.

    ENTRADA:
        resultado_metrica: salida de analizar_metrica().
        hipotesis_bm25: si la hipótesis de la tesis apunta a BM25.

    SALIDA:
        Cadena con la interpretación.

    IMPORTANTE:
        Es un texto de apoyo, NO una conclusión. La redacción final de
        la sección de resultados corresponde al investigador, que debe
        contrastar estos valores con la teoría y con el contexto del
        repositorio.
    """

    metrica = resultado_metrica["metrica"]

    friedman = resultado_metrica["friedman"]

    promedios = resultado_metrica["promedios"]

    mejor_metodo = max(
        (
            (metodo, valor)
            for metodo, valor in promedios.items()
            if valor is not None
        ),
        key=lambda elemento: elemento[1],
        default=(None, None),
    )

    if not friedman.get("calculable"):

        return (
            "No se puede ejecutar el contraste de "
            f"{metrica} con los datos actuales."
        )

    if not friedman.get("significativo"):

        return (
            f"La prueba de Friedman no encontró diferencias "
            f"estadísticamente significativas en {metrica} entre los "
            f"tres métodos (p = {friedman['p_valor']:.4f}, "
            f"alpha = {NIVEL_SIGNIFICACION}). El mejor promedio observado "
            f"fue {mejor_metodo[0]} ({mejor_metodo[1]:.4f}), pero la "
            f"diferencia no puede atribuirse al método con estos datos."
        )

    partes = [
        f"Friedman detectó diferencias significativas en {metrica} "
        f"(estadístico = {friedman['estadistico']:.4f}, "
        f"p = {friedman['p_valor']:.4f}).",
    ]

    for comparacion in resultado_metrica["wilcoxon"]:

        if not comparacion.get("calculable"):
            continue

        p_ajustado = comparacion.get("p_valor_ajustado", comparacion["p_valor"])

        direccion = (
            "favor de " + comparacion["metodo_a"]
            if comparacion["diferencia_media"] > 0
            else "favor de " + comparacion["metodo_b"]
        )

        partes.append(
            f"{comparacion['metodo_a']} vs {comparacion['metodo_b']}: "
            f"p ajustado = {p_ajustado:.4f}"
            + (
                " (significativa)"
                if comparacion.get("significativo_ajustado")
                else " (no significativa)"
            )
            + f"; diferencia media a {direccion}."
        )

    if hipotesis_bm25 and mejor_metodo[0] == "BM25":

        partes.append(
            "Los resultados son consistentes con la hipótesis planteada "
            "para esta métrica."
        )

    elif hipotesis_bm25 and mejor_metodo[0] != "BM25":

        partes.append(
            "Los resultados NO son consistentes con la hipótesis "
            f"planteada para esta métrica: el mejor promedio corresponde "
            f"a {mejor_metodo[0]}."
        )

    return " ".join(partes)
