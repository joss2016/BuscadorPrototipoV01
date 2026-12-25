"""
===============================================================================
PROYECTO: Prototipo de búsqueda de trabajos de grado
SISTEMA: Comparación de los métodos Booleano, TF-IDF y BM25

ARCHIVO: apps/busqueda/base.py
MÓDULO: Interfaz común e índice invertido de los motores de búsqueda
VERSIÓN: 1.0
FECHA: 08/12/2026

DESCRIPCIÓN:
    Define la clase MotorBusqueda, de la que heredan los tres motores:
    MotorBooleano, MotorTFIDF y MotorBM25.

    Al compartir esta clase base, los tres métodos:

        1. Reciben exactamente los mismos documentos y el mismo texto
           (el campo texto_busqueda_combinado ya normalizado en la base
           de datos).
        2. Usan exactamente el mismo preprocesamiento y el mismo
           índice invertido.
        3. Devuelven exactamente la misma estructura de resultado.

    Esa uniformidad es lo que hace metodológicamente válida la
    comparación de precisión, recall y F1: la única diferencia entre
    los tres resultados es el modelo de ranking.

ESTRUCTURA DE RESULTADO (común a los tres métodos):

    {
        "id_documento": int,
        "titulo": str,
        "autor": str,
        "anio": int,
        "puntaje": float,
        "posicion": int,
        "detalle": str,      # explicación del puntaje para la interfaz
    }

ÍNDICE INVERTIDO:

    termino -> { id_documento: cantidad_de_apariciones }

    Se construye una sola vez y se comparte entre los tres motores
    dentro de la misma consulta. En repositorios de decenas o cientos
    de documentos, construirlo en memoria es suficientemente rápido.

DEPENDENCIAS:
    - apps.busqueda.preprocesamiento
    - apps.documentos.repositorio_documentos (obtención de documentos)

IMPORTANTE:
    El índice NO reduce los términos de los documentos. El motor
    Booleano necesita comparar prefijos, y los motores TF-IDF y BM25
    operan sobre los términos completos normalizados.
===============================================================================
"""

from abc import ABC, abstractmethod

from apps.busqueda.preprocesamiento import (
    normalizar_texto,
    tokenizar,
    quitar_palabras_vacias,
)


# ============================================================================
# 1. UTILIDADES DE ÍNDICE
# ============================================================================

def construir_indice_invertido(documentos):
    """
    Construye el índice invertido a partir de los documentos.

    ENTRADA:
        documentos: lista de diccionarios con al menos las claves
                    id_documento, titulo, autor, anio y texto.

    SALIDA:
        Tupla (indice, longitudes):
            indice:     { termino: { id_documento: frecuencia } }
            longitudes: { id_documento: cantidad de términos }

    NOTA:
        Se descartan las palabras vacías para los tres métodos, de modo
        que la diferencia entre ellos sea exclusivamente el modelo de
        ranking.
    """

    indice = {}
    longitudes = {}

    for documento in documentos:

        id_documento = documento["id_documento"]

        terminos = quitar_palabras_vacias(
            tokenizar(normalizar_texto(documento.get("texto", "")))
        )

        longitudes[id_documento] = len(terminos)

        for termino in terminos:

            postings = indice.setdefault(termino, {})

            postings[id_documento] = postings.get(id_documento, 0) + 1

    return indice, longitudes


def obtener_posting_compatible(indice, termino, permitir_variantes=True):
    """
    Recupera las apariciones de un término, admitiendo prefijos.

    ENTRADA:
        indice: índice invertido.
        termino: término de la consulta (ya reducido morfológicamente).
        permitir_variantes: si es True (predeterminado), además del
            término literal se suman los términos del índice
            compatibles. Si es False, se devuelve solo el término
            literal.

    SALIDA:
        Diccionario { id_documento: frecuencia } acumulado.

    CRITERIOS:
        - Se suman SIEMPRE el término literal (si existe) y los términos
          compatibles del índice.
        - Compatible significa que el término del índice empieza por el
          de la consulta o comparte sus primeros 4 caracteres. Así
          "ciencia" (consulta reducida de "ciencias") alcanza también
          "ciencias", y "sistema" alcanza "sistemas".

    DEFECTO CORREGIDO (sprint 04):
        Antes, si el término existía literalmente en el índice se
        devolvía SOLO ese posting y no se buscaban variantes. Con la
        consulta "... ciencias de la computación", el término reducido
        "ciencia" existe como palabra en otros documentos, de modo que
        no alcanzaba los documentos que solo dicen "ciencias".

        Consecuencia: la consulta completa con el operador AND devolvía
        CERO resultados aunque el título exacto de un trabajo contuviera
        todas las palabras (el AND exigía "ciencia", y ese documento
        solo tiene "ciencias").

    IMPORTANTE:
        Este criterio es parte del modelo de recuperación y debe
        describirse en la tesis. Es necesario porque los documentos
        están en plural ("ciencias", "sistemas") y la consulta se
        reduce ("ciencia", "sistema").
    """

    literal = indice.get(termino)

    if not permitir_variantes:
        return dict(literal) if literal else {}

    acumulado = dict(literal) if literal else {}

    raiz = termino[:4] if len(termino) >= 4 else termino

    for termino_indice, postings in indice.items():

        # El término literal ya está sumado.
        if termino_indice == termino:
            continue

        if termino_indice.startswith(termino) or (
            len(raiz) >= 4 and termino_indice.startswith(raiz)
        ):
            for id_documento, frecuencia in postings.items():
                acumulado[id_documento] = (
                    acumulado.get(id_documento, 0) + frecuencia
                )

    return acumulado


# ============================================================================
# 2. CLASE BASE ABSTRACTA
# ============================================================================

class MotorBusqueda(ABC):
    """
    Clase base de los motores de recuperación.

    ATRIBUTOS:
        nombre: identificador del método (BOOLEANO, TFIDF, BM25).
        documentos: lista de documentos del repositorio.
        indice: índice invertido termino -> { documento: frecuencia }.
        longitudes: longitud en términos de cada documento.
        total_documentos: número de documentos del repositorio.
        longitud_promedio: promedio de términos por documento.

    MÉTODOS:
        buscar(consulta, limite): implementado por cada subclase.
        _resultado(): construye la estructura de resultado común.
    """

    nombre = "BASE"

    def __init__(self, documentos):
        """
        Prepara el motor con los documentos del repositorio.

        ENTRADA:
            documentos: lista de diccionarios con id_documento, titulo,
                        autor, anio y texto (texto_busqueda_combinado).

        SALIDA:
            No devuelve valor.
        """

        self.documentos = documentos

        self.documentos_por_id = {
            documento["id_documento"]: documento
            for documento in documentos
        }

        self.indice, self.longitudes = construir_indice_invertido(documentos)

        self.total_documentos = len(documentos)

        if self.total_documentos:

            self.longitud_promedio = (
                sum(self.longitudes.values()) / self.total_documentos
            )

        else:

            self.longitud_promedio = 0.0

    @abstractmethod
    def buscar(self, consulta, limite=10):
        """
        Ejecuta la recuperación.

        ENTRADA:
            consulta: texto escrito por el usuario.
            limite: cantidad máxima de resultados.

        SALIDA:
            Lista de resultados ordenados por relevancia (ver estructura
            en la cabecera del módulo).
        """
        raise NotImplementedError

    def _resultado(self, id_documento, puntaje, posicion, detalle=""):
        """
        Construye un resultado uniforme.

        ENTRADA:
            id_documento: documento recuperado.
            puntaje: valor calculado por el método.
            posicion: posición en el ranking (1 = primero).
            detalle: explicación legible del puntaje.

        SALIDA:
            Diccionario con los datos que necesita la interfaz.
        """

        documento = self.documentos_por_id[id_documento]

        return {
            "id_documento": id_documento,
            "titulo": documento.get("titulo"),
            "autor": documento.get("autor"),
            "anio": documento.get("anio"),
            "puntaje": round(float(puntaje), 6),
            "posicion": posicion,
            "detalle": detalle,
        }
