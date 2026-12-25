# -*- coding: utf-8 -*-
"""
Pruebas de las funciones puras de calculo de metricas.
No requieren base de datos.
"""

import pytest

from apps.evaluacion.metricas import (
    calcular_conteos,
    calcular_f1,
    calcular_precision,
    calcular_recall,
)
from apps.evaluacion.metricas import _metricas_consolidadas


def test_precision_basica():
    assert calcular_precision(3, 1) == pytest.approx(0.75)


def test_precision_sin_recuperados_es_cero():
    """Si no se recupera nada, la precision convencional es 0."""

    assert calcular_precision(0, 0) == 0.0


def test_recall_basica():
    assert calcular_recall(2, 2) == pytest.approx(0.5)


def test_recall_sin_relevantes_es_none():
    """Sin relevantes conocidos, el recall no es calculable (None)."""

    assert calcular_recall(0, 0) is None


def test_recall_con_un_relevante_no_recuperado_es_cero():
    """Hay relevantes (FN > 0) pero ninguno recuperado -> recall 0."""

    assert calcular_recall(0, 1) == 0.0


def test_f1_media_armonica():
    assert calcular_f1(0.5, 0.5) == pytest.approx(0.5)
    assert calcular_f1(1.0, 0.5) == pytest.approx(2 / 3)


def test_f1_none_si_recall_none():
    assert calcular_f1(0.5, None) is None


def test_f1_cero_si_ambos_cero():
    assert calcular_f1(0.0, 0.0) == 0.0


def test_conteos_con_juicio_umbral():
    recuperados = [1, 2, 3, 4]
    juicios = {1: 9, 2: 3, 3: 8}

    conteos = calcular_conteos(recuperados, juicios, umbral=7)

    # VP = {1, 3}, FP = {2, 4}, FN = {}
    assert conteos["verdaderos_positivos"] == 2
    assert conteos["falsos_positivos"] == 2
    assert conteos["falsos_negativos"] == 0
    assert conteos["cantidad_relevantes"] == 2
    assert conteos["no_evaluados"] == 1  # documento 4


def test_conteos_falsos_negativos():
    """Un relevante no recuperado cuenta como FN."""

    recuperados = [1]
    juicios = {1: 9, 2: 10, 3: 8}

    conteos = calcular_conteos(recuperados, juicios, umbral=7)

    assert conteos["verdaderos_positivos"] == 1
    assert conteos["falsos_negativos"] == 2
    assert conteos["falsos_positivos"] == 0


def test_metricas_consolidadas_prioriza_consenso():
    """
    Si hay una fila de consenso (id_usuario=None) y una de un evaluador,
    se conserva la de consenso.
    """

    metricas = [
        {"id_consulta": 1, "metodo": "BM25", "umbral": 7,
         "precision": 0.5, "recall": 0.5, "f1": 0.5, "id_usuario": None},
        {"id_consulta": 1, "metodo": "BM25", "umbral": 7,
         "precision": 0.9, "recall": 0.9, "f1": 0.9, "id_usuario": 10},
    ]

    consolidadas = _metricas_consolidadas(metricas)

    assert len(consolidadas) == 1
    assert consolidadas[0]["precision"] == 0.5


def test_metricas_consolidadas_sin_consenso_toma_evaluador():
    """
    Si no hay consenso pero hay dos evaluadores, se toma uno solo
    (el de mayor id) para no duplicar la consulta.
    """

    metricas = [
        {"id_consulta": 1, "metodo": "BM25", "umbral": 7,
         "precision": 0.5, "recall": 0.5, "f1": 0.5, "id_usuario": 10},
        {"id_consulta": 1, "metodo": "BM25", "umbral": 7,
         "precision": 0.9, "recall": 0.9, "f1": 0.9, "id_usuario": 20},
    ]

    consolidadas = _metricas_consolidadas(metricas)

    assert len(consolidadas) == 1
    assert consolidadas[0]["id_usuario"] == 20
