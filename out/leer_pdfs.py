# -*- coding: utf-8 -*-
"""Resume los PDFs de referencia: primeras paginas, indice y palabras clave."""
import glob
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import pymupdf

for p in sorted(glob.glob(r"doc_tesis\referencias\*.pdf")):
    nombre = os.path.basename(p)
    if nombre in ("01_irbookonlinereading.pdf", "merged.pdf"):
        continue
    d = pymupdf.open(p)
    n = d.page_count
    # primeras 4 paginas
    txt = ""
    for i in range(min(4, n)):
        txt += d[i].get_text()
    txt = " ".join(txt.split())
    # buscar resumen
    low = txt.lower()
    idx = low.find("resumen")
    if idx == -1:
        idx = low.find("abstract")
    frag = txt[idx:idx + 700] if idx != -1 else txt[:700]
    print("=" * 100)
    print(nombre, "| paginas:", n)
    print(frag)
