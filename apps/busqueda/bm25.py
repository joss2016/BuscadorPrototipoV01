"""
===============================================================================
PROYECTO: Prototipo de búsqueda de trabajos de grado
SISTEMA: Comparación de los métodos Booleano, TF-IDF y BM25

ARCHIVO: apps/busqueda/bm25.py
MÓDULO: Motor de búsqueda BM25
VERSIÓN: 1.0
FECHA: 08/12/2026

DESCRIPCIÓN:
    Implementa el modelo probabilístico BM25 (Okapi BM25), que es el
    estándar de facto en recuperación de información moderna.

FÓRMULA:

    BM25(q, d) = Σ  idf(t) * [ f(t,d) * (k1 + 1) ]
                                -----------------------------
                                [ f(t,d) + k1 * (1 - b + b * |d|/avgdl) ]

    donde:
        f(t,d)   cantidad de apariciones del término t en el documento d.
        |d|      longitud del documento d en términos.
        avgdl    longitud promedio de los documentos del repositorio.
        k1       parámetro de saturación de la frecuencia (por defecto 1.5).
        b        parámetro de normalización por longitud (por defecto 0.75).

    El IDF utilizado es la variante de BM25:

        idf(t) = ln( (N - df + 0.5) / (df + 0.5) + 1 )

        donde N es el número de documentos y df el número de documentos
        que contienen el término t.

        Se suma 1 dentro del logaritmo para evitar valores negativos
        cuando un término aparece en más de la mitad del repositorio
        (comportamiento habitual en repositorios pequeños de tesis).

PARÁMETROS:

    k1 = 1.5 y b = 0.75 son los valores clásicos recomendados en la
    literatura (Robertson y Zaragoza). Se dejan como parámetros del
    motor y se registran en la base de datos (consultas.parametros_bm25)
    para que el experimento sea reproducible.

POR QUÉ BM25 ES DISTINTO DE TF-IDF:

    1. BM25 satura la frecuencia del término: pasar de 1 a 2 apariciones
       importa mucho; de 10 a 11, casi nada. TF-IDF es lineal.
    2. BM25 penaliza los documentos muy largos de forma suave
       (factor 1 - b + b*|d|/avgdl), mientras TF-IDF normaliza por la
       longitud de forma directa.

ORDEN DE LOS RESULTADOS:

    Descendente por puntaje BM25. Los documentos con puntaje <= 0 no
    se devuelven.

DEPENDENCIAS:
    - apps.busqueda.base.MotorBusqueda
    - apps.busqueda.preprocesamiento

IMPORTANTE:
    - Los tres motores comparten índice invertido y preprocesamiento.
===============================================================================
"""

import math

from apps.busqueda.base import MotorBusqueda, obtener_posting_compatible
from apps.busqueda.preprocesamiento import extraer_terminos_consulta


# ============================================================================
# 1. DEFINIR EL MOTOR
# ============================================================================

class MotorBM25(MotorBusqueda):
    """
    Motor de recuperación probabilístico BM25.
    """

    nombre = "BM25"

    # Parámetros clásicos de BM25.
    K1_PREDETERMINADO = 1.5
    B_PREDETERMINADO = 0.75

    def __init__(self, documentos, k1=None, b=None):
        """
        Prepara el motor y sus parámetros.

        ENTRADA:
            documentos: lista de documentos del repositorio.
            k1: parámetro de saturación (opcional).
            b: parámetro de normalización por longitud (opcional).

        SALIDA:
            No devuelve valor.

        VALIDACIÓN:
            k1 debe ser >= 0 y b debe estar entre 0 y 1. Si los valores
            no son válidos se usan los predeterminados.
        """

        super().__init__(documentos)

        self.k1 = (
            float(k1)
            if k1 is not None and float(k1) >= 0
            else self.K1_PREDETERMINADO
        )

        self.b = (
            float(b)
            if b is not None and 0 <= float(b) <= 1
            else self.B_PREDETERMINADO
        )

    def calcular_idf(self, termino):
        """
        Calcula el IDF según la fórmula de BM25.

        ENTRADA:
            termino: término de la consulta.

        SALIDA:
            Valor de IDF (float).

        FÓRMULA:
            idf = ln( (N - df + 0.5) / (df + 0.5) + 1 )
        """

        postings = obtener_posting_compatible(self.indice, termino)

        df = len(postings)

        return math.log(
            (self.total_documentos - df + 0.5) / (df + 0.5) + 1.0
        )

    def calcular_puntaje_termino(self, termino, id_documento):
        """
        Calcula la contribución de un término al puntaje de un documento.

        ENTRADA:
            termino: término de la consulta.
            id_documento: documento evaluado.

        SALIDA:
            Contribución al puntaje BM25 (float, 0 si el término no
            aparece en el documento).

        FÓRMULA:
            idf * (f * (k1 + 1)) / (f + k1 * (1 - b + b * |d| / avgdl))
        """

        postings = obtener_posting_compatible(self.indice, termino)

        frecuencia = postings.get(id_documento, 0)

        if not frecuencia:
            return 0.0

        longitud = self.longitudes.get(id_documento, 0)

        if not longitud or not self.longitud_promedio:
            return 0.0

        idf = self.calcular_idf(termino)

        numerador = frecuencia * (self.k1 + 1.0)

        denominador = frecuencia + self.k1 * (
            1.0 - self.b + self.b * (longitud / self.longitud_promedio)
        )

        return idf * (numerador / denominador)

    def buscar(self, consulta, limite=10):
        """
        Ejecuta la recuperación BM25.

        ENTRADA:
            consulta: texto escrito por el usuario.
            limite: cantidad máxima de resultados.

        SALIDA:
            Lista de resultados ordenados por puntaje descendente.

        PROCESO:
            1. Extraer los términos de la consulta.
            2. Para cada término, recorrer los documentos que lo
               contienen y acumular su contribución BM25.
            3. Ordenar y limitar.
        """

        terminos = extraer_terminos_consulta(consulta)

        if not terminos or not self.total_documentos:
            return []

        puntajes = {}
        contribuciones = {}

        for termino in terminos:

            postings = obtener_posting_compatible(self.indice, termino)

            for id_documento in postings:

                aporte = self.calcular_puntaje_termino(
                    termino,
                    id_documento,
                )

                if aporte <= 0:
                    continue

                puntajes[id_documento] = (
                    puntajes.get(id_documento, 0.0) + aporte
                )

                contribuciones.setdefault(id_documento, []).append(termino)

        if not puntajes:
            return []

        ordenados = sorted(
            puntajes.items(),
            key=lambda elemento: (-elemento[1], elemento[0]),
        )

        resultados = []

        for posicion, (id_documento, puntaje) in enumerate(
            ordenados[:limite],
            start=1,
        ):

            resultados.append(
                self._resultado(
                    id_documento,
                    puntaje=puntaje,
                    posicion=posicion,
                    detalle=(
                        f"BM25 (k1={self.k1}, b={self.b}). "
                        "Términos coincidentes: "
                        + ", ".join(contribuciones.get(id_documento, []))
                    ),
                )
            )

        return resultados

    # ========================================================================
    # UTILIDAD DE DIAGNÓSTICO
    # ========================================================================

    def obtener_parametros(self):
        """
        Devuelve los parámetros activos del motor.

        ENTRADA:
            No recibe parámetros.

        SALIDA:
            Diccionario con k1, b, total_documentos y longitud_promedio.

        USO:
            Se registra en consultas.parametros_bm25 para la
            reproducibilidad del experimento.
        """

        return {
            "k1": self.k1,
            "b": self.b,
            "total_documentos": self.total_documentos,
            "longitud_promedio": round(self.longitud_promedio, 4),
        }
