# -*- coding: utf-8 -*-
"""Extrae indice, objetivos, metodologia, conclusiones de T.3109."""
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import pymupdf

d = pymupdf.open(r"doc_tesis\referencias\T.3109_.pdf")
n = d.page_count

# buscar paginas con indice, resumen, objetivos, hipotesis, metodologia
claves = ["indice", "índice", "resumen", "objetivo general", "hipotesis", "hipótesis", "metodologia", "metodología", "conclusiones"]
for i in range(n):
    t = d[i].get_text()
    low = t.lower()
    if "objetivo general" in low or "planteamiento del problema" in low or "hipotesis" in low or "hipótesis" in low:
        print("=" * 100)
        print("PAGINA", i + 1)
        print(" ".join(t.split())[:1800])
