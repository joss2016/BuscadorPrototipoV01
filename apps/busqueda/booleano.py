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
            4. Si con el operador elegido NO hay resultados y la consulta
               no tiene operadores explícitos, repetir con el otro
               operador y anteponer esos resultados (ver ESTRATEGIA).
            5. Ordenar, quitar duplicados y limitar.

        ESTRATEGIA AND -> OR (decisión del sprint 04):

            Una consulta booleana exige que se cumpla la expresión
            lógica. Con AND estricto, un solo término que no aparezca en
            el documento elimina ese documento, aunque su título
            coincida casi por completo; eso producía consultas de título
            con CERO resultados.

            Para que el método sea útil sin dejar de ser booleano, cuando
            el resultado con el operador elegido es VACÍO se prueba el
            otro operador y:

                - los documentos de la primera evaluación (los que
                  cumplían el operador elegido) van primero;
                - se añaden los del operador alternativo que no estuvieran
                  ya en la lista (intersección de conjuntos: un documento
                  nunca aparece dos veces);
                - el detalle de cada resultado indica con qué operador se
                  cumplió.

            El resultado se registra en parametros_booleano con el
            operador efectivamente aplicado (incluido el respaldo), para
            que el experimento siga siendo reproducible.

            Si el usuario escribió operadores explícitos ("y", "o",
            "no", +, |, -), NO se aplica respaldo: su expresión lógica se
            respeta tal cual.
        """

        elementos = self.analizar_consulta(consulta)

        if not elementos:
            return []

        operador_por_defecto = operador_predeterminado.upper()

        if operador_por_defecto not in ("AND", "OR"):
            operador_por_defecto = "OR"

        hay_operadores_explicitos = any(
            tipo == "OPERADOR" for tipo, _ in elementos
        )

        conjunto, conteo, terminos = self._evaluar(
            elementos,
            operador_por_defecto,
        )

        operador_aplicado = operador_por_defecto
        operador_respaldo = None

        # --------------------------------------------------------------------
        # RESPALDO CON EL OPERADOR ALTERNO.
        # --------------------------------------------------------------------

        if not conjunto and not hay_operadores_explicitos:

            alternativo = "OR" if operador_por_defecto == "AND" else "AND"

            conjunto_alterno, conteo_alterno, terminos_alterno = self._evaluar(
                elementos,
                alternativo,
            )

            if conjunto_alterno:

                conjunto = conjunto_alterno
                conteo = conteo_alterno
                terminos = terminos_alterno

                operador_aplicado = alternativo
                operador_respaldo = alternativo

        if not conjunto:
            return []

        # --------------------------------------------------------------------
        # Ordenar y construir los resultados.
        #
        # El modelo booleano no produce un ranking. Para que la columna sea
        # utilizable se ordena por:
        #
        #   1. Cantidad de términos de la consulta presentes en el documento
        #      (de mayor a menor).
        #   2. A igual cantidad, proporción de esos términos respecto de la
        #      longitud del documento (un documento corto que contiene todos
        #      los términos es más específico que uno largo).
        #   3. Identificador, para que el orden sea determinista.
        #
        # El puntaje informado es la cantidad de términos coincidentes, que
        # es el valor propio del modelo booleano. La proporción solo se usa
        # como desempate y se muestra en el detalle.
        # --------------------------------------------------------------------

        def clave_orden(id_documento):

            coincidencias = conteo.get(id_documento, 0)

            longitud = self.longitudes.get(id_documento, 0) or 1

            cobertura = coincidencias / longitud

            return (-coincidencias, -cobertura, id_documento)

        # set() garantiza que un documento no se repita aunque aparezca en
        # más de un conjunto.
        documentos_ordenados = sorted(set(conjunto), key=clave_orden)

        resultados = []

        for posicion, id_documento in enumerate(
            documentos_ordenados[:limite],
            start=1,
        ):

            coincidencias = conteo.get(id_documento, 0)

            lista_terminos = terminos.get(id_documento, [])

            longitud = self.longitudes.get(id_documento, 0) or 1

            nota_respaldo = (
                f". Sin resultados con {operador_por_defecto}: "
                f"se muestran los de {operador_respaldo}"
                if operador_respaldo
                else ""
            )

            resultados.append(
                self._resultado(
                    id_documento,
                    puntaje=coincidencias,
                    posicion=posicion,
                    detalle=(
                        f"Términos coincidentes: {coincidencias} "
                        f"({', '.join(lista_terminos)}); "
                        f"cobertura del documento: {coincidencias / longitud:.2%}"
                        f". Operador: {operador_aplicado}{nota_respaldo}"
                    ),
                )
            )

        self.ultimo_operador_aplicado = operador_aplicado
        self.ultimo_operador_respaldo = operador_respaldo

        return resultados

    def _evaluar(self, elementos, operador_por_defecto):
        """
        Evalúa la expresión booleana con un operador por defecto.

        ENTRADA:
            elementos: salida de analizar_consulta().
            operador_por_defecto: "AND" u "OR" para términos sin
                                  operador explícito.

        SALIDA:
            Tupla (conjunto, conteo, terminos):
                conjunto: set de id_documento que cumplen la expresión.
                conteo:   { id_documento: cantidad de términos coincidentes }.
                terminos: { id_documento: [términos coincidentes] }.
        """

        universo = set(self.documentos_por_id.keys())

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

            es_negado = negar_siguiente

            postings = obtener_posting_compatible(self.indice, valor)

            conjunto_termino = set(postings.keys())

            negar_siguiente = False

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

            if not es_negado:

                for id_documento in postings:
                    conteo_coincidencias[id_documento] = (
                        conteo_coincidencias.get(id_documento, 0) + 1
                    )
                    terminos_coincidentes.setdefault(
                        id_documento, []
                    ).append(valor)

            operador_pendiente = operador_por_defecto

        return (
            conjunto_actual or set(),
            conteo_coincidencias,
            terminos_coincidentes,
        )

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
