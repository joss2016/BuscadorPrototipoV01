# -*- coding: utf-8 -*-
"""
Pruebas de la logica estadistica y de metricas que NO requieren base
de datos.

Cubren las correcciones hechas sobre los hallazgos del informe QA:

    1. Friedman debe detectar diferencias cuando cada metodo es
       constante pero sus valores difieren entre si.
    2. Friedman no debe declarar calculable si los tres metodos dan lo
       mismo en todas las consultas.
    3. El ajuste de Holm debe ser monotono y acotado a [0, 1].
    4. El emparejamiento por consulta de obtener_valores_por_metodo
       (funcion de apoyo) no debe mezclar consultas.
"""

import pytest

from apps.evaluacion.estadistica import (
    ajuste_holm,
    prueba_friedman,
    prueba_wilcoxon,
)


def test_friedman_detecta_constantes_entre_metodos():
    """
    Booleano=0.1, TF-IDF=0.5, BM25=0.9 en cinco consultas.
    Friedman debe dar estadistico 10 y p=0.0067 (calculable y
    significativo), no "no calculable".
    """

    resultado = prueba_friedman({
        "BOOLEANO": [0.1] * 5,
        "TFIDF": [0.5] * 5,
        "BM25": [0.9] * 5,
    })

    assert resultado["calculable"] is True
    assert resultado["estadistico"] == pytest.approx(10.0)
    assert resultado["p_valor"] == pytest.approx(0.0067379, abs=1e-5)
    assert resultado["significativo"] is True
    assert resultado["n"] == 5


def test_friedman_no_calculable_si_todo_es_identico():
    """Si los tres metodos dan exactamente lo mismo, no hay diferencia."""

    resultado = prueba_friedman({
        "BOOLEANO": [0.5] * 5,
        "TFIDF": [0.5] * 5,
        "BM25": [0.5] * 5,
    })

    assert resultado["calculable"] is False
    assert resultado["significativo"] is False


def test_friedman_muestra_insuficiente():
    """Con menos de MINIMO_CONSULTAS no se calcula."""

    resultado = prueba_friedman({
        "BOOLEANO": [0.1, 0.2],
        "TFIDF": [0.3, 0.4],
        "BM25": [0.5, 0.6],
    })

    assert resultado["calculable"] is False


def test_wilcoxon_diferencia_clara():
    """Si un metodo siempre supera al otro en varias consultas, p debe ser pequeno."""

    resultado = prueba_wilcoxon(
        "BM25", "BOOLEANO",
        [0.9, 0.8, 0.7, 0.6, 0.55, 0.65, 0.75],
        [0.1, 0.2, 0.3, 0.4, 0.45, 0.35, 0.25],
    )

    assert resultado["calculable"] is True
    assert resultado["diferencia_media"] > 0
    # Todas las diferencias son positivas: el p-valor debe ser pequeno
    # (con 7 pares, p bilateral exacto = 2/2^7 = 0.0156)
    assert resultado["p_valor"] < 0.05


def test_wilcoxon_sin_diferencias():
    """Series identicas -> p = 1, no significativo."""

    resultado = prueba_wilcoxon(
        "BM25", "TFIDF",
        [0.5, 0.5, 0.5, 0.5, 0.5],
        [0.5, 0.5, 0.5, 0.5, 0.5],
    )

    assert resultado["calculable"] is True
    assert resultado["p_valor"] == pytest.approx(1.0)
    assert resultado["significativo"] is False


def test_ajuste_holm_monotono_y_acotado():
    """Holm conserva el orden y no supera 1."""

    ajustados = ajuste_holm([0.01, 0.04, 0.03])

    assert len(ajustados) == 3
    assert all(0.0 <= valor <= 1.0 for valor in ajustados)
    # El menor p-valor (0.01) multiplicado por 3 -> 0.03
    assert ajustados[0] == pytest.approx(0.03)
    # El orden de magnitud debe respetar el orden original de p-valores
    assert ajustados[0] <= ajustados[2]
    assert ajustados[0] <= ajustados[1]


def test_ajuste_holm_vacio():
    assert ajuste_holm([]) == []
