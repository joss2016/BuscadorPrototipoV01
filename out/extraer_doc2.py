# -*- coding: utf-8 -*-
"""Extrae texto legible de un .doc binario combinando heurísticas."""
import re

ruta = r"doc_tesis\referencias\TG-ComparacionMetodosJLTB2026_d.doc"
data = open(ruta, "rb").read()

# Un documento .doc tiene el texto en el stream WordDocument en codificacion
# de 8 bits (cp1252) y/o UTF-16LE. Intentamos ambos y elegimos el que
# produzca texto coherente en espanol.
def es_espanol(txt, n=20000):
    muestra = txt[:n].lower()
    claves = [" de la ", " que ", " para ", " los ", " las ", " con ", " el ", " del ", " se "]
    return sum(muestra.count(c) for c in claves)

# 1) cp1252 / latin1 del archivo completo, quitar basura
latin = data.decode("latin-1", errors="ignore")
runs_latin = re.findall(r"[\x20-\x7E\xA0-\xFF]{6,}", latin)
txt_latin = " ".join(runs_latin)

# 2) utf-16le del archivo completo
u16 = data.decode("utf-16-le", errors="ignore")
runs_u16 = re.findall(r"[^\x00-\x08\x0b\x0c\x0e-\x1f]{6,}", u16)
txt_u16 = " ".join(runs_u16)

print("score latin:", es_espanol(txt_latin, 100000), "len", len(txt_latin))
print("score u16  :", es_espanol(txt_u16, 100000), "len", len(txt_u16))

mejor = txt_latin if es_espanol(txt_latin, 100000) >= es_espanol(txt_u16, 100000) else txt_u16
# limpiar secuencias raras
mejor = re.sub(r"\s+", " ", mejor)
with open(r"out\tesis_texto2.txt", "w", encoding="utf-8") as f:
    f.write(mejor)
print("guardado out\\tesis_texto2.txt chars:", len(mejor))
