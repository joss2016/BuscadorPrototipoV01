"""
===============================================================================
PROYECTO: Prototipo de búsqueda de trabajos de grado
SISTEMA: Comparación de los métodos Booleano, TF-IDF y BM25

ARCHIVO: apps/busqueda/booleano.py
MÓDULO: Motor de búsqueda Booleano
VERSIÓN: 1.0
FECHA: 08/12/2026

DESCRIPCIÓN:
    Implementa el modelo de recuperación booleano clásico.

    En este modelo un documento es RELEVANTE o NO RELEVANTE: no existe
    un orden por grado de relevancia. Un documento se recupera si
    cumple la expresión lógica construida con los términos de la
    consulta.

OPERADORES SOPORTADOS:

    AND  (intersección)   -> "redes AND neuronales"
    OR   (unión)          -> "redes OR neuronales"
    NOT  (exclusión)      -> "redes NOT neuronales"

    También se aceptan los símbolos:
        +  o  &&   equivalente a AND
        |  o  ||   equivalente a OR
        -          equivalente a NOT

SEMÁNTICA DE NOT:
    NOT no se interpreta como "el conjunto complementario del término"
    (que en una expresión OR haría que el resultado contuviera casi
    todo el repositorio), sino como EXCLUSIÓN del conjunto acumulado:

        "recuperacion NOT informacion"  ->  documentos con recuperacion
                                           que NO contienen informacion.

    Una negación al comienzo de la consulta ("NOT redes") sí se aplica
    sobre el universo de documentos, porque no hay conjunto acumulado
    previo.

OPERADOR POR DEFECTO:

    OR. Se elige OR porque permite que el método Booleano devuelva un
    conjunto de documentos comparable en tamaño al de TF-IDF y BM25,
    lo que hace posible calcular recall. Con AND estricto, la mayoría
    de las consultas devolvería muy pocos documentos y el recall sería
    siempre cero, lo que no permitiría comparar los métodos.

    El operador puede cambiarse desde la interfaz o desde el parámetro
    operador_predeterminado, y queda registrado en la base de datos
    (consultas.parametros_booleano) para la trazabilidad de la tesis.

ORDEN DE LOS RESULTADOS:

    El modelo booleano no define ranking. Para que la interfaz pueda
    mostrar tres columnas comparables, los documentos se ordenan por
    cantidad de términos de la consulta que contienen (de mayor a
    menor), y en caso de empate por identificador. Ese orden es
    determinista y queda documentado entre las decisiones del
    prototipo. El puntaje informado es la cantidad de términos
    coincidentes.

DEPENDENCIAS:
    - apps.busqueda.base.MotorBusqueda
    - apps.busqueda.preprocesamiento

IMPORTANTE:
    - La negación se aplica al conjunto de documentos que contienen
      el término.
    - La expresión se evalúa de izquierda a derecha, sin precedencia
      de operadores, porque las consultas del prototipo son cortas.
===============================================================================
"""

from apps.busqueda.base import MotorBusqueda, obtener_posting_compatible
from apps.busqueda.preprocesamiento import (
    extraer_terminos_consulta,
    normalizar_texto,
)


# ============================================================================
# 1. DEFINIR EL MOTOR
# ============================================================================

class MotorBooleano(MotorBusqueda):
    """
    Motor de recuperación booleano.
    """

    nombre = "BOOLEANO"

    # Operadores reconocidos.
    PALABRAS_OPERADORES = {
        "AND": "AND",
        "Y": "AND",
        "OR": "OR",
        "O": "OR",
        "NOT": "NOT",
        "NO": "NOT",
    }

    SIMBOLOS_OPERADORES = {
        "+": "AND",
        "&&": "AND",
        "|": "OR",
        "||": "OR",
        "-": "NOT",
    }

    def analizar_consulta(self, consulta):
        """
        Separa la consulta en términos y operadores.

        ENTRADA:
            consulta: texto escrito por el usuario.

        SALIDA:
            Lista de tuplas (tipo, valor), donde tipo es "TERMINO" u
            "OPERADOR".

        EJEMPLO:
            "redes AND neuronales NOT difusas"
            -> [("TERMINO", "red"), ("OPERADOR", "AND"),
                ("TERMINO", "neuronal"), ("OPERADOR", "NOT"),
                ("TERMINO", "difus")]
        """

        texto = normalizar_texto(consulta)

        if not texto:
            return []

        elementos = []

        for pieza in texto.split():

            pieza_mayuscula = pieza.upper()

            # Símbolos de operador.
            if pieza in self.SIMBOLOS_OPERADORES:

                elementos.append(
                    ("OPERADOR", self.SIMBOLOS_OPERADORES[pieza])
                )

                continue

            # Palabras de operador.
            if pieza_mayuscula in self.PALABRAS_OPERADORES:

                elementos.append(
                    ("OPERADOR", self.PALABRAS_OPERADORES[pieza_mayuscula])
                )

                continue

            # Término: se procesa igual que en los otros motores.
            for termino in extraer_terminos_consulta(pieza):

                elementos.append(("TERMINO", termino))

        return elementos

    def buscar(self, consulta, limite=10, operador_predeterminado="OR"):
        """
        Ejecuta la recuperación booleana.

        ENTRADA:
            consulta: texto escrito por el usuario.
            limite: cantidad máxima de resultados.
            operador_predeterminado: operador entre términos consecutivos
                                     que no tienen operador explícito
                                     ("OR" o "AND").

        SALIDA:
            Lista de resultados ordenados por cantidad de términos
            coincidentes.

        PROCESO:
            1. Analizar la consulta en términos y operadores.
            2. Convertir cada término en el conjunto de documentos que
               lo contienen (usando prefijos para cubrir plurales).
            3. Aplicar las operaciones lógicas en orden.
            4. Ordenar y limitar.
        """

        elementos = self.analizar_consulta(consulta)

        if not elementos:
            return []

        # Por defecto, cualquier operador desconocido se trata como el
        # operador predeterminado.
        operador_por_defecto = operador_predeterminado.upper()

        if operador_por_defecto not in ("AND", "OR"):
            operador_por_defecto = "OR"

        universo = set(self.documentos_por_id.keys())

        # --------------------------------------------------------------------
        # Conjunto acumulado y contador de coincidencias por documento.
        # --------------------------------------------------------------------

        conjunto_actual = None
        operador_pendiente = operador_por_defecto
        negar_siguiente = False

        conteo_coincidencias = {}
        terminos_coincidentes = {}

        for tipo, valor in elementos:

            if tipo == "OPERADOR":

                if valor == "NOT":
                    negar_siguiente = True
                else:
                    operador_pendiente = valor

                continue

            # ------------------------------------------------------------------
            # Cada término genera el conjunto de documentos que lo contienen.
            #
            # Un término negado no suma coincidencias: excluye documentos,
            # no aporta al orden de los resultados.
            # ------------------------------------------------------------------

            es_negado = negar_siguiente

            postings = obtener_posting_compatible(self.indice, valor)

            # Para un término negado, el conjunto relevante son los
            # documentos que SÍ lo contienen: se restarán del acumulado.
            # Para un término normal, el conjunto son los que lo
            # contienen y se unirán o intersectarán.
            conjunto_termino = set(postings.keys())

            negar_siguiente = False

            # ------------------------------------------------------------------
            # Combinar con el resultado acumulado.
            # ------------------------------------------------------------------

            if conjunto_actual is None:

                # Una negación al comienzo de la consulta se aplica
                # sobre el universo de documentos.
                if es_negado:
                    conjunto_actual = universo - conjunto_termino
                else:
                    conjunto_actual = conjunto_termino

            elif es_negado:

                # La negación excluye los documentos que contienen
                # el término, con independencia del operador previo.
                conjunto_actual = conjunto_actual - conjunto_termino

            elif operador_pendiente == "AND":

                conjunto_actual = conjunto_actual & conjunto_termino

            else:

                conjunto_actual = conjunto_actual | conjunto_termino

            # ------------------------------------------------------------------
            # Registrar la coincidencia para el orden de los resultados.
            #
            # Solo se cuentan los documentos que contienen el término
            # (no los negados), porque el puntaje representa cuántos
            # términos de la consulta aparecen en el documento.
            # ------------------------------------------------------------------

            if not es_negado:

                for id_documento in postings:
                    conteo_coincidencias[id_documento] = (
                        conteo_coincidencias.get(id_documento, 0) + 1
                    )
                    terminos_coincidentes.setdefault(
                        id_documento, []
                    ).append(valor)

            operador_pendiente = operador_por_defecto

        if not conjunto_actual:
            return []

        # --------------------------------------------------------------------
        # Ordenar y construir los resultados.
        # --------------------------------------------------------------------

        documentos_ordenados = sorted(
            conjunto_actual,
            key=lambda id_documento: (
                -conteo_coincidencias.get(id_documento, 0),
                id_documento,
            ),
        )

        resultados = []

        for posicion, id_documento in enumerate(
            documentos_ordenados[:limite],
            start=1,
        ):

            coincidencias = conteo_coincidencias.get(id_documento, 0)

            terminos = terminos_coincidentes.get(id_documento, [])

            resultados.append(
                self._resultado(
                    id_documento,
                    puntaje=coincidencias,
                    posicion=posicion,
                    detalle="Términos coincidentes: "
                            + ", ".join(terminos),
                )
            )

        return resultados

    def obtener_terminos_de_consulta(self, consulta):
        """
        Devuelve solo los términos de la consulta, sin operadores.

        ENTRADA:
            consulta: texto escrito por el usuario.

        SALIDA:
            Lista de términos.

        USO:
            La interfaz y el registro de la consulta necesitan conocer
            los términos efectivamente aplicados.
        """

        return [
            valor
            for tipo, valor in self.analizar_consulta(consulta)
            if tipo == "TERMINO"
        ]
