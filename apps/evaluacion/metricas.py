"""
===============================================================================
PROYECTO: Prototipo de búsqueda de trabajos de grado
SISTEMA: Comparación de los métodos Booleano, TF-IDF y BM25
BASE DE DATOS: tesis_busquedav01

ARCHIVO: apps/evaluacion/metricas.py
MÓDULO: Cálculo de precisión, recall y medida F1
VERSIÓN: 1.0
FECHA: 10/12/2026

DESCRIPCIÓN:
    Calcula las tres métricas de efectividad exigidas por el objetivo
    general de la tesis, por consulta y por método.

FÓRMULAS (definiciones estándar en recuperación de información):

    CONJUNTO RECUPERADO (R):
        Documentos que el método devolvió para la consulta (hasta el
        límite fijado, por ejemplo 10).

    CONJUNTO RELEVANTE (Rel):
        Documentos que el usuario evaluó con relevancia >= umbral
        (por defecto 7, en la escala 1 a 10).

    VERDADEROS POSITIVOS (VP): documentos en R y en Rel.
    FALSOS POSITIVOS    (FP): documentos en R y no en Rel.
    FALSOS NEGATIVOS    (FN): documentos en Rel y no en R.

    PRECISIÓN = VP / (VP + FP)          proporción de lo recuperado
                                        que es relevante.
    RECALL    = VP / (VP + FN)          proporción de lo relevante
                                        que fue recuperado.
    F1        = 2 * P * R / (P + R)     media armónica de P y R.

CASOS NO CALCULABLES:
    - Si el método no recupera nada: P = 0 (convención habitual).
    - Si no hay documentos relevantes conocidos: Recall no se puede
      calcular y se devuelve None; en consecuencia F1 también es None.
      NO se reemplaza por 0, porque hacerlo castigaría al método por
      un problema del conjunto de evaluación, no del método.

    Esta decisión debe documentarse en la tesis.

UNIVERSO RELEVANTE:
    Como el repositorio es finito y no existe un conjunto de referencia
    completo anotado, el prototipo usa:

        Rel = documentos con juicio >= umbral en esa consulta

    Es la definición operativa admitida cuando el juicio se construye
    sobre los resultados recuperados. Se documenta explícitamente su
    limitación: el recall calculado así es un recall relativo al
    conjunto evaluado, no un recall absoluto del repositorio.

DEPENDENCIAS:
    - apps.evaluacion.repositorio_evaluacion

IMPORTANTE:
    - Las métricas se calculan por consulta. Para la comparación
      estadística se usa el promedio por consulta, de modo que cada
      consulta aporta un dato y no cada documento.
===============================================================================
"""

from apps.db import conexion_bd
from apps.evaluacion.repositorio_evaluacion import (
    obtener_juicios,
    obtener_resultados_de_consulta,
)


# ============================================================================
# 1. CONSTANTES
# ============================================================================

METODOS = ("BOOLEANO", "TFIDF", "BM25")

UMBRAL_RELEVANCIA_PREDETERMINADO = 7


# ============================================================================
# 2. CÁLCULO DE UNA CONSULTA
# ============================================================================

def calcular_conteos(recuperados, juicios, umbral):
    """
    Calcula VP, FP, FN y los totales de una consulta y un método.

    ENTRADA:
        recuperados: lista de id_documento devueltos por el método.
        juicios: diccionario { id_documento: relevancia }.
        umbral: juicio mínimo para considerar relevante.

    SALIDA:
        Diccionario con:
            cantidad_recuperados, cantidad_evaluados, cantidad_relevantes,
            verdaderos_positivos, falsos_positivos, falsos_negativos,
            no_evaluados.
    """

    conjunto_recuperado = set(recuperados)

    conjunto_relevante = {
        id_documento
        for id_documento, relevancia in juicios.items()
        if relevancia >= umbral
    }

    verdaderos_positivos = conjunto_recuperado & conjunto_relevante
    falsos_positivos = conjunto_recuperado - conjunto_relevante
    falsos_negativos = conjunto_relevante - conjunto_recuperado

    return {
        "cantidad_recuperados": len(conjunto_recuperado),
        "cantidad_evaluados": len(juicios),
        "cantidad_relevantes": len(conjunto_relevante),
        "verdaderos_positivos": len(verdaderos_positivos),
        "falsos_positivos": len(falsos_positivos),
        "falsos_negativos": len(falsos_negativos),
        "no_evaluados": len(
            conjunto_recuperado - set(juicios.keys())
        ),
    }


def calcular_precision(verdaderos_positivos, falsos_positivos):
    """
    Calcula la precisión.

    ENTRADA:
        verdaderos_positivos: VP.
        falsos_positivos: FP.

    SALIDA:
        Precisión entre 0 y 1, o 0 si el método no recuperó nada.

    FÓRMULA:
        P = VP / (VP + FP)
    """

    denominador = verdaderos_positivos + falsos_positivos

    if denominador == 0:
        return 0.0

    return verdaderos_positivos / denominador


def calcular_recall(verdaderos_positivos, falsos_negativos):
    """
    Calcula el recall.

    ENTRADA:
        verdaderos_positivos: VP.
        falsos_negativos: FN.

    SALIDA:
        Recall entre 0 y 1, o None si no hay documentos relevantes
        conocidos (no se puede calcular).

    FÓRMULA:
        R = VP / (VP + FN)
    """

    denominador = verdaderos_positivos + falsos_negativos

    if denominador == 0:
        return None

    return verdaderos_positivos / denominador


def calcular_f1(precision, recall):
    """
    Calcula la medida F1.

    ENTRADA:
        precision: P.
        recall: R (puede ser None).

    SALIDA:
        F1 entre 0 y 1, o None si P o R no son calculables.

    FÓRMULA:
        F1 = 2 * P * R / (P + R)
    """

    if precision is None or recall is None:
        return None

    denominador = precision + recall

    if denominador == 0:
        return 0.0

    return 2 * precision * recall / denominador


def calcular_metricas_consulta(id_consulta, id_usuario=None, umbral=None):
    """
    Calcula las métricas de los tres métodos para una consulta.

    ENTRADA:
        id_consulta: consulta a evaluar.
        id_usuario: si se indica, se usan solo los juicios de ese usuario.
        umbral: juicio mínimo de relevancia. Si es None, se toma el
                umbral registrado en la consulta.

    SALIDA:
        Diccionario:
        {
            "id_consulta": int,
            "umbral": int,
            "metodos": {
                "BOOLEANO": {
                    "conteos": {...},
                    "precision": float,
                    "recall": float | None,
                    "f1": float | None,
                },
                "TFIDF": {...},
                "BM25": {...},
            },
        }
    """

    from apps.evaluacion.repositorio_evaluacion import obtener_consulta

    consulta = obtener_consulta(id_consulta)

    if not consulta:
        return None

    if umbral is None:
        umbral = consulta["umbral_relevancia"]

    resultados = obtener_resultados_de_consulta(id_consulta)

    juicios = obtener_juicios(id_consulta, id_usuario=id_usuario)

    metricas_por_metodo = {}

    for metodo in METODOS:

        recuperados = [
            resultado["id_documento"]
            for resultado in resultados.get(metodo, [])
        ]

        conteos = calcular_conteos(recuperados, juicios, umbral)

        precision = calcular_precision(
            conteos["verdaderos_positivos"],
            conteos["falsos_positivos"],
        )

        recall = calcular_recall(
            conteos["verdaderos_positivos"],
            conteos["falsos_negativos"],
        )

        f1 = calcular_f1(precision, recall)

        metricas_por_metodo[metodo] = {
            "conteos": conteos,
            "precision": precision,
            "recall": recall,
            "f1": f1,
        }

    return {
        "id_consulta": id_consulta,
        "umbral": umbral,
        "texto_consulta": consulta["texto_consulta"],
        "cantidad_juicios": len(juicios),
        "metodos": metricas_por_metodo,
    }


# ============================================================================
# 3. PERSISTENCIA DE LAS MÉTRICAS
# ============================================================================

def guardar_metricas(id_consulta, id_usuario=None, umbral=None):
    """
    Calcula y almacena las métricas de una consulta en metricas_evaluacion.

    ENTRADA:
        id_consulta: consulta.
        id_usuario: usuario cuyos juicios se usan (opcional).
        umbral: umbral de relevancia (opcional).

    SALIDA:
        El mismo diccionario de calcular_metricas_consulta().

    PROCESO:
        Por cada método se inserta o actualiza una fila en
        metricas_evaluacion.

        La fila se identifica por (consulta, método, umbral, evaluador).
        - Si id_usuario es None, las métricas se calcularon con el
          consenso de todos los evaluadores y se guardan con
          id_usuario NULL.
        - Si id_usuario no es None, las métricas se calcularon solo con
          los juicios de ese evaluador y quedan aisladas de los demás.

    USO:
        Guardar las métricas permite generar los gráficos y la prueba
        estadística sin recalcular en cada visualización, y conserva el
        valor exacto con el que se hizo el análisis de la tesis.
    """

    resultado = calcular_metricas_consulta(
        id_consulta,
        id_usuario=id_usuario,
        umbral=umbral,
    )

    if not resultado:
        return None

    umbral_final = resultado["umbral"]

    with conexion_bd() as conexion:

        with conexion.cursor() as cursor:

            for metodo, datos in resultado["metodos"].items():

                conteos = datos["conteos"]

                cursor.execute(
                    """
                    INSERT INTO metricas_evaluacion
                    (
                        id_consulta,
                        metodo,
                        umbral_relevancia,
                        id_usuario,
                        cantidad_relevantes_totales,
                        cantidad_recuperados,
                        verdaderos_positivos,
                        falsos_positivos,
                        falsos_negativos,
                        precision_valor,
                        recall_valor,
                        f1_valor
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (id_consulta, metodo, umbral_relevancia, id_usuario)
                    DO UPDATE SET
                        cantidad_relevantes_totales = EXCLUDED.cantidad_relevantes_totales,
                        cantidad_recuperados = EXCLUDED.cantidad_recuperados,
                        verdaderos_positivos = EXCLUDED.verdaderos_positivos,
                        falsos_positivos = EXCLUDED.falsos_positivos,
                        falsos_negativos = EXCLUDED.falsos_negativos,
                        precision_valor = EXCLUDED.precision_valor,
                        recall_valor = EXCLUDED.recall_valor,
                        f1_valor = EXCLUDED.f1_valor,
                        fecha_hora_calculo = CURRENT_TIMESTAMP
                    """,
                    (
                        id_consulta,
                        metodo,
                        umbral_final,
                        id_usuario,
                        conteos["cantidad_relevantes"],
                        conteos["cantidad_recuperados"],
                        conteos["verdaderos_positivos"],
                        conteos["falsos_positivos"],
                        conteos["falsos_negativos"],
                        datos["precision"],
                        datos["recall"],
                        datos["f1"],
                    ),
                )

    return resultado


# ============================================================================
# 4. MÉTRICAS AGREGADAS DEL EXPERIMENTO
# ============================================================================

def obtener_metricas_por_consulta(umbral=None, id_usuario=None):
    """
    Recupera las métricas almacenadas de todas las consultas evaluadas.

    ENTRADA:
        umbral: filtra por umbral de relevancia (opcional).
        id_usuario: filtra por evaluador (opcional).
            - Si se indica, devuelve solo las métricas calculadas con
              los juicios de ese evaluador.
            - Si es None, devuelve las métricas de consenso (id_usuario
              NULL) si existen; de lo contrario, todas las filas.

    SALIDA:
        Lista de diccionarios con id_consulta, metodo, precision,
        recall, f1, umbral e id_usuario (puede ser None), ordenados
        por consulta y método.

    USO:
        Es la fuente de datos para la tabla resumen, los gráficos y la
        prueba estadística.
    """

    with conexion_bd() as conexion:

        with conexion.cursor() as cursor:

            filtros = []
            parametros = []

            if umbral is not None:
                filtros.append("umbral_relevancia = %s")
                parametros.append(umbral)

            if id_usuario is not None:
                filtros.append("id_usuario = %s")
                parametros.append(id_usuario)

            condicion = (
                "WHERE " + " AND ".join(filtros) if filtros else ""
            )

            cursor.execute(
                f"""
                SELECT
                    id_consulta,
                    metodo,
                    umbral_relevancia,
                    precision_valor,
                    recall_valor,
                    f1_valor,
                    id_usuario
                FROM metricas_evaluacion
                {condicion}
                ORDER BY id_consulta, metodo, id_usuario NULLS FIRST
                """,
                parametros,
            )

            filas = cursor.fetchall()

    return [
        {
            "id_consulta": fila[0],
            "metodo": fila[1],
            "umbral": fila[2],
            "precision": float(fila[3]) if fila[3] is not None else None,
            "recall": float(fila[4]) if fila[4] is not None else None,
            "f1": float(fila[5]) if fila[5] is not None else None,
            "id_usuario": fila[6],
        }
        for fila in filas
    ]


def _metricas_consolidadas(metricas):
    """
    Reduce las filas de métricas a UNA por (consulta, método, umbral).

    MOTIVO:
        Tras la migración 08, una consulta puede tener métricas guardadas
        para varios evaluadores (id_usuario distinto) o para el consenso
        (id_usuario NULL). El panel y la estadística deben operar sobre
        un único valor por consulta y método; de lo contrario una misma
        consulta aportaría varios datos (uno por evaluador) y dejaría de
        ser una medida repetida válida.

    CRITERIO DE PRIORIDAD:
        1. Si existe la fila de consenso (id_usuario NULL), se usa esa.
        2. En caso contrario, se toma la fila del evaluador más reciente
           (mayor id_usuario), como aproximación determinista.

    ENTRADA:
        metricas: lista devuelta por obtener_metricas_por_consulta().

    SALIDA:
        Lista con una fila por (consulta, método, umbral).
    """

    elegidas = {}

    for fila in metricas:

        clave = (fila["id_consulta"], fila["metodo"], fila["umbral"])

        actual = elegidas.get(clave)

        if actual is None:
            elegidas[clave] = fila
            continue

        # Prioridad: consenso (id_usuario None) > evaluador más reciente.
        actual_es_consenso = actual.get("id_usuario") is None
        nueva_es_consenso = fila.get("id_usuario") is None

        if nueva_es_consenso and not actual_es_consenso:
            elegidas[clave] = fila
        elif (
            not actual_es_consenso
            and not nueva_es_consenso
            and (fila.get("id_usuario") or 0) > (actual.get("id_usuario") or 0)
        ):
            elegidas[clave] = fila

    return list(elegidas.values())


def resumir_por_metodo(metricas=None, umbral=None):
    """
    Calcula el promedio de cada métrica por método.

    ENTRADA:
        metricas: lista devuelta por obtener_metricas_por_consulta().
                  Si es None, se consulta la base de datos.
        umbral: filtra por umbral.

    SALIDA:
        Diccionario:
        {
            "BOOLEANO": {
                "precision": promedio,
                "recall": promedio,
                "f1": promedio,
                "consultas": n,
                "consultas_con_recall": n,
            },
            ...
        }

    CRITERIOS:
        - Cada consulta aporta UN dato a cada promedio (media macro).
        - Para el recall y el F1 solo se consideran las consultas en las
          que la métrica es calculable (no None).
    """

    if metricas is None:
        metricas = obtener_metricas_por_consulta(umbral=umbral)

    # Una sola fila por (consulta, método, umbral) para que cada
    # consulta aporte un único dato a los promedios.
    metricas = _metricas_consolidadas(metricas)

    resumen = {}

    for metodo in METODOS:

        filas = [
            fila for fila in metricas
            if fila["metodo"] == metodo
        ]

        precisiones = [
            fila["precision"] for fila in filas
            if fila["precision"] is not None
        ]

        recalls = [
            fila["recall"] for fila in filas
            if fila["recall"] is not None
        ]

        f1s = [
            fila["f1"] for fila in filas
            if fila["f1"] is not None
        ]

        resumen[metodo] = {
            "precision": (
                sum(precisiones) / len(precisiones) if precisiones else None
            ),
            "recall": (
                sum(recalls) / len(recalls) if recalls else None
            ),
            "f1": (
                sum(f1s) / len(f1s) if f1s else None
            ),
            "consultas": len(filas),
            "consultas_con_recall": len(recalls),
        }

    return resumen


def obtener_valores_por_metodo(metrica, umbral=None):
    """
    Devuelve los valores de una métrica agrupados por método, pero
    EMPAREJADOS POR CONSULTA.

    ENTRADA:
        metrica: "precision", "recall" o "f1".
        umbral: filtra por umbral de relevancia.

    SALIDA:
        Diccionario { "BOOLEANO": [valores], "TFIDF": [...], "BM25": [...] }.

    CRITERIO DE EMPAREJAMIENTO (CORREGIDO):
        Las pruebas de Friedman y Wilcoxon son de medidas repetidas:
        la posición i de cada método debe corresponder a la MISMA
        consulta. Por eso solo se incluye una consulta si la métrica es
        calculable (no None) para los TRES métodos. Las consultas en
        las que falta algún valor se excluyen del análisis para todos
        los métodos, de modo que las listas quedan alineadas.

    LIMITACIÓN:
        Si el recall/F1 falta en una consulta solo para un método (por
        ejemplo, el método no devolvió nada), excluirla en los tres
        métodos reduce la muestra pero evita comparar consultas que no
        corresponden. La decisión debe documentarse en la tesis.
    """

    metricas = _metricas_consolidadas(
        obtener_metricas_por_consulta(umbral=umbral)
    )

    # Agrupar por consulta: { id_consulta: { metodo: valor } }.
    por_consulta = {}

    for fila in metricas:
        por_consulta.setdefault(fila["id_consulta"], {})[fila["metodo"]] = fila.get(metrica)

    valores = {metodo: [] for metodo in METODOS}

    # Se ordena por id_consulta para que el orden sea determinista y
    # coincida entre todos los métodos.
    for id_consulta in sorted(por_consulta):

        valores_consulta = por_consulta[id_consulta]

        if all(valores_consulta.get(metodo) is not None for metodo in METODOS):
            for metodo in METODOS:
                valores[metodo].append(valores_consulta[metodo])

    return valores
