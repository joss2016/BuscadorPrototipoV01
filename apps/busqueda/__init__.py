"""
===============================================================================
PROYECTO: Prototipo de búsqueda de trabajos de grado

ARCHIVO: apps/busqueda/__init__.py
MÓDULO: Motores de recuperación de información
VERSIÓN: 1.0
FECHA: 08/12/2026

DESCRIPCIÓN:
    Paquete que contiene los tres motores de búsqueda comparados en la
    tesis y las utilidades compartidas.

MÓDULOS:
    preprocesamiento: normalización, tokenización y stopwords.
    base:            clase MotorBusqueda, índice invertido y estructura
                     común de resultados.
    booleano:        motor Booleano.
    tfidf:           motor TF-IDF (modelo vectorial).
    bm25:            motor BM25 (modelo probabilístico).
    comparador:      ejecución comparativa de los tres motores.
===============================================================================
"""
