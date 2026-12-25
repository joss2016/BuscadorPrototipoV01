"""
Diagnostico del contenido de los listados (una sola copia).

Uso:
    .venv\\Scripts\\python.exe tools\\diagnostico_listados.py
"""

import sys
from collections import Counter
from pathlib import Path

RUTA_PROYECTO = Path(__file__).resolve().parents[1]

if str(RUTA_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RUTA_PROYECTO))

from tools.contar_listados import filas_de, BASE


def main():
    filas = filas_de(BASE / "alejandro.xls", "TesisProy")
    cabecera = [str(c) if c is not None else "" for c in filas[0]]
    datos = filas[1:]

    print("CABECERA:")
    for i, c in enumerate(cabecera):
        print(f"  [{i}] {c!r}")

    print(f"\nFILAS DE DATOS: {len(datos)}")

    # A. Distribucion de autores
    conteo_partes = Counter()
    muestras_2 = []
    for f in datos:
        autor = str(f[2] or "").strip() if len(f) > 2 else ""
        if ";" in autor:
            partes = [p for p in autor.split(";") if p.strip()]
            conteo_partes[len(partes)] += 1
            if len(partes) == 2 and len(muestras_2) < 15:
                muestras_2.append((f[0], autor))
        elif autor:
            conteo_partes[1] += 1

    print("\nAUTORES (separados por ';'):")
    for k in sorted(conteo_partes):
        print(f"  {k} autor(es): {conteo_partes[k]}")

    print("\nMUESTRAS DE 2 AUTORES:")
    for codigo, autor in muestras_2:
        print(f"  {codigo} :: {autor}")

    # B. Valores de la columna 9 (metodologia?)
    print("\nCOLUMNA 9 (valores distintos):")
    valores9 = Counter(str(f[9] or "").strip() for f in datos if len(f) > 9)
    for v, n in valores9.most_common(15):
        print(f"  {n:5d}  {v[:70]!r}")

    # C. Tipo de trabajo
    print("\nTIPO DE TRABAJO (col 5):")
    for v, n in Counter(str(f[5] or "").strip() for f in datos).most_common():
        print(f"  {n:5d}  {v!r}")

    # D. Nivel academico (col 6)
    print("\nNIVEL (col 6):")
    for v, n in Counter(str(f[6] or "").strip() for f in datos).most_common():
        print(f"  {n:5d}  {v!r}")

    # E. Docentes
    docentes = filas_de(BASE / "alejandro.xls", "Docentes")
    print(f"\nDOCENTES: {len(docentes)-1} filas")
    for f in docentes[:6]:
        print(f"  {f}")


if __name__ == "__main__":
    main()
