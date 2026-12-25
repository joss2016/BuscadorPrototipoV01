"""
===============================================================================
PROYECTO: Prototipo de búsqueda de trabajos de grado
SISTEMA: Comparación de los métodos Booleano, TF-IDF y BM25
BASE DE DATOS: tesis_busquedav01

ARCHIVO: apps/evaluacion/repositorio_evaluacion.py
MÓDULO: Registro de consultas, resultados y juicios de relevancia
VERSIÓN: 1.0
FECHA: 10/12/2026

DESCRIPCIÓN:
    Persiste en PostgreSQL todo lo necesario para calcular las métricas
    de efectividad:

        1. Cada consulta realizada (tabla consultas).
        2. Los resultados de los tres métodos, con su posición y puntaje
           (tabla resultados_busqueda).
        3. El juicio de relevancia de cada usuario sobre cada documento
           (tabla juicios_relevancia).

    Sin estos datos no es posible calcular precisión, recall ni F1, ni
    contrastar la hipótesis de la tesis.

FUNCIONES PRINCIPALES:

    CONSULTAS:
    1. registrar_consulta()
       Guarda la consulta con sus parámetros de ejecución.

    2. registrar_resultados()
       Guarda los resultados de los tres métodos.

    3. obtener_consulta()
       Recupera una consulta por su identificador.

    JUICIOS DE RELEVANCIA:
    4. guardar_juicio()
       Inserta o actualiza la relevancia (1 a 10) de un documento.
       Mantiene contar_modificaciones y la fecha de última modificación.

    5. obtener_juicios()
       Devuelve los juicios de una consulta como {id_documento: relevancia}.

    6. obtener_documento_con_juicio()
       Recupera el resultado de un documento y su juicio.

    CONSULTAS DE APOYO:
    7. obtener_resultados_de_consulta()
       Resultados de cada método, para recargar la interfaz.

    8. marcar_consulta_evaluada()

DEPENDENCIAS:
    - apps.db.conexion_bd

IMPORTANTE:
    - Un juicio se identifica por (consulta, documento, usuario). Si el
      usuario cambia de opinión, se actualiza la fila, no se crea otra.
    - Los resultados se guardan una sola vez por consulta. Si la consulta
      se repite, se reutilizan los de la primera ejecución, para que las
      evaluaciones de distintos usuarios sean comparables sobre el mismo
      conjunto de resultados.
===============================================================================
"""

import json

from apps.db import conexion_bd


# ============================================================================
# 1. CONSULTAS
# ============================================================================

def registrar_consulta(
    id_usuario,
    texto_consulta,
    texto_normalizado,
    id_sesion=None,
    limite_resultados=10,
    umbral_relevancia=7,
    parametros_booleano=None,
    parametros_tfidf=None,
    parametros_bm25=None,
    total_documentos_repositorio=0,
):
    """
    Registra una consulta realizada por un usuario.

    ENTRADA:
        id_usuario: usuario que consulta.
        texto_consulta: texto original.
        texto_normalizado: texto normalizado por el preprocesamiento.
        id_sesion: sesión de ingreso (opcional).
        limite_resultados: resultados solicitados por método.
        umbral_relevancia: juicio mínimo para considerar relevante.
        parametros_booleano/tfidf/bm25: parámetros ejecutados (dict).
        total_documentos_repositorio: tamaño del repositorio en el momento
                                      de la consulta.

    SALIDA:
        id_consulta.
    """

    with conexion_bd() as conexion:

        with conexion.cursor() as cursor:

            cursor.execute(
                """
                INSERT INTO consultas
                (
                    id_usuario,
                    id_sesion,
                    texto_consulta_original,
                    texto_consulta_normalizado,
                    limite_resultados,
                    umbral_relevancia,
                    parametros_booleano,
                    parametros_tfidf,
                    parametros_bm25,
                    total_documentos_repositorio
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id_consulta
                """,
                (
                    id_usuario,
                    id_sesion,
                    texto_consulta,
                    texto_normalizado,
                    limite_resultados,
                    umbral_relevancia,
                    json.dumps(parametros_booleano or {}, ensure_ascii=False),
                    json.dumps(parametros_tfidf or {}, ensure_ascii=False),
                    json.dumps(parametros_bm25 or {}, ensure_ascii=False),
                    total_documentos_repositorio,
                ),
            )

            return cursor.fetchone()[0]


def obtener_consulta(id_consulta):
    """
    Recupera una consulta por su identificador.

    ENTRADA:
        id_consulta: identificador.

    SALIDA:
        Diccionario con los datos de la consulta, o None.
    """

    with conexion_bd() as conexion:

        with conexion.cursor() as cursor:

            cursor.execute(
                """
                SELECT
                    id_consulta,
                    id_usuario,
                    id_sesion,
                    texto_consulta_original,
                    texto_consulta_normalizado,
                    fecha_hora_consulta,
                    limite_resultados,
                    umbral_relevancia,
                    total_documentos_repositorio,
                    evaluada
                FROM consultas
                WHERE id_consulta = %s
                """,
                (id_consulta,),
            )

            fila = cursor.fetchone()

    if not fila:
        return None

    return {
        "id_consulta": fila[0],
        "id_usuario": fila[1],
        "id_sesion": fila[2],
        "texto_consulta": fila[3],
        "texto_normalizado": fila[4],
        "fecha_hora": fila[5],
        "limite_resultados": fila[6],
        "umbral_relevancia": fila[7],
        "total_documentos": fila[8],
        "evaluada": fila[9],
    }


def marcar_consulta_evaluada(id_consulta):
    """
    Marca una consulta como completamente evaluada por el usuario.

    ENTRADA:
        id_consulta: identificador.

    SALIDA:
        No devuelve valor.
    """

    with conexion_bd() as conexion:

        with conexion.cursor() as cursor:

            cursor.execute(
                """
                UPDATE consultas SET evaluada = TRUE
                WHERE id_consulta = %s
                """,
                (id_consulta,),
            )


# ============================================================================
# 2. RESULTADOS
# ============================================================================

def registrar_resultados(id_consulta, resultados):
    """
    Guarda los resultados de los tres métodos.

    ENTRADA:
        id_consulta: consulta a la que pertenecen.
        resultados: dict { "BOOLEANO": [...], "TFIDF": [...], "BM25": [...] }.

    SALIDA:
        Cantidad de filas insertadas.

    CRITERIOS:
        - Cada resultado se guarda con su método, posición y puntaje.
        - Si la consulta ya tenía resultados, se reemplazan (se borran
          antes de insertar) para evitar duplicados.
    """

    filas = []

    for metodo, lista in resultados.items():

        for resultado in lista:

            filas.append((
                id_consulta,
                metodo,
                resultado["id_documento"],
                resultado["posicion"],
                resultado.get("puntaje"),
                resultado.get("detalle"),
            ))

    with conexion_bd() as conexion:

        with conexion.cursor() as cursor:

            cursor.execute(
                "DELETE FROM resultados_busqueda WHERE id_consulta = %s",
                (id_consulta,),
            )

            if not filas:
                return 0

            cursor.executemany(
                """
                INSERT INTO resultados_busqueda
                (
                    id_consulta,
                    metodo,
                    id_documento,
                    posicion,
                    puntaje,
                    detalle
                )
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                filas,
            )

            return len(filas)


def obtener_resultados_de_consulta(id_consulta):
    """
    Recupera los resultados de una consulta agrupados por método.

    ENTRADA:
        id_consulta: identificador.

    SALIDA:
        Diccionario { "BOOLEANO": [...], "TFIDF": [...], "BM25": [...] }.
    """

    with conexion_bd() as conexion:

        with conexion.cursor() as cursor:

            cursor.execute(
                """
                SELECT
                    r.metodo,
                    r.id_documento,
                    d.titulo_original,
                    d.anio_publicacion,
                    r.posicion,
                    r.puntaje,
                    r.detalle,
                    (
                        SELECT p.nombre_completo
                        FROM documento_personas dp
                        INNER JOIN personas p ON p.id_persona = dp.id_persona
                        WHERE dp.id_documento = d.id_documento
                          AND dp.rol = 'AUTOR'
                        LIMIT 1
                    ) AS autor
                FROM resultados_busqueda r
                INNER JOIN documentos d
                    ON d.id_documento = r.id_documento
                WHERE r.id_consulta = %s
                ORDER BY r.metodo, r.posicion
                """,
                (id_consulta,),
            )

            filas = cursor.fetchall()

    resultados = {"BOOLEANO": [], "TFIDF": [], "BM25": []}

    for fila in filas:

        metodo = fila[0]

        resultados.setdefault(metodo, []).append({
            "id_documento": fila[1],
            "titulo": fila[2],
            "anio": fila[3],
            "posicion": fila[4],
            "puntaje": fila[5],
            "detalle": fila[6],
            "autor": fila[7],
        })

    return resultados


def consulta_ya_registrada(texto_normalizado, id_usuario):
    """
    Busca una consulta idéntica ya registrada por el mismo usuario.

    ENTRADA:
        texto_normalizado: consulta normalizada.
        id_usuario: usuario.

    SALIDA:
        id_consulta o None.

    USO:
        Conveniencia: si el usuario repite una consulta, se puede reutilizar
        el registro existente para no duplicar evaluaciones.
    """

    with conexion_bd() as conexion:

        with conexion.cursor() as cursor:

            cursor.execute(
                """
                SELECT id_consulta FROM consultas
                WHERE texto_consulta_normalizado = %s
                  AND id_usuario = %s
                ORDER BY id_consulta DESC
                LIMIT 1
                """,
                (texto_normalizado, id_usuario),
            )

            fila = cursor.fetchone()

    return fila[0] if fila else None


# ============================================================================
# 3. JUICIOS DE RELEVANCIA
# ============================================================================

def guardar_juicio(
    id_consulta,
    id_documento,
    id_usuario,
    relevancia,
    metodo_observado=None,
    comentario=None,
):
    """
    Guarda o actualiza el juicio de relevancia de un documento.

    ENTRADA:
        id_consulta: consulta evaluada.
        id_documento: documento evaluado.
        id_usuario: usuario que evalúa.
        relevancia: entero entre 1 y 10.
        metodo_observado: columna desde la cual se evaluó (opcional).
        comentario: comentario del evaluador (opcional).

    SALIDA:
        Tupla (guardado, errores):
            guardado: True si se insertó o actualizó.
            errores: lista de mensajes.

    PROCESO:
        1. Validar la escala (1 a 10) y el método observado.
        2. Buscar un juicio previo del mismo usuario.
        3. Si existe, actualizarlo e incrementar contar_modificaciones.
        4. Si no, insertarlo.

    IMPORTANTE:
        El juicio NO depende del método. Un documento es relevante o no
        para la consulta, con independencia de qué método lo devolvió.
        Ese es el fundamento para calcular recall de forma comparable.
    """

    errores = []

    try:
        relevancia = int(relevancia)
    except (TypeError, ValueError):
        errores.append("La relevancia debe ser un número entero.")
        return False, errores

    if not 1 <= relevancia <= 10:
        errores.append("La relevancia debe estar entre 1 y 10.")
        return False, errores

    if metodo_observado and metodo_observado not in (
        "BOOLEANO", "TFIDF", "BM25",
    ):
        errores.append("El método observado no es válido.")
        return False, errores

    with conexion_bd() as conexion:

        with conexion.cursor() as cursor:

            cursor.execute(
                """
                SELECT id_juicio, relevancia
                FROM juicios_relevancia
                WHERE id_consulta = %s
                  AND id_documento = %s
                  AND id_usuario = %s
                """,
                (id_consulta, id_documento, id_usuario),
            )

            existente = cursor.fetchone()

            if existente:

                cursor.execute(
                    """
                    UPDATE juicios_relevancia
                    SET
                        relevancia = %s,
                        metodo_observado = %s,
                        comentario = %s,
                        fecha_hora_ultima_modificacion = CURRENT_TIMESTAMP,
                        cantidad_modificaciones = cantidad_modificaciones + 1
                    WHERE id_juicio = %s
                    """,
                    (
                        relevancia,
                        metodo_observado,
                        comentario,
                        existente[0],
                    ),
                )

            else:

                cursor.execute(
                    """
                    INSERT INTO juicios_relevancia
                    (
                        id_consulta,
                        id_documento,
                        id_usuario,
                        relevancia,
                        metodo_observado,
                        comentario
                    )
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (
                        id_consulta,
                        id_documento,
                        id_usuario,
                        relevancia,
                        metodo_observado,
                        comentario,
                    ),
                )

    return True, []


def obtener_juicios(id_consulta, id_usuario=None):
    """
    Recupera los juicios de una consulta.

    ENTRADA:
        id_consulta: consulta.
        id_usuario: si se indica, solo los juicios de ese usuario.

    SALIDA:
        Diccionario { id_documento: relevancia }.

    NOTA:
        Si existen juicios de varios usuarios sobre la misma consulta, se
        toma el promedio redondeado (estrategia de consenso simple). En el
        prototipo de tesis lo habitual es un único evaluador por consulta.
    """

    with conexion_bd() as conexion:

        with conexion.cursor() as cursor:

            if id_usuario is not None:

                cursor.execute(
                    """
                    SELECT id_documento, relevancia
                    FROM juicios_relevancia
                    WHERE id_consulta = %s AND id_usuario = %s
                    """,
                    (id_consulta, id_usuario),
                )

            else:

                cursor.execute(
                    """
                    SELECT id_documento, AVG(relevancia)::numeric(3,0)
                    FROM juicios_relevancia
                    WHERE id_consulta = %s
                    GROUP BY id_documento
                    """,
                    (id_consulta,),
                )

            filas = cursor.fetchall()

    return {
        fila[0]: int(fila[1])
        for fila in filas
        if fila[1] is not None
    }


def obtener_documento_con_juicio(id_consulta, id_documento, id_usuario):
    """
    Recupera un documento con su juicio en el contexto de una consulta.

    ENTRADA:
        id_consulta: consulta.
        id_documento: documento.
        id_usuario: usuario.

    SALIDA:
        Diccionario con relevancia (o None), método observado y comentario.
    """

    with conexion_bd() as conexion:

        with conexion.cursor() as cursor:

            cursor.execute(
                """
                SELECT relevancia, metodo_observado, comentario,
                       cantidad_modificaciones
                FROM juicios_relevancia
                WHERE id_consulta = %s
                  AND id_documento = %s
                  AND id_usuario = %s
                """,
                (id_consulta, id_documento, id_usuario),
            )

            fila = cursor.fetchone()

    if not fila:
        return None

    return {
        "relevancia": fila[0],
        "metodo_observado": fila[1],
        "comentario": fila[2],
        "cantidad_modificaciones": fila[3],
    }


# ============================================================================
# 4. DOCUMENTOS SIN CÓDIGO O SIN ÁREA DE BÚSQUEDA
# ============================================================================

def contar_juicios(id_consulta, id_usuario=None):
    """
    Cuenta cuántos documentos ha evaluado el usuario en una consulta.

    ENTRADA:
        id_consulta: consulta.
        id_usuario: usuario (opcional).

    SALIDA:
        Número de juicios.
    """

    with conexion_bd() as conexion:

        with conexion.cursor() as cursor:

            if id_usuario is not None:

                cursor.execute(
                    """
                    SELECT COUNT(*) FROM juicios_relevancia
                    WHERE id_consulta = %s AND id_usuario = %s
                    """,
                    (id_consulta, id_usuario),
                )

            else:

                cursor.execute(
                    """
                    SELECT COUNT(*) FROM juicios_relevancia
                    WHERE id_consulta = %s
                    """,
                    (id_consulta,),
                )

            return cursor.fetchone()[0]
