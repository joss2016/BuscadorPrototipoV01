"""Ejecuta búsquedas de prueba contra el repositorio real."""

import sys
from pathlib import Path

RUTA_PROYECTO = Path(__file__).resolve().parents[1]

if str(RUTA_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RUTA_PROYECTO))

from apps.busqueda.comparador import ejecutar_busqueda_comparativa


CONSULTAS = [
    "recuperación de información",
    "tfidf bm25 booleano",
    "redes neuronales aprendizaje",
    "bibliotecas digitales",
    "maestría",
    "documentos académicos clasificación",
]


def mostrar(resultado, titulo, limite=5):
    print(f"\n  {titulo}:")
    if not resultado:
        print("    (sin resultados)")
        return
    for r in resultado[:limite]:
        print(
            f"    {r['posicion']}. [{r['id_documento']}] "
            f"{r['titulo'][:55]}... ({r['anio']}) puntaje={r['puntaje']}"
        )


for consulta in CONSULTAS:

    ejecucion = ejecutar_busqueda_comparativa(consulta, limite=5)

    print("\n" + "=" * 72)
    print(f"CONSULTA: {consulta!r}")
    print(f"Documentos indexados: {ejecucion['total_documentos']}")
    print("=" * 72)

    mostrar(ejecucion["resultados"]["BOOLEANO"], "BOOLEANO")
    mostrar(ejecucion["resultados"]["TFIDF"], "TF-IDF")
    mostrar(ejecucion["resultados"]["BM25"], "BM25")

    print("\n  tiempos:", ejecucion["tiempos"])
