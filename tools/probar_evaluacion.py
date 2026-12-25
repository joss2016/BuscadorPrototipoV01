"""
Prueba del ciclo completo de evaluación, métricas y estadística.

Verifica:
    1. Registro de consultas y resultados en la base de datos.
    2. Guardado de juicios de relevancia (escala 1 a 10).
    3. Actualización de un juicio y conteo de modificaciones.
    4. Cálculo correcto de precisión, recall y F1 con valores a mano.
    5. Persistencia de las métricas en metricas_evaluacion.
    6. Promedios por método (media macro).
    7. Prueba de Friedman y Wilcoxon con datos sintéticos.
    8. Ajuste de Holm.
    9. Ruta web POST /evaluacion/relevancia.
   10. Panel de métricas y métricas de una consulta.

Los datos de prueba se eliminan al finalizar.
"""

import sys
from pathlib import Path

RUTA_PROYECTO = Path(__file__).resolve().parents[1]

if str(RUTA_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RUTA_PROYECTO))

from apps.db import conexion_bd
from apps.evaluacion.estadistica import ajuste_holm, prueba_friedman, prueba_wilcoxon
from apps.evaluacion.metricas import (
    calcular_f1,
    calcular_metricas_consulta,
    calcular_precision,
    calcular_recall,
    guardar_metricas,
)
from apps.evaluacion.repositorio_evaluacion import (
    guardar_juicio,
    obtener_juicios,
    registrar_consulta,
    registrar_resultados,
)
from apps.web.app import crear_aplicacion


def limpiar():
    """Elimina consultas, juicios y usuarios de prueba."""

    with conexion_bd() as conexion:
        with conexion.cursor() as cursor:

            # Las métricas, resultados y juicios se eliminan en cascada.
            cursor.execute(
                """
                DELETE FROM consultas
                WHERE texto_consulta_original LIKE 'PRUEBA_%'
                """
            )

            cursor.execute(
                "SELECT id_usuario FROM usuarios WHERE nombre_visible = 'QA Evaluacion'"
            )
            usuarios = [fila[0] for fila in cursor.fetchall()]

            for id_usuario in usuarios:
                cursor.execute(
                    "DELETE FROM sesiones_usuario WHERE id_usuario = %s",
                    (id_usuario,),
                )
                cursor.execute(
                    "DELETE FROM usuarios WHERE id_usuario = %s",
                    (id_usuario,),
                )


limpiar()

aplicacion = crear_aplicacion()
aplicacion.config["TESTING"] = True
cliente = aplicacion.test_client()

respuesta = cliente.post("/ingreso", data={"nombre_completo": "QA Evaluacion"})
assert respuesta.status_code == 302

with conexion_bd() as conexion:
    with conexion.cursor() as cursor:

        cursor.execute(
            "SELECT id_usuario FROM usuarios WHERE nombre_visible = 'QA Evaluacion'"
        )
        id_usuario = cursor.fetchone()[0]

        # Documentos del repositorio (los tres PDFs de demostración).
        cursor.execute(
            """
            SELECT id_documento FROM documentos
            WHERE texto_busqueda_combinado IS NOT NULL
            ORDER BY id_documento LIMIT 5
            """
        )
        documentos = [fila[0] for fila in cursor.fetchall()]

print("=" * 72)
print("PRUEBA DE EVALUACIÓN, MÉTRICAS Y ESTADÍSTICA")
print("=" * 72)

assert len(documentos) >= 3, f"Se necesitan al menos 3 documentos, hay {len(documentos)}"
print(f"\nUsuario: {id_usuario} | documentos: {documentos}")

# ---------------------------------------------------------------------------
# 1. Fórmulas a mano.
# ---------------------------------------------------------------------------
print("\n1. FÓRMULAS")

# P = VP / (VP + FP) = 3 / (3 + 2) = 0.6
assert calcular_precision(3, 2) == 0.6
print("   precisión(VP=3, FP=2) = 0.6: OK")

# R = VP / (VP + FN) = 3 / (3 + 1) = 0.75
assert calcular_recall(3, 1) == 0.75
print("   recall(VP=3, FN=1) = 0.75: OK")

# F1 = 2*0.6*0.75 / (0.6+0.75) = 0.6666...
assert abs(calcular_f1(0.6, 0.75) - 0.666666) < 1e-5
print("   f1(0.6, 0.75) = 0.6667: OK")

# Sin recuperados: P = 0.
assert calcular_precision(0, 0) == 0.0
print("   precisión sin recuperados = 0: OK")

# Sin relevantes conocidos: recall y F1 no calculables.
assert calcular_recall(0, 0) is None
assert calcular_f1(0.0, None) is None
print("   recall/F1 sin relevantes = None: OK")

# ---------------------------------------------------------------------------
# 2. Registro de consulta y resultados.
# ---------------------------------------------------------------------------
print("\n2. REGISTRO DE CONSULTA")

id_consulta = registrar_consulta(
    id_usuario=id_usuario,
    texto_consulta="PRUEBA_redes neuronales",
    texto_normalizado="prueba_redes neuronales",
    limite_resultados=10,
    umbral_relevancia=7,
    parametros_booleano={"operador_predeterminado": "OR"},
    parametros_tfidf={"similitud": "coseno"},
    parametros_bm25={"k1": 1.5, "b": 0.75},
    total_documentos_repositorio=len(documentos),
)

resultados = {
    "BOOLEANO": [
        {"id_documento": documentos[0], "posicion": 1, "puntaje": 1.0,
         "detalle": "x"},
        {"id_documento": documentos[1], "posicion": 2, "puntaje": 1.0,
         "detalle": "x"},
        {"id_documento": documentos[2], "posicion": 3, "puntaje": 1.0,
         "detalle": "x"},
    ],
    "TFIDF": [
        {"id_documento": documentos[1], "posicion": 1, "puntaje": 0.5,
         "detalle": "x"},
        {"id_documento": documentos[0], "posicion": 2, "puntaje": 0.4,
         "detalle": "x"},
    ],
    "BM25": [
        {"id_documento": documentos[2], "posicion": 1, "puntaje": 3.0,
         "detalle": "x"},
        {"id_documento": documentos[0], "posicion": 2, "puntaje": 2.0,
         "detalle": "x"},
        {"id_documento": documentos[1], "posicion": 3, "puntaje": 1.0,
         "detalle": "x"},
    ],
}

cantidad = registrar_resultados(id_consulta, resultados)

assert cantidad == 8, cantidad
print(f"   consulta registrada: id={id_consulta}, resultados={cantidad}: OK")

# ---------------------------------------------------------------------------
# 3. Juicios de relevancia.
# ---------------------------------------------------------------------------
print("\n3. JUICIOS DE RELEVANCIA")

# Documento 0: relevante (9). Documento 1: no relevante (3).
# Documento 2: relevante (8).
juicios_esperados = {
    documentos[0]: 9,
    documentos[1]: 3,
    documentos[2]: 8,
}

for id_documento, relevancia in juicios_esperados.items():

    guardado, errores = guardar_juicio(
        id_consulta,
        id_documento,
        id_usuario,
        relevancia,
        metodo_observado="BM25",
    )

    assert guardado, errores

juicios = obtener_juicios(id_consulta, id_usuario=id_usuario)

assert juicios == juicios_esperados, juicios
print(f"   juicios guardados: {juicios}: OK")

# Relevancia fuera de rango rechazada.
guardado, errores = guardar_juicio(
    id_consulta, documentos[0], id_usuario, 11
)

assert not guardado
assert "entre 1 y 10" in errores[0]
print("   relevancia 11 rechazada: OK")

# Actualizar un juicio incrementa el contador de modificaciones.
guardar_juicio(
    id_consulta, documentos[1], id_usuario, 6, metodo_observado="TFIDF"
)

with conexion_bd() as conexion:
    with conexion.cursor() as cursor:
        cursor.execute(
            """
            SELECT relevancia, cantidad_modificaciones
            FROM juicios_relevancia
            WHERE id_consulta = %s AND id_documento = %s AND id_usuario = %s
            """,
            (id_consulta, documentos[1], id_usuario),
        )
        relevancia, modificaciones = cursor.fetchone()

assert relevancia == 6
assert modificaciones == 1
print("   juicio actualizado (3 -> 6), modificaciones=1: OK")

# Se restaura el valor para las comprobaciones de métricas.
guardar_juicio(id_consulta, documentos[1], id_usuario, 3)

# ---------------------------------------------------------------------------
# 4. Métricas de la consulta.
# ---------------------------------------------------------------------------
print("\n4. MÉTRICAS DE LA CONSULTA")

metricas = calcular_metricas_consulta(id_consulta, id_usuario=id_usuario, umbral=7)

# Con umbral 7: relevantes = {d0 (9), d2 (8)}; d1 (3) no es relevante.
#
# BOOLEANO recupera {d0, d1, d2}:
#   VP = 2 (d0, d2), FP = 1 (d1), FN = 0
#   P = 2/3 = 0.6667, R = 2/2 = 1.0, F1 = 0.8
#
# TFIDF recupera {d1, d0}:
#   VP = 1 (d0), FP = 1 (d1), FN = 1 (d2)
#   P = 1/2 = 0.5, R = 1/2 = 0.5, F1 = 0.5
#
# BM25 recupera {d2, d0, d1}:
#   VP = 2, FP = 1, FN = 0
#   P = 2/3 = 0.6667, R = 1.0, F1 = 0.8

booleano = metricas["metodos"]["BOOLEANO"]
tfidf = metricas["metodos"]["TFIDF"]
bm25 = metricas["metodos"]["BM25"]

print(f"   BOOLEANO: VP={booleano['conteos']['verdaderos_positivos']} "
      f"FP={booleano['conteos']['falsos_positivos']} "
      f"FN={booleano['conteos']['falsos_negativos']} "
      f"P={booleano['precision']:.3f} R={booleano['recall']:.3f} "
      f"F1={booleano['f1']:.3f}")

assert booleano["conteos"]["verdaderos_positivos"] == 2
assert booleano["conteos"]["falsos_positivos"] == 1
assert booleano["conteos"]["falsos_negativos"] == 0
assert abs(booleano["precision"] - 2 / 3) < 1e-9
assert booleano["recall"] == 1.0
assert abs(booleano["f1"] - 0.8) < 1e-9

print(f"   TFIDF:    VP={tfidf['conteos']['verdaderos_positivos']} "
      f"FP={tfidf['conteos']['falsos_positivos']} "
      f"FN={tfidf['conteos']['falsos_negativos']} "
      f"P={tfidf['precision']:.3f} R={tfidf['recall']:.3f} "
      f"F1={tfidf['f1']:.3f}")

assert tfidf["precision"] == 0.5
assert tfidf["recall"] == 0.5
assert tfidf["f1"] == 0.5

print(f"   BM25:     VP={bm25['conteos']['verdaderos_positivos']} "
      f"FP={bm25['conteos']['falsos_positivos']} "
      f"FN={bm25['conteos']['falsos_negativos']} "
      f"P={bm25['precision']:.3f} R={bm25['recall']:.3f} "
      f"F1={bm25['f1']:.3f}")

assert bm25["f1"] == booleano["f1"]
assert tfidf["f1"] < booleano["f1"]

print("   valores a mano coinciden: OK")

# ---------------------------------------------------------------------------
# 5. Persistencia de métricas.
# ---------------------------------------------------------------------------
print("\n5. PERSISTENCIA")

guardar_metricas(id_consulta, id_usuario=id_usuario, umbral=7)

with conexion_bd() as conexion:
    with conexion.cursor() as cursor:

        cursor.execute(
            """
            SELECT metodo, precision_valor, recall_valor, f1_valor
            FROM metricas_evaluacion
            WHERE id_consulta = %s
            ORDER BY metodo
            """,
            (id_consulta,),
        )

        filas = cursor.fetchall()

print(f"   filas: {filas}")
assert len(filas) == 3

print("   3 filas de métricas almacenadas: OK")

# ---------------------------------------------------------------------------
# 6. Segunda consulta para probar promedios y estadística.
# ---------------------------------------------------------------------------
print("\n6. SEGUNDA CONSULTA CON RESULTADOS DIFERENTES")

id_consulta_2 = registrar_consulta(
    id_usuario=id_usuario,
    texto_consulta="PRUEBA_bibliotecas digitales",
    texto_normalizado="prueba_bibliotecas digitales",
    umbral_relevancia=7,
    total_documentos_repositorio=len(documentos),
)

resultados_2 = {
    "BOOLEANO": [
        {"id_documento": documentos[2], "posicion": 1, "puntaje": 1.0,
         "detalle": "x"},
        {"id_documento": documentos[1], "posicion": 2, "puntaje": 1.0,
         "detalle": "x"},
    ],
    "TFIDF": [
        {"id_documento": documentos[2], "posicion": 1, "puntaje": 0.8,
         "detalle": "x"},
        {"id_documento": documentos[0], "posicion": 2, "puntaje": 0.6,
         "detalle": "x"},
    ],
    "BM25": [
        {"id_documento": documentos[2], "posicion": 1, "puntaje": 4.0,
         "detalle": "x"},
    ],
}

registrar_resultados(id_consulta_2, resultados_2)

# En esta consulta: d2 relevante (9), d0 relevante (8), d1 no relevante (2).
for id_documento, relevancia in (
    (documentos[2], 9),
    (documentos[0], 8),
    (documentos[1], 2),
):
    guardar_juicio(id_consulta_2, id_documento, id_usuario, relevancia)

guardar_metricas(id_consulta_2, id_usuario=id_usuario, umbral=7)

from apps.evaluacion.metricas import (
    obtener_metricas_por_consulta,
    obtener_valores_por_metodo,
)

todas = [
    fila for fila in obtener_metricas_por_consulta(umbral=7)
    if fila["id_consulta"] in (id_consulta, id_consulta_2)
]

assert len(todas) == 6, len(todas)
print(f"   6 filas de métricas (2 consultas x 3 métodos): OK")

# Los promedios de la prueba se calculan SOLO con sus dos consultas, para
# no depender de las consultas reales que el investigador haya realizado.
from apps.evaluacion.metricas import resumir_por_metodo as resumir_muestra

resumen = resumir_muestra(todas)

for metodo in ("BOOLEANO", "TFIDF", "BM25"):
    print(f"   {metodo}: P={resumen[metodo]['precision']:.4f} "
          f"R={resumen[metodo]['recall']:.4f} "
          f"F1={resumen[metodo]['f1']:.4f}")

# BM25: consulta 1 F1=0.8, consulta 2 P=1, R=0.5, F1=0.6667 -> media 0.7333
assert abs(resumen["BM25"]["f1"] - (0.8 + 2 / 3) / 2) < 1e-6
print("   media macro de F1 de BM25: OK")

# ---------------------------------------------------------------------------
# 7. Estadística con datos sintéticos.
# ---------------------------------------------------------------------------
print("\n7. ESTADÍSTICA")

# Caso claro: BM25 siempre mejor. Friedman debe ser significativo.
valores_claros = {
    "BOOLEANO": [0.2, 0.3, 0.25, 0.22, 0.28, 0.2],
    "TFIDF": [0.3, 0.35, 0.3, 0.32, 0.33, 0.31],
    "BM25": [0.8, 0.85, 0.9, 0.82, 0.88, 0.86],
}

friedman = prueba_friedman(valores_claros)

print(f"   Friedman: chi2={friedman['estadistico']:.4f} "
      f"p={friedman['p_valor']:.6f}")

assert friedman["calculable"]
assert friedman["significativo"]

wilcoxon = prueba_wilcoxon(
    "BM25", "TFIDF",
    valores_claros["BM25"],
    valores_claros["TFIDF"],
)

print(f"   Wilcoxon BM25 vs TFIDF: p={wilcoxon['p_valor']:.6f} "
      f"diferencia={wilcoxon['diferencia_media']:.4f}")

assert wilcoxon["significativo"]
assert wilcoxon["diferencia_media"] > 0

# Ajuste de Holm.
ajustados = ajuste_holm([0.01, 0.04, 0.03])

print(f"   Holm: [0.01, 0.04, 0.03] -> {ajustados}")

assert abs(ajustados[0] - 0.03) < 1e-12
assert abs(ajustados[2] - 0.06) < 1e-12
assert abs(ajustados[1] - 0.06) < 1e-12
print("   ajuste de Holm: OK")

# Caso sin diferencias: p alto.
valores_iguales = {
    "BOOLEANO": [0.5, 0.5, 0.5, 0.5, 0.5, 0.5],
    "TFIDF": [0.5, 0.5, 0.5, 0.5, 0.5, 0.5],
    "BM25": [0.5, 0.5, 0.5, 0.5, 0.5, 0.5],
}

friedman_igual = prueba_friedman(valores_iguales)

assert not friedman_igual["calculable"]
print("   sin variación -> no calculable: OK")

# Muestra insuficiente.
valores_pocos = {
    "BOOLEANO": [0.2, 0.3],
    "TFIDF": [0.3, 0.4],
    "BM25": [0.8, 0.9],
}

assert not prueba_friedman(valores_pocos)["calculable"]
print("   muestra insuficiente -> no calculable: OK")

# ---------------------------------------------------------------------------
# 8. Valores reales de la base.
# ---------------------------------------------------------------------------
print("\n8. VALORES EN LA BASE")

valores_reales = obtener_valores_por_metodo("f1", umbral=7)

for metodo, lista in valores_reales.items():
    print(f"   {metodo}: {[round(v, 4) for v in lista]}")

assert len(valores_reales["BM25"]) >= 2
print("   valores recuperados de la base para los tres métodos: OK")

# ---------------------------------------------------------------------------
# 9. Ruta web de relevancia.
# ---------------------------------------------------------------------------
print("\n9. RUTA WEB /evaluacion/relevancia")

respuesta = cliente.post(
    "/evaluacion/relevancia",
    json={
        "id_consulta": id_consulta,
        "id_documento": documentos[0],
        "relevancia": 10,
        "metodo_observado": "BM25",
    },
)

assert respuesta.status_code == 200, respuesta.status_code

datos = respuesta.get_json()

print(f"   respuesta: {datos}")

assert datos["guardado"]
assert datos["relevancia"] == 10
assert datos["relevante"] is True
assert datos["evaluados"] == 3
assert datos["metricas"]["BM25"]["f1"] is not None
print("   guardado y métricas recalculadas: OK")

# Relevancia inválida.
respuesta = cliente.post(
    "/evaluacion/relevancia",
    json={"id_consulta": id_consulta, "id_documento": documentos[0], "relevancia": 50},
)

assert respuesta.status_code == 400
print("   relevancia 50 rechazada (400): OK")

# Consulta inexistente.
respuesta = cliente.post(
    "/evaluacion/relevancia",
    json={"id_consulta": 999999, "id_documento": documentos[0], "relevancia": 5},
)

assert respuesta.status_code == 404
print("   consulta inexistente (404): OK")

# ---------------------------------------------------------------------------
# 10. Páginas de métricas.
# ---------------------------------------------------------------------------
print("\n10. PÁGINAS DE MÉTRICAS")

respuesta = cliente.get(f"/evaluacion/consulta/{id_consulta}")
html = respuesta.get_data(as_text=True)

assert respuesta.status_code == 200
assert "Métricas de la consulta" in html
assert "Precisión" in html and "Recall" in html and "F1" in html
print("   métricas de la consulta: OK")

respuesta = cliente.get("/evaluacion/metricas")
html = respuesta.get_data(as_text=True)

assert respuesta.status_code == 200
assert "Contraste de la hipótesis" in html
assert "Friedman" in html
assert "grafico-comparativo" in html
assert ">= 3" not in html
print("   panel general con gráfico y estadística: OK")

respuesta = cliente.get(f"/evaluacion/metricas?umbral=7")
assert respuesta.status_code == 200
print("   filtro por umbral: OK")

limpiar()

print("\n" + "=" * 72)
print("TODAS LAS PRUEBAS PASARON")
print("=" * 72)
