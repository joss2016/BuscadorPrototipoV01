"""
===============================================================================
PROYECTO: Prototipo de búsqueda de trabajos de grado
SISTEMA: Comparación de los métodos Booleano, TF-IDF y BM25

ARCHIVO: apps/busqueda/comparador.py
MÓDULO: Ejecución comparativa de los tres motores
VERSIÓN: 1.0
FECHA: 08/12/2026

DESCRIPCIÓN:
    Ejecuta la misma consulta con los tres motores y devuelve los
    resultados en una estructura que la interfaz muestra en tres
    columnas.

    Este módulo es el único punto de entrada que la capa web conoce:
    las rutas no instancian motores directamente.

FUNCIONES PRINCIPALES:

    1. ejecutar_busqueda_comparativa():
       Ejecuta Booleano, TF-IDF y BM25 sobre el repositorio.

    2. obtener_documentos_para_indexar():
       Prepara los documentos con el texto combinado ya normalizado.

DEPENDENCIAS:
    - apps.busqueda.booleano.MotorBooleano
    - apps.busqueda.tfidf.MotorTFIDF
    - apps.busqueda.bm25.MotorBM25
    - apps.documentos.repositorio_documentos.obtener_documentos_para_busqueda

IMPORTANTE:
    - El índice invertido se construye una vez y se comparte entre los
      tres motores (parámetro indice_compartido) para que la consulta
      se ejecute en un tiempo aceptable.
    - Los tres motores reciben exactamente los mismos documentos, el
      mismo índice y el mismo límite, lo que garantiza una comparación
      justa.
===============================================================================
"""

from apps.busqueda.base import construir_indice_invertido
from apps.busqueda.bm25 import MotorBM25
from apps.busqueda.booleano import MotorBooleano
from apps.busqueda.tfidf import MotorTFIDF
from apps.documentos.repositorio_documentos import (
    obtener_documentos_para_busqueda,
)


# ============================================================================
# 1. CONSTANTES
# ============================================================================

LIMITE_PREDETERMINADO = 10


# ============================================================================
# 2. EJECUCIÓN COMPARATIVA
# ============================================================================

def ejecutar_busqueda_comparativa(
    consulta,
    limite=LIMITE_PREDETERMINADO,
    operador_booleano="OR",
    k1=1.5,
    b=0.75,
    documentos=None,
):
    """
    Ejecuta la consulta con los tres métodos de recuperación.

    ENTRADA:
        consulta: texto escrito por el usuario.
        limite: cantidad máxima de resultados por método.
        operador_booleano: operador por defecto del método Booleano.
        k1, b: parámetros de BM25.
        documentos: documentos del repositorio (opcional). Si no se
                    proporcionan, se consultan a la base de datos.

    SALIDA:
        Diccionario:
        {
            "consulta": str,
            "limite": int,
            "total_documentos": int,
            "parametros": {
                "booleano": {...},
                "tfidf": {...},
                "bm25": {...},
            },
            "resultados": {
                "BOOLEANO": [ ... ],
                "TFIDF":    [ ... ],
                "BM25":     [ ... ],
            },
            "tiempos": {
                "BOOLEANO": float,   # segundos
                "TFIDF": float,
                "BM25": float,
                "indexacion": float,  # construcción del índice
                "total": float,       # carga de documentos + índice + motores
            },
        }

    PROCESO:
        1. Obtener los documentos con su texto combinado normalizado.
        2. Construir el índice invertido una sola vez.
        3. Instanciar los tres motores con el mismo índice.
        4. Ejecutar cada motor y medir su tiempo.
        5. Devolver todo junto.
    """

    import time

    inicio_total = time.perf_counter()

    if documentos is None:
        documentos = obtener_documentos_para_busqueda()

    inicio_indexacion = time.perf_counter()

    indice, longitudes = construir_indice_invertido(documentos)

    tiempo_indexacion = time.perf_counter() - inicio_indexacion

    # ------------------------------------------------------------------------
    # Instanciar los motores compartiendo el índice ya construido.
    # ------------------------------------------------------------------------

    motor_booleano = MotorBooleano(documentos)
    motor_tfidf = MotorTFIDF(documentos)
    motor_bm25 = MotorBM25(documentos, k1=k1, b=b)

    # Se reemplaza el índice construido por cada motor con el compartido.
    for motor in (motor_booleano, motor_tfidf, motor_bm25):
        motor.indice = indice
        motor.longitudes = longitudes

    # ------------------------------------------------------------------------
    # Ejecutar cada método.
    # ------------------------------------------------------------------------

    inicio = time.perf_counter()

    resultados_booleano = motor_booleano.buscar(
        consulta,
        limite=limite,
        operador_predeterminado=operador_booleano,
    )

    tiempo_booleano = time.perf_counter() - inicio

    # ------------------------------------------------------------------------
    # OPERADOR EFECTIVAMENTE APLICADO.
    #
    # Si con el operador elegido no hubo resultados, el motor Booleano
    # repite la evaluación con el otro operador (ver booleano.buscar).
    # El experimento debe registrar cuál se aplicó de verdad.
    # ------------------------------------------------------------------------

    operador_aplicado = getattr(
        motor_booleano,
        "ultimo_operador_aplicado",
        operador_booleano,
    )

    operador_respaldo = getattr(
        motor_booleano,
        "ultimo_operador_respaldo",
        None,
    )

    inicio = time.perf_counter()

    resultados_tfidf = motor_tfidf.buscar(consulta, limite=limite)

    tiempo_tfidf = time.perf_counter() - inicio

    inicio = time.perf_counter()

    resultados_bm25 = motor_bm25.buscar(consulta, limite=limite)

    tiempo_bm25 = time.perf_counter() - inicio

    tiempo_total = time.perf_counter() - inicio_total

    return {
        "consulta": consulta,
        "limite": limite,
        "total_documentos": len(documentos),
        "parametros": {
            "booleano": {
                "operador_predeterminado": operador_booleano,
                "operador_aplicado": operador_aplicado,
                "operador_respaldo": operador_respaldo,
                "terminos_consulta": motor_booleano.obtener_terminos_de_consulta(
                    consulta
                ),
            },
            "tfidf": {
                "normalizacion_tf": "frecuencia relativa (f/|d|)",
                "formula_idf": "ln((N+1)/(df+1)) + 1",
                "similitud": "coseno",
            },
            "bm25": motor_bm25.obtener_parametros(),
        },
        "resultados": {
            "BOOLEANO": resultados_booleano,
            "TFIDF": resultados_tfidf,
            "BM25": resultados_bm25,
        },
        "tiempos": {
            "BOOLEANO": round(tiempo_booleano, 6),
            "TFIDF": round(tiempo_tfidf, 6),
            "BM25": round(tiempo_bm25, 6),
            "indexacion": round(tiempo_indexacion, 6),
            "total": round(tiempo_total, 6),
        },
    }
