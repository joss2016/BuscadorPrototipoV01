"""
Verificación de los tres motores de búsqueda con un corpus controlado.

Comprueba que los cálculos coinciden con los valores esperados a mano,
sin depender de la base de datos. Es la prueba que respalda la
implementación de las fórmulas en la tesis.

Corpus de prueba (5 documentos):

    d1: recuperacion informacion modelos booleanos
    d2: recuperacion informacion tfidf vectorial
    d3: recuperacion informacion bm25 probabilistico
    d4: redes neuronales aprendizaje profundo
    d5: bases datos relacionales sql
"""

import sys
from pathlib import Path

RUTA_PROYECTO = Path(__file__).resolve().parents[1]

if str(RUTA_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RUTA_PROYECTO))

from apps.busqueda.bm25 import MotorBM25
from apps.busqueda.booleano import MotorBooleano
from apps.busqueda.comparador import ejecutar_busqueda_comparativa
from apps.busqueda.preprocesamiento import (
    construir_texto_busqueda_combinado,
    extraer_terminos_consulta,
    normalizar_texto,
    procesar_texto,
    reducir_termino,
)
from apps.busqueda.tfidf import MotorTFIDF


DOCUMENTOS = [
    {
        "id_documento": 1,
        "titulo": "Modelos booleanos",
        "autor": "Autor Uno",
        "anio": 2020,
        "texto": "recuperacion informacion modelos booleanos",
    },
    {
        "id_documento": 2,
        "titulo": "TF-IDF vectorial",
        "autor": "Autor Dos",
        "anio": 2021,
        "texto": "recuperacion informacion tfidf vectorial",
    },
    {
        "id_documento": 3,
        "titulo": "BM25 probabilistico",
        "autor": "Autor Tres",
        "anio": 2022,
        "texto": "recuperacion informacion bm25 probabilistico",
    },
    {
        "id_documento": 4,
        "titulo": "Redes neuronales",
        "autor": "Autor Cuatro",
        "anio": 2023,
        "texto": "redes neuronales aprendizaje profundo",
    },
    {
        "id_documento": 5,
        "titulo": "Bases de datos",
        "autor": "Autor Cinco",
        "anio": 2024,
        "texto": "bases datos relacionales sql",
    },
]


def probar_preprocesamiento():
    """Comprueba normalización, tokenización y stemming."""

    print("\n1. PREPROCESAMIENTO")

    assert normalizar_texto("Sistemas de Información Geográfica") == \
        "sistemas de informacion geografica"
    print("   normalizar_texto: OK")

    assert procesar_texto("Los Sistemas de Información") == \
        ["sistemas", "informacion"]
    print("   procesar_texto (quita stopwords): OK")

    assert reducir_termino("sistemas") == "sistema"
    assert reducir_termino("informacion") == "informa"
    assert reducir_termino("redes") == "rede"
    print("   reducir_termino: OK")

    assert extraer_terminos_consulta("Los sistemas de información") == \
        ["sistema", "informa"]
    print("   extraer_terminos_consulta: OK")

    combinado = construir_texto_busqueda_combinado({
        "titulo_normalizado": "sistema de gestion",
        "autor_normalizado": "juan perez",
        "resumen_normalizado": "propuesta de un sistema",
    })

    assert combinado == "sistema de gestion juan perez propuesta de un sistema"
    print("   construir_texto_busqueda_combinado: OK")


def probar_booleano():
    """Comprueba el motor Booleano con los tres operadores."""

    print("\n2. MOTOR BOOLEANO")

    motor = MotorBooleano(DOCUMENTOS)

    # OR: recuperacion aparece en d1, d2, d3; neuronales en d4.
    resultados = motor.buscar("recuperacion neuronales", operador_predeterminado="OR")
    ids = [r["id_documento"] for r in resultados]
    assert set(ids) == {1, 2, 3, 4}, ids
    print(f"   OR  -> {ids} (esperado 1,2,3,4): OK")

    # AND: ningún documento tiene AMBOS términos (recuperacion y
    # neuronales).
    #
    # DESDE EL SPRINT 04 hay respaldo: si el AND no encuentra nada, el
    # motor repite la consulta con OR (sin repetir documentos) y lo indica
    # con "operador_aplicado". Es la estrategia solicitada para que el
    # método Booleano no devuelva cero resultados cuando el usuario elige
    # AND.
    resultados = motor.buscar("recuperacion neuronales", operador_predeterminado="AND")
    ids = [r["id_documento"] for r in resultados]
    assert motor.ultimo_operador_respaldo == "OR", motor.ultimo_operador_respaldo
    assert set(ids) == {1, 2, 3, 4}, ids
    assert len(ids) == len(set(ids)), "documentos repetidos en el respaldo"
    print(f"   AND sin coincidencias -> respaldo OR {ids}: OK")

    # AND con términos del mismo documento.
    resultados = motor.buscar("recuperacion AND informacion")
    ids = [r["id_documento"] for r in resultados]
    assert set(ids) == {1, 2, 3}, ids
    print(f"   'recuperacion AND informacion' -> {ids}: OK")

    # NOT: recuperacion en 1,2,3; excluye d4 (neuronales).
    resultados = motor.buscar("recuperacion NOT informacion")
    ids = [r["id_documento"] for r in resultados]
    assert ids == [], ids
    print("   'recuperacion NOT informacion' -> [] (todos tienen informacion): OK")

    # NOT que sí excluye algo.
    resultados = motor.buscar("recuperacion NOT tfidf")
    ids = [r["id_documento"] for r in resultados]
    assert set(ids) == {1, 3}, ids
    print(f"   'recuperacion NOT tfidf' -> {ids}: OK")

    # Prefijo: "sistema" (de la consulta) debe alcanzar "sistemas".
    documentos_sistema = [
        {"id_documento": 10, "titulo": "x", "autor": "a", "anio": 2020,
         "texto": "sistemas gestion"},
    ]
    motor_sistema = MotorBooleano(documentos_sistema)
    resultados = motor_sistema.buscar("sistema")
    assert [r["id_documento"] for r in resultados] == [10], resultados
    print("   prefijo 'sistema' -> 'sistemas': OK")


def probar_tfidf():
    """Comprueba el motor TF-IDF."""

    print("\n3. MOTOR TF-IDF")

    motor = MotorTFIDF(DOCUMENTOS)

    # "informacion" aparece en 3 de 5 documentos.
    idf_informacion = motor.calcular_idf("informacion")
    esperado = __import__("math").log((5 + 1) / (3 + 1)) + 1
    assert abs(idf_informacion - esperado) < 1e-9
    print(f"   idf('informacion') = {idf_informacion:.6f} "
          f"(esperado {esperado:.6f}): OK")

    # "profundo" aparece en 1 de 5 documentos: mayor IDF.
    idf_profundo = motor.calcular_idf("profundo")
    assert idf_profundo > idf_informacion
    print(f"   idf('profundo') = {idf_profundo:.6f} > idf('informacion'): OK")

    # tf normalizado: 1 aparición en documento de 4 términos.
    tf = motor.calcular_tf("informacion", 1)
    assert abs(tf - 0.25) < 1e-9, tf
    print(f"   tf('informacion', d1) = {tf} (esperado 0.25): OK")

    # Una consulta con un término raro debe devolver ese documento primero.
    resultados = motor.buscar("profundo")
    assert resultados[0]["id_documento"] == 4, resultados
    print("   'profundo' -> d4 en primer lugar: OK")

    # Similitudes entre 0 y 1.
    for r in motor.buscar("recuperacion informacion"):
        assert 0 <= r["puntaje"] <= 1.000001, r
    print("   similitudes en [0, 1]: OK")


def probar_bm25():
    """Comprueba el motor BM25."""

    print("\n4. MOTOR BM25")

    motor = MotorBM25(DOCUMENTOS)

    assert motor.k1 == 1.5 and motor.b == 0.75
    print("   parámetros k1=1.5, b=0.75: OK")

    # IDF de BM25.
    idf = motor.calcular_idf("informacion")
    esperado = __import__("math").log((5 - 3 + 0.5) / (3 + 0.5) + 1)
    assert abs(idf - esperado) < 1e-9
    print(f"   idf('informacion') = {idf:.6f}: OK")

    # Contribución manual de "informacion" en d1:
    # f=1, |d|=4, avgdl=4, k1=1.5, b=0.75
    # denominador = 1 + 1.5*(1 - 0.75 + 0.75*1) = 2.5
    # puntaje = idf * (1 * 2.5) / 2.5 = idf
    aporte = motor.calcular_puntaje_termino("informacion", 1)
    assert abs(aporte - idf) < 1e-9, (aporte, idf)
    print(f"   aporte('informacion', d1) = {aporte:.6f} = idf: OK")

    # Un documento más largo debe obtener menos puntaje por el mismo término.
    documentos_largos = [
        {"id_documento": 1, "titulo": "corto", "autor": "a", "anio": 2020,
         "texto": "informacion"},
        {"id_documento": 2, "titulo": "largo", "autor": "b", "anio": 2020,
         "texto": "informacion " + " ".join(["relleno"] * 20)},
    ]
    motor_largo = MotorBM25(documentos_largos)
    aporte_corto = motor_largo.calcular_puntaje_termino("informacion", 1)
    aporte_largo = motor_largo.calcular_puntaje_termino("informacion", 2)
    assert aporte_corto > aporte_largo, (aporte_corto, aporte_largo)
    print("   penalización por longitud: OK")

    # Ranking.
    resultados = motor.buscar("profundo")
    assert resultados[0]["id_documento"] == 4
    print("   'profundo' -> d4 en primer lugar: OK")


def probar_comparador():
    """Comprueba la ejecución comparativa con los tres motores."""

    print("\n5. COMPARADOR")

    ejecucion = ejecutar_busqueda_comparativa(
        "recuperacion informacion",
        limite=3,
        documentos=DOCUMENTOS,
    )

    assert set(ejecucion["resultados"].keys()) == {"BOOLEANO", "TFIDF", "BM25"}
    assert ejecucion["total_documentos"] == 5
    assert len(ejecucion["resultados"]["TFIDF"]) == 3

    for metodo, resultados in ejecucion["resultados"].items():
        for resultado in resultados:
            for clave in ("id_documento", "titulo", "autor", "anio",
                          "puntaje", "posicion", "detalle"):
                assert clave in resultado, (metodo, clave)

    print("   estructura común de resultados: OK")
    print("   tiempos:", ejecucion["tiempos"])
    print("   parámetros BM25:", ejecucion["parametros"]["bm25"])


def probar_consulta_vacia():
    """Una consulta vacía no debe recuperar nada."""

    print("\n6. CASOS LÍMITE")

    for motor in (MotorBooleano(DOCUMENTOS), MotorTFIDF(DOCUMENTOS),
                  MotorBM25(DOCUMENTOS)):
        assert motor.buscar("") == [], motor.nombre
        assert motor.buscar("   ") == [], motor.nombre

    print("   consulta vacía -> []: OK")

    # Corpus vacío.
    for motor in (MotorBooleano([]), MotorTFIDF([]), MotorBM25([])):
        assert motor.buscar("informacion") == [], motor.nombre

    print("   corpus vacío -> []: OK")


if __name__ == "__main__":

    print("=" * 70)
    print("VERIFICACIÓN DE LOS MOTORES DE BÚSQUEDA")
    print("=" * 70)

    probar_preprocesamiento()
    probar_booleano()
    probar_tfidf()
    probar_bm25()
    probar_comparador()
    probar_consulta_vacia()

    print("\n" + "=" * 70)
    print("TODAS LAS VERIFICACIONES PASARON")
    print("=" * 70)
