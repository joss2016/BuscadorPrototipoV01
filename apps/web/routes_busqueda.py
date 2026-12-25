"""
===============================================================================
PROYECTO: Prototipo de búsqueda de trabajos de grado
SISTEMA: Comparación de los métodos Booleano, TF-IDF y BM25

ARCHIVO: apps/web/routes_busqueda.py
MÓDULO: Controlador de la interfaz de búsqueda
VERSIÓN: 1.0
FECHA: 08/12/2026

DESCRIPCIÓN:
    Atiende la página principal del prototipo: el formulario de
    consulta y la vista de resultados en tres columnas.

    En esta primera entrega (esqueleto) la página de búsqueda se
    muestra correctamente, pero los motores de recuperación todavía
    no están implementados. El resultado queda preparado para que,
    al integrarlos, solo sea necesario reemplazar el diccionario
    RESULTADOS_VACIOS por la llamada real a cada motor.

RUTAS:

    1. GET /          -> Redirige al ingreso o a la búsqueda.
    2. GET /busqueda  -> Muestra el formulario y las tres columnas.

ARQUITECTURA:
    Esta ruta actúa como CONTROLADOR: valida la sesión del usuario,
    prepara los datos de la vista y la renderiza. La lógica de
    recuperación vivirá en apps/busqueda/ y la de persistencia en
    apps/busquedas_registradas/.

DEPENDENCIAS:
    - Flask.
    - apps.web.app: fábrica de la aplicación (importación diferida).

===============================================================================
"""

from flask import (
    Blueprint,
    flash,
    g,
    redirect,
    render_template,
    request,
    url_for,
)

from apps.busqueda.comparador import ejecutar_busqueda_comparativa
from apps.busqueda.preprocesamiento import normalizar_texto
from apps.documentos.repositorio_documentos import (
    contar_documentos,
    obtener_documento_detalle,
)
from apps.evaluacion.repositorio_evaluacion import (
    obtener_documento_con_juicio,
    obtener_juicios,
    registrar_consulta,
    registrar_resultados,
)


# ============================================================================
# 1. DEFINIR EL BLUEPRINT
# ============================================================================

bp_busqueda = Blueprint(
    "busqueda",
    __name__,
    url_prefix="",
)

# Cantidad de resultados que devuelve cada método para cada consulta.
LIMITE_RESULTADOS = 10

# Tamaño de página por defecto en la interfaz.
#
# El cliente pidió que la búsqueda muestre los primeros 100 resultados
# por defecto. Con tres columnas, esto significa hasta 300 tarjetas por
# página, por lo que el selector permite reducirlo a 10, 20 o 50 cuando
# el usuario prefiera una vista más ligera.
TAMANO_PAGINA_PREDETERMINADO = 10

# Tamaños de página permitidos (selector de la interfaz).
TAMANOS_PAGINA = (10, 20, 50, 100, 200, 500)

# Límite máximo interno que devuelve cada motor.
#
# Se usa el mayor tamaño de página posible porque el usuario necesita
# poder paginar sobre el conjunto completo de coincidencias. Si el
# repositorio crece por encima del valor máximo, la paginación mostrará
# las primeras LIMITE_MAXIMO coincidencias y lo indicará en la interfaz.
LIMITE_MAXIMO = 500

# Tamaño del conjunto que se registra para el EXPERIMENTO.
#
# Las métricas se calculan sobre los primeros 10 resultados de cada
# método (aunque el usuario vea páginas más grandes). Esto mantiene la
# comparación consistente con el diseño experimental.
TAMANO_EVALUACION = 10

# Juicio mínimo (escala 1 a 10) para considerar un documento relevante.
# Es el umbral con el que se calculan las métricas.
UMBRAL_RELEVANCIA = 7


# ============================================================================
# 2. ESTRUCTURA DE RESULTADOS POR DEFECTO
# ============================================================================

def resultados_vacios():
    """
    Construye la estructura de resultados de los tres métodos.

    ENTRADA:
        No recibe parámetros.

    SALIDA:
        Diccionario con una lista vacía por cada método.

    USO FUTURO:
        Cuando se implementen los motores, esta función se reemplazará
        por una llamada del tipo:

            resultados = ejecutar_busqueda_comparativa(
                texto_consulta,
                limite=10,
            )

        Manteniendo exactamente las claves "BOOLEANO", "TFIDF" y "BM25",
        la plantilla no necesitará cambios.
    """

    return {
        "BOOLEANO": [],
        "TFIDF": [],
        "BM25": [],
    }


# ============================================================================
# 3. RUTA: INICIO
# ============================================================================

@bp_busqueda.route("/")
def inicio():
    """
    Redirige al ingreso si no hay usuario o a la búsqueda si lo hay.

    ENTRADA:
        No recibe parámetros.

    SALIDA:
        Redirección HTTP 302.
    """

    if not g.usuario:
        return redirect(url_for("usuarios.ingreso"))

    return redirect(url_for("busqueda.pagina_busqueda"))


# ============================================================================
# 4. RUTA: PÁGINA DE BÚSQUEDA
# ============================================================================

@bp_busqueda.route("/busqueda", methods=["GET", "POST"])
def pagina_busqueda():
    """
    Muestra el formulario de consulta y los resultados de los tres métodos.

    ENTRADA:
        GET:  sin parámetros.
        POST: campo "consulta" con el criterio de búsqueda.

    SALIDA:
        Plantilla busqueda.html con la consulta y los resultados de
        cada método (vacío en esta versión).

    PROCESO:
        1. Verificar que exista un usuario identificado.
        2. Leer y validar el criterio de búsqueda.
        3. Obtener los resultados de los tres métodos.
        4. Renderizar la vista de tres columnas.
    """

    # ------------------------------------------------------------------------
    # 1. Control de acceso.
    # ------------------------------------------------------------------------

    if not g.usuario:

        return redirect(url_for("usuarios.ingreso"))

    # ------------------------------------------------------------------------
    # 2. Leer el criterio de búsqueda y los parámetros de paginación.
    # ------------------------------------------------------------------------

    consulta = ""

    if request.method == "POST":

        consulta = (request.form.get("consulta") or "").strip()

    else:

        consulta = (request.args.get("consulta") or "").strip()

    operador = request.values.get("operador") or "OR"

    if operador not in ("OR", "AND"):
        operador = "OR"

    # ------------------------------------------------------------------------
    # TAMAÑO DE PÁGINA Y NÚMERO DE PÁGINA.
    #
    # El tamaño se valida contra la lista permitida: si llega un valor
    # arbitrario (desde la URL) se usa el predeterminado.
    # ------------------------------------------------------------------------

    tamano_pagina = request.values.get("tamano", type=int) or TAMANO_PAGINA_PREDETERMINADO

    if tamano_pagina not in TAMANOS_PAGINA:
        tamano_pagina = TAMANO_PAGINA_PREDETERMINADO

    numero_pagina = request.values.get("pagina", type=int) or 1

    if numero_pagina < 1:
        numero_pagina = 1

    # ------------------------------------------------------------------------
    # 3. Resultados de los tres métodos.
    #
    # Se recupera el TOTAL de documentos por método (sin límite) y se
    # corta la porción correspondiente a la página solicitada.
    #
    # NOTA METODOLÓGICA IMPORTANTE:
    #   El experimento de la tesis se evalúa siempre sobre los primeros
    #   TAMANO_EVALUACION resultados de cada método (por defecto 10).
    #   La paginación es una función de CONSULTA del usuario y no cambia
    #   el conjunto evaluado: las métricas se recalculan con los juicios
    #   y con los resultados registrados, no con lo que se está viendo.
    # ------------------------------------------------------------------------

    resultados = resultados_vacios()

    busqueda_realizada = bool(consulta)

    ejecucion = None

    total_documentos = contar_documentos()

    id_consulta = None
    juicios = {}

    # Totales por método (para paginar) y porción de la página actual.
    totales_por_metodo = dict(resultados_vacios())
    resultado_paginado = resultados_vacios()

    total_paginas = 1

    if busqueda_realizada and total_documentos:

        # --------------------------------------------------------------------
        # El motor recupera TODOS los documentos coincidentes.
        #
        # El límite alto se debe a que el usuario necesita paginar sobre
        # el conjunto completo. La evaluación experimental usa solo los
        # primeros resultados (ver TAMANO_EVALUACION).
        # --------------------------------------------------------------------

        ejecucion = ejecutar_busqueda_comparativa(
            consulta,
            limite=LIMITE_MAXIMO,
            operador_booleano=operador,
        )

        resultados = ejecucion["resultados"]

        totales_por_metodo = {
            metodo: len(lista) for metodo, lista in resultados.items()
        }

        # El método con más resultados determina el número de páginas.
        total_resultados = max(totales_por_metodo.values(), default=0)

        total_paginas = max(
            1,
            (total_resultados + tamano_pagina - 1) // tamano_pagina,
        )

        if numero_pagina > total_paginas:
            numero_pagina = total_paginas

        inicio = (numero_pagina - 1) * tamano_pagina
        fin = inicio + tamano_pagina

        resultado_paginado = {
            metodo: lista[inicio:fin]
            for metodo, lista in resultados.items()
        }

        # --------------------------------------------------------------------
        # REGISTRO EXPERIMENTAL.
        #
        # POST -> nueva consulta: se registra.
        # GET  -> navegación (página o tamaño): NO se registra otra vez.
        #         Se reutiliza la consulta indicada en "id_consulta" para
        #         no inflar la tabla consultas cada vez que se pagina.
        # --------------------------------------------------------------------

        if request.method == "POST":

            id_consulta = registrar_consulta(
                id_usuario=g.usuario["id_usuario"],
                texto_consulta=consulta,
                texto_normalizado=normalizar_texto(consulta),
                id_sesion=(g.sesion or {}).get("id_sesion"),
                limite_resultados=TAMANO_EVALUACION,
                umbral_relevancia=UMBRAL_RELEVANCIA,
                parametros_booleano=ejecucion["parametros"]["booleano"],
                parametros_tfidf=ejecucion["parametros"]["tfidf"],
                parametros_bm25=ejecucion["parametros"]["bm25"],
                total_documentos_repositorio=ejecucion["total_documentos"],
            )

            registrar_resultados(
                id_consulta,
                {
                    metodo: lista[:TAMANO_EVALUACION]
                    for metodo, lista in resultados.items()
                },
            )

        else:

            id_consulta = request.args.get("id_consulta", type=int)

        if id_consulta:

            juicios = obtener_juicios(
                id_consulta,
                id_usuario=g.usuario["id_usuario"],
            )

    elif busqueda_realizada:

        flash(
            "El repositorio no contiene documentos con texto indexado. "
            "Registre trabajos de grado desde el módulo de carga.",
            "aviso",
        )

    # ------------------------------------------------------------------------
    # 4. Renderizar la vista.
    # ------------------------------------------------------------------------

    return render_template(
        "busqueda.html",
        consulta=consulta,
        resultados=resultado_paginado,
        totales_por_metodo=totales_por_metodo,
        busqueda_realizada=busqueda_realizada,
        total_documentos=total_documentos,
        ejecucion=ejecucion,
        operador=operador,
        id_consulta=id_consulta,
        juicios=juicios,
        umbral=UMBRAL_RELEVANCIA,
        pagina=numero_pagina,
        tamano=tamano_pagina,
        total_paginas=total_paginas,
        tamano_evaluacion=TAMANO_EVALUACION,
    )


# ============================================================================
# 5. RUTA: PÁGINA DE DETALLE DE UN DOCUMENTO (PENDIENTE)
# ============================================================================

@bp_busqueda.route("/documento/<int:id_documento>")
def detalle_documento(id_documento):
    """
    Muestra el detalle de un trabajo de grado en una ventana aparte.

    ENTRADA:
        id_documento: identificador del documento.

        Parámetros de contexto (query, todos opcionales). Se usan para
        reconstruir la consulta y volver a ella desde el detalle:

            id_consulta: consulta desde la que se abrió el documento.
            consulta:    texto de la búsqueda.
            operador:    OR o AND.
            pagina:      número de página de resultados.
            tamano:      tamaño de página.
            metodo:      columna desde la que se abrió (BOOLEANO,
                         TFIDF, BM25) para resaltar el origen.

    SALIDA:
        Plantilla detalle.html.

    COMPORTAMIENTO:
        - Si se recibe id_consulta, se muestra el control de relevancia
          conectado a esa consulta.
        - Si se recibe consulta, se construye el enlace "Volver a los
          resultados" que regresa EXACTAMENTE a la misma página y con
          los mismos filtros.
    """

    if not g.usuario:

        return redirect(url_for("usuarios.ingreso"))

    documento = obtener_documento_detalle(id_documento)

    if not documento:

        return render_template("detalle.html", documento=None), 404

    # ------------------------------------------------------------------------
    # Contexto de la búsqueda de origen.
    # ------------------------------------------------------------------------

    id_consulta = request.args.get("id_consulta", type=int)

    consulta = (request.args.get("consulta") or "").strip()

    operador = request.args.get("operador") or "OR"

    if operador not in ("OR", "AND"):
        operador = "OR"

    pagina = request.args.get("pagina", type=int) or 1

    tamano = request.args.get("tamano", type=int) or TAMANO_PAGINA_PREDETERMINADO

    if tamano not in TAMANOS_PAGINA:
        tamano = TAMANO_PAGINA_PREDETERMINADO

    metodo = (request.args.get("metodo") or "").upper()

    if metodo not in ("BOOLEANO", "TFIDF", "BM25"):
        metodo = ""

    # ------------------------------------------------------------------------
    # Enlace de vuelta a los resultados.
    #
    # Se construye con los MISMOS parámetros para que el usuario regrese
    # a la página exacta en la que estaba, no a la primera.
    # ------------------------------------------------------------------------

    if consulta:

        url_volver = url_for(
            "busqueda.pagina_busqueda",
            consulta=consulta,
            operador=operador,
            pagina=pagina,
            tamano=tamano,
            id_consulta=id_consulta,
        )

    else:

        url_volver = url_for("busqueda.pagina_busqueda")

    # ------------------------------------------------------------------------
    # Juicio previo del usuario.
    # ------------------------------------------------------------------------

    relevancia_previa = None

    if id_consulta:

        juicio = obtener_documento_con_juicio(
            id_consulta,
            id_documento,
            g.usuario["id_usuario"],
        )

        if juicio:
            relevancia_previa = juicio["relevancia"]

    return render_template(
        "detalle.html",
        documento=documento,
        id_consulta=id_consulta,
        relevancia_previa=relevancia_previa,
        umbral=UMBRAL_RELEVANCIA,
        url_volver=url_volver,
        consulta_origen=consulta,
        metodo_origen=metodo,
        pagina_origen=pagina,
        tamano_origen=tamano,
    )
