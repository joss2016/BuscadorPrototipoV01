# -*- coding: utf-8 -*-
"""Extrae texto legible de un .doc binario usando solo el stream de texto."""
import re
import sys

ruta = r"doc_tesis\referencias\TG-ComparacionMetodosJLTB2026_d.doc"
data = open(ruta, "rb").read()
text = data.decode("latin-1", errors="ignore")
# El cuerpo del doc está en UTF-16LE; probar decodificación utf-16le sobre el
# stream WordDocument. Heurística: buscar secuencias UTF-16 con letras.
# Alternativa robusta: decodificar todo el archivo como utf-16le.
txt = data.decode("utf-16-le", errors="ignore")
# limpiar caracteres de control
clean = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]+", "\n", txt)
clean = clean.replace("\r", "\n")
# keep lines with enough printable
lines = []
for ln in clean.split("\n"):
    s = ln.strip()
    if len(s) >= 2:
        lines.append(s)
out = "\n".join(lines)
with open(r"out\tesis_texto.txt", "w", encoding="utf-8") as f:
    f.write(out)
print("chars:", len(out), "lines:", len(lines))
print(out[:1500])
