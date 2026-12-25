"""
===============================================================================
PROYECTO: Prototipo de búsqueda de trabajos de grado
SISTEMA: Comparación de los métodos Booleano, TF-IDF y BM25

ARCHIVO: apps/web/routes_evaluacion.py
MÓDULO: Controlador de evaluación, métricas y estadística
VERSIÓN: 1.0
FECHA: 10/12/2026

DESCRIPCIÓN:
    Atiende el registro de la relevancia de los documentos y la
    visualización de los resultados experimentales.

RUTAS:

    1. POST /evaluacion/relevancia
       Guarda la relevancia (1 a 10) de un documento en el contexto de
       una consulta. Se invoca desde las tres columnas de resultados y
       desde la página de detalle mediante JavaScript (fetch).

    2. GET  /evaluacion/consulta/<id>
       Recalcula y muestra las métricas de una consulta concreta.

    3. GET  /evaluacion/metricas
       Panel de resultados: tablas de métricas, promedios por método,
       gráfico comparativo y contraste estadístico.

RESPUESTAS DE /evaluacion/relevancia:

    JSON, para que la interfaz actualice el contador sin recargar:
        {
            "guardado": true,
            "relevancia": 8,
            "relevante": true,
            "umbral": 7,
            "evaluados": 3,
            "total": 10,
            "mensaje": "..."
        }

DEPENDENCIAS:
    - Flask: request, jsonify, g, render_template, redirect.
    - apps.evaluacion.repositorio_evaluacion
    - apps.evaluacion.metricas
    - apps.evaluacion.estadistica
===============================================================================
"""

from flask import (
    Blueprint,
    g,
    jsonify,
    render_template,
    request,
)

from apps.evaluacion.estadistica import analizar_metrica, interpretar
from apps.evaluacion.metricas import (
    METODOS,
    _metricas_consolidadas,
    guardar_metricas,
    obtener_metricas_por_consulta,
    resumir_por_metodo,
)
from apps.evaluacion.repositorio_evaluacion import (
    contar_juicios,
    guardar_juicio,
    obtener_consulta,
    obtener_resultados_de_consulta,
)


# ============================================================================
# 1. DEFINIR EL BLUEPRINT
# ============================================================================

bp_evaluacion = Blueprint(
    "evaluacion",
    __name__,
    url_prefix="/evaluacion",
)


# ============================================================================
# 2. UTILIDAD DE ACCESO
# ============================================================================

def _requiere_usuario():
    """Devuelve True si hay usuario identificado en la sesión."""

    return bool(getattr(g, "usuario", None))


# ============================================================================
# 3. REGISTRO DE RELEVANCIA
# ============================================================================

@bp_evaluacion.route("/relevancia", methods=["POST"])
def guardar_relevancia():
    """
    Guarda la relevancia asignada por el usuario a un documento.

    ENTRADA (formulario o JSON):
        id_consulta: consulta en la que se evalúa el documento.
        id_documento: documento evaluado.
        relevancia: entero de 1 a 10.
        metodo_observado: columna del método (opcional).
        comentario: comentario libre (opcional).

    SALIDA:
        JSON con el estado del guardado y los contadores de evaluación.

    PROCESO:
        1. Validar la sesión y los identificadores.
        2. Guardar o actualizar el juicio.
        3. Recalcular y guardar las métricas de la consulta.
        4. Informar cuántos documentos se han evaluado.
    """

    if not _requiere_usuario():
        return jsonify({"guardado": False, "error": "Sesión no válida."}), 401

    datos = request.get_json(silent=True) or request.form

    try:
        id_consulta = int(datos.get("id_consulta"))
        id_documento = int(datos.get("id_documento"))
        relevancia = int(datos.get("relevancia"))

    except (TypeError, ValueError):
        return jsonify({
            "guardado": False,
            "error": "Faltan datos o tienen un formato inválido.",
        }), 400

    consulta = obtener_consulta(id_consulta)

    if not consulta:
        return jsonify({
            "guardado": False,
            "error": "La consulta no existe.",
        }), 404

    # Solo se evalúa dentro de una consulta registrada.
    guardado, errores = guardar_juicio(
        id_consulta=id_consulta,
        id_documento=id_documento,
        id_usuario=g.usuario["id_usuario"],
        relevancia=relevancia,
        metodo_observado=datos.get("metodo_observado") or None,
        comentario=datos.get("comentario") or None,
    )

    if not guardado:
        return jsonify({"guardado": False, "error": errores}), 400

    # ------------------------------------------------------------------------
    # Recalcular métricas de la consulta con los juicios actuales.
    # ------------------------------------------------------------------------

    evaluacion = guardar_metricas(
        id_consulta,
        id_usuario=g.usuario["id_usuario"],
        umbral=consulta["umbral_relevancia"],
    )

    resultados = obtener_resultados_de_consulta(id_consulta)

    total_por_metodo = max(
        (len(lista) for lista in resultados.values()),
        default=0,
    )

    return jsonify({
        "guardado": True,
        "relevancia": relevancia,
        "relevante": relevancia >= consulta["umbral_relevancia"],
        "umbral": consulta["umbral_relevancia"],
        "evaluados": contar_juicios(
            id_consulta,
            id_usuario=g.usuario["id_usuario"],
        ),
        "total": total_por_metodo,
        "metricas": (
            {
                metodo: {
                    "precision": datos_metodo["precision"],
                    "recall": datos_metodo["recall"],
                    "f1": datos_metodo["f1"],
                }
                for metodo, datos_metodo in evaluacion["metodos"].items()
            }
            if evaluacion else None
        ),
        "mensaje": "Relevancia registrada.",
    })


# ============================================================================
# 4. MÉTRICAS DE UNA CONSULTA
# ============================================================================

@bp_evaluacion.route("/consulta/<int:id_consulta>")
def metricas_consulta(id_consulta):
    """
    Muestra las métricas de una consulta concreta.

    ENTRADA:
        id_consulta: consulta a analizar.

    SALIDA:
        Plantilla evaluacion_consulta.html, o 404 si no existe.
    """

    if not _requiere_usuario():
        return jsonify({"error": "Sesión no válida."}), 401

    consulta = obtener_consulta(id_consulta)

    if not consulta:
        return render_template(
            "evaluacion_consulta.html",
            consulta=None,
        ), 404

    evaluacion = guardar_metricas(
        id_consulta,
        id_usuario=g.usuario["id_usuario"],
    )

    return render_template(
        "evaluacion_consulta.html",
        consulta=consulta,
        evaluacion=evaluacion,
        resultados=obtener_resultados_de_consulta(id_consulta),
        metodos=METODOS,
    )


# ============================================================================
# 5. PANEL DE MÉTRICAS Y ESTADÍSTICA
# ============================================================================

@bp_evaluacion.route("/metricas")
def panel_metricas():
    """
    Muestra el panel de resultados experimental de la tesis.

    ENTRADA:
        umbral (query, opcional): umbral de relevancia a considerar.

    SALIDA:
        Plantilla evaluacion_panel.html con:

        - Métricas almacenadas por consulta y método.
        - Promedio por método de cada métrica.
        - Gráfico comparativo de barras.
        - Resultados de Friedman y Wilcoxon con ajuste de Holm.
        - Texto orientativo de interpretación.
    """

    if not _requiere_usuario():
        return jsonify({"error": "Sesión no válida."}), 401

    umbral_param = request.args.get("umbral")

    umbral = None

    if umbral_param:

        try:
            umbral = int(umbral_param)

            if not 1 <= umbral <= 10:
                umbral = None

        except ValueError:
            umbral = None

    metricas = obtener_metricas_por_consulta(umbral=umbral)

    # Consolidar: una fila por (consulta, método, umbral), priorizando
    # la métrica de consenso si existe.
    metricas = _metricas_consolidadas(metricas)

    resumen = resumir_por_metodo(metricas)

    analisis = {
        metrica: analizar_metrica(metrica, umbral=umbral)
        for metrica in ("precision", "recall", "f1")
    }

    interpretaciones = {
        metrica: interpretar(analisis[metrica])
        for metrica in analisis
    }

    # ------------------------------------------------------------------------
    # Datos del gráfico comparativo (promedios por método).
    # ------------------------------------------------------------------------

    datos_grafico = {
        "etiquetas": list(METODOS),
        "precision": [
            (resumen[metodo]["precision"] or 0.0) for metodo in METODOS
        ],
        "recall": [
            (resumen[metodo]["recall"] or 0.0) for metodo in METODOS
        ],
        "f1": [
            (resumen[metodo]["f1"] or 0.0) for metodo in METODOS
        ],
    }

    consultas_evaluadas = {
        fila["id_consulta"] for fila in metricas
    }

    return render_template(
        "evaluacion_panel.html",
        metricas=metricas,
        resumen=resumen,
        analisis=analisis,
        interpretaciones=interpretaciones,
        datos_grafico=datos_grafico,
        metodos=METODOS,
        umbral=umbral,
        total_consultas=len(consultas_evaluadas),
    )
