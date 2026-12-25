# -*- coding: utf-8 -*-
"""
Pruebas de los tres motores de busqueda con un corpus controlado.
No requieren base de datos.
"""

from apps.busqueda.bm25 import MotorBM25
from apps.busqueda.booleano import MotorBooleano
from apps.busqueda.comparador import ejecutar_busqueda_comparativa
from apps.busqueda.preprocesamiento import normalizar_texto
from apps.busqueda.tfidf import MotorTFIDF


DOCUMENTOS = [
    {"id_documento": 1, "titulo": "Modelos booleanos",
     "autor": "Autor Uno", "anio": 2020,
     "texto": "recuperacion informacion modelos booleanos"},
    {"id_documento": 2, "titulo": "TF-IDF vectorial",
     "autor": "Autor Dos", "anio": 2021,
     "texto": "recuperacion informacion tfidf vectorial"},
    {"id_documento": 3, "titulo": "BM25 probabilistico",
     "autor": "Autor Tres", "anio": 2022,
     "texto": "recuperacion informacion bm25 probabilistico"},
    {"id_documento": 4, "titulo": "Redes neuronales",
     "autor": "Autor Cuatro", "anio": 2023,
     "texto": "redes neuronales aprendizaje profundo"},
    {"id_documento": 5, "titulo": "Bases de datos",
     "autor": "Autor Cinco", "anio": 2024,
     "texto": "bases datos relacionales sql"},
]


def test_normalizar_texto():
    assert normalizar_texto("  Recuperación  de   Información ") == (
        "recuperacion de informacion"
    )


def test_bm25_prefiere_documento_especifico():
    motor = MotorBM25(DOCUMENTOS)
    resultados = motor.buscar("profundo", limite=5)

    assert resultados
    assert resultados[0]["id_documento"] == 4


def test_tfidf_recupera_documento_relevante():
    motor = MotorTFIDF(DOCUMENTOS)
    resultados = motor.buscar("vectorial", limite=5)

    assert resultados
    assert resultados[0]["id_documento"] == 2


def test_booleano_and():
    motor = MotorBooleano(DOCUMENTOS)
    resultados = motor.buscar("recuperacion AND bm25", limite=10)

    ids = [r["id_documento"] for r in resultados]
    assert ids == [3]


def test_booleano_or():
    motor = MotorBooleano(DOCUMENTOS)
    resultados = motor.buscar("bm25 OR vectorial", limite=10)

    ids = {r["id_documento"] for r in resultados}
    assert ids == {2, 3}


def test_booleano_sin_resultados_devuelve_lista_vacia():
    motor = MotorBooleano(DOCUMENTOS)
    resultados = motor.buscar("xyznoexiste", limite=10)

    assert resultados == []


def test_comparador_ejecuta_los_tres_metodos():
    ejecucion = ejecutar_busqueda_comparativa(
        "recuperacion informacion",
        limite=10,
        documentos=DOCUMENTOS,
    )

    assert set(ejecucion["resultados"].keys()) == {"BOOLEANO", "TFIDF", "BM25"}
    assert "parametros" in ejecucion
    assert ejecucion["total_documentos"] == len(DOCUMENTOS)


def test_consulta_vacia():
    ejecucion = ejecutar_busqueda_comparativa(
        "", limite=10, documentos=DOCUMENTOS
    )

    assert all(len(lista) == 0 for lista in ejecucion["resultados"].values())
