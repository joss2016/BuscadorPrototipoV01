"""
===============================================================================
PROYECTO: Prototipo de búsqueda de trabajos de grado
SISTEMA: Comparación de los métodos Booleano, TF-IDF y BM25

ARCHIVO: apps/busqueda/tfidf.py
MÓDULO: Motor de búsqueda TF-IDF
VERSIÓN: 1.0
FECHA: 08/12/2026

DESCRIPCIÓN:
    Implementa el modelo vectorial con ponderación TF-IDF.

FÓRMULAS UTILIZADAS:

    1. TF (frecuencia del término, normalizada por longitud):

        tf(t, d) = f(t, d) / |d|

        donde f(t, d) es la cantidad de apariciones del término t en el
        documento d, y |d| es la cantidad total de términos del documento.

        Se normaliza por longitud para que un documento más largo no
        obtenga puntajes mayores solo por su extensión.

    2. IDF (frecuencia inversa de documento):

        idf(t) = ln( (N + 1) / (df(t) + 1) ) + 1

        donde N es el número de documentos del repositorio y df(t) el
        número de documentos que contienen el término t.

        Se usa la variante suavizada (con +1 en numerador y denominador)
        para que:
            - Un término presente en TODOS los documentos no tenga
              peso cero (con la fórmula clásica log(N/df) sí lo tendría).
            - No se produzca una división por cero.

    3. Peso del término:

        peso(t, d) = tf(t, d) * idf(t)

    4. Similitud coseno entre consulta y documento:

        sim(q, d) = (q · d) / (|q| * |d|)

        El peso del documento en la dimensión t es peso(t, d) y el de la
        consulta es idf(t) (cada término de la consulta aparece una vez).

        La similitud coseno mide el ángulo entre ambos vectores: un
        valor de 1 indica coincidencia total en la distribución de
        términos.

    DECISIÓN: NO se aplica logaritmo al TF (variante log-TF). El
    enunciado del método TF-IDF clásico usa la frecuencia relativa, y
    la comparación con BM25 (que sí satura la frecuencia) resulta
    metodológicamente más clara si TF-IDF conserva la frecuencia lineal.

ORDEN DE LOS RESULTADOS:

    Descendente por similitud coseno. Los documentos con similitud
    cero no se devuelven.

DEPENDENCIAS:
    - apps.busqueda.base.MotorBusqueda
    - apps.busqueda.preprocesamiento

IMPORTANTE:
    - Los tres motores usan el mismo índice invertido y el mismo
      preprocesamiento; solo cambia la fórmula de ponderación.
===============================================================================
"""

import math

from apps.busqueda.base import MotorBusqueda, obtener_posting_compatible
from apps.busqueda.preprocesamiento import extraer_terminos_consulta


# ============================================================================
# 1. DEFINIR EL MOTOR
# ============================================================================

class MotorTFIDF(MotorBusqueda):
    """
    Motor de recuperación basado en el modelo vectorial TF-IDF.
    """

    nombre = "TFIDF"

    def calcular_idf(self, termino):
        """
        Calcula el IDF suavizado de un término.

        ENTRADA:
            termino: término de la consulta.

        SALIDA:
            Valor de IDF (float).

        FÓRMULA:
            idf = ln((N + 1) / (df + 1)) + 1

        NOTA:
            df se calcula sobre los términos compatibles del índice
            (incluye variantes de plural), igual que en la recuperación.
        """

        postings = obtener_posting_compatible(self.indice, termino)

        df = len(postings)

        return math.log(
            (self.total_documentos + 1) / (df + 1)
        ) + 1.0

    def calcular_tf(self, termino, id_documento):
        """
        Calcula el TF normalizado de un término en un documento.

        ENTRADA:
            termino: término de la consulta.
            id_documento: documento evaluado.

        SALIDA:
            Frecuencia relativa del término en el documento.

        FÓRMULA:
            tf = f(t, d) / |d|
        """

        postings = obtener_posting_compatible(self.indice, termino)

        frecuencia = postings.get(id_documento, 0)

        longitud = self.longitudes.get(id_documento, 0)

        if not longitud or not frecuencia:
            return 0.0

        return frecuencia / longitud

    def buscar(self, consulta, limite=10):
        """
        Ejecuta la recuperación por similitud coseno con pesos TF-IDF.

        ENTRADA:
            consulta: texto escrito por el usuario.
            limite: cantidad máxima de resultados.

        SALIDA:
            Lista de resultados ordenados por similitud descendente.

        PROCESO:
            1. Extraer los términos de la consulta.
            2. Calcular el IDF de cada término.
            3. Calcular la norma del vector de la consulta.
            4. Para cada término, recorrer los documentos que lo
               contienen y acumular el producto escalar.
            5. Calcular la norma de cada documento candidato.
            6. sim = producto_escalar / (norma_consulta * norma_documento).
            7. Ordenar y limitar.
        """

        terminos = extraer_terminos_consulta(consulta)

        if not terminos or not self.total_documentos:
            return []

        # --------------------------------------------------------------------
        # PASO 1. IDF de cada término de la consulta.
        # --------------------------------------------------------------------

        idf_por_termino = {}

        for termino in terminos:
            idf_por_termino[termino] = self.calcular_idf(termino)

        # --------------------------------------------------------------------
        # PASO 2. Norma del vector de la consulta.
        #
        # El peso de cada término en la consulta es su IDF.
        # --------------------------------------------------------------------

        norma_consulta = math.sqrt(
            sum(idf ** 2 for idf in idf_por_termino.values())
        )

        if not norma_consulta:
            return []

        # --------------------------------------------------------------------
        # PASO 3. Producto escalar y normas de los documentos candidatos.
        # --------------------------------------------------------------------

        producto_escalar = {}
        contribuciones = {}

        for termino in terminos:

            idf = idf_por_termino[termino]

            postings = obtener_posting_compatible(self.indice, termino)

            for id_documento, frecuencia in postings.items():

                tf = self.calcular_tf(termino, id_documento)

                peso = tf * idf

                producto_escalar[id_documento] = (
                    producto_escalar.get(id_documento, 0.0) + idf * peso
                )

                contribuciones.setdefault(id_documento, []).append(termino)

        # --------------------------------------------------------------------
        # PASO 4. Norma del vector de cada documento.
        #
        # La norma se calcula sobre todos los términos del documento,
        # no solo sobre los de la consulta: es la definición correcta
        # del vector del documento.
        # --------------------------------------------------------------------

        normas_documento = {}

        for id_documento in producto_escalar:

            suma = 0.0

            for termino, postings in self.indice.items():

                frecuencia = postings.get(id_documento)

                if not frecuencia:
                    continue

                idf = math.log(
                    (self.total_documentos + 1) / (len(postings) + 1)
                ) + 1.0

                tf = frecuencia / self.longitudes.get(id_documento, 1)

                peso = tf * idf

                suma += peso ** 2

            normas_documento[id_documento] = math.sqrt(suma)

        # --------------------------------------------------------------------
        # PASO 5. Similitud coseno.
        # --------------------------------------------------------------------

        similitudes = []

        for id_documento, escalar in producto_escalar.items():

            norma_documento = normas_documento.get(id_documento, 0.0)

            if not norma_documento:
                continue

            similitud = escalar / (norma_consulta * norma_documento)

            if similitud > 0:

                similitudes.append(
                    (
                        id_documento,
                        similitud,
                        contribuciones.get(id_documento, []),
                    )
                )

        # --------------------------------------------------------------------
        # PASO 6. Ordenar y construir los resultados.
        # --------------------------------------------------------------------

        similitudes.sort(key=lambda elemento: (-elemento[1], elemento[0]))

        resultados = []

        for posicion, (id_documento, similitud, terminos_coincidentes) in enumerate(
            similitudes[:limite],
            start=1,
        ):

            resultados.append(
                self._resultado(
                    id_documento,
                    puntaje=similitud,
                    posicion=posicion,
                    detalle=(
                        "Similitud coseno. Términos coincidentes: "
                        + ", ".join(terminos_coincidentes)
                    ),
                )
            )

        return resultados

    # ========================================================================
    # UTILIDAD DE DIAGNÓSTICO
    # ========================================================================

    def obtener_pesos_termino(self, termino):
        """
        Devuelve los pesos TF-IDF de un término en todos los documentos.

        ENTRADA:
            termino: término normalizado.

        SALIDA:
            Lista de tuplas (id_documento, tf, idf, peso).

        USO:
            Verificación manual de los cálculos en la tesis.
        """

        idf = self.calcular_idf(termino)

        postings = obtener_posting_compatible(self.indice, termino)

        return [
            (
                id_documento,
                self.calcular_tf(termino, id_documento),
                idf,
                self.calcular_tf(termino, id_documento) * idf,
            )
            for id_documento in postings
        ]
