# -*- coding: utf-8 -*-
"""Formatea los capitulos extrayendo en lineas legibles (wrap) y detecta titulos."""
import re
import sys

for nombre in ["cap1", "cap2", "cap3", "cap4"]:
    with open(rf"out\{nombre}.txt", encoding="utf-8") as f:
        t = f.read()
    # cortar en oraciones
    t = t.replace("  ", " ")
    # Insertar saltos despues de ". " y "]"
    t = re.sub(r"(?<=[.;])\s+", "\n", t)
    # detectar frases en mayusculas para marcar como titulo
    lineas = [ln.strip() for ln in t.split("\n")]
    salida = []
    for ln in lineas:
        if len(ln) > 400:
            # wrap
            for i in range(0, len(ln), 400):
                salida.append(ln[i:i+400])
        else:
            salida.append(ln)
    with open(rf"out\{nombre}_fmt.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(salida))
    print(nombre, len(salida), "lineas")
