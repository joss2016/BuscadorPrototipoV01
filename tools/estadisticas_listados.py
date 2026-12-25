"""
Estadísticas de los listados Excel (solo lectura).

Uso:
    .venv\\Scripts\\python.exe tools\\estadisticas_listados.py
"""

import re
import sys
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parents[1] / "doc_tesis" / "ListadosTesis"

from openpyxl import load_workbook
import xlrd


def leer_filas(ruta):
    """Devuelve (encabezado, filas) de la primera hoja con datos."""
    if ruta.suffix.lower() == ".xlsx":
        wb = load_workbook(ruta, read_only=True, data_only=True)
        hoja = wb.worksheets[0]
        datos = [f for f in hoja.iter_rows(values_only=True)]
        wb.close()
    else:
        libro = xlrd.open_workbook(str(ruta))
        hoja = libro.sheets()[0]
        datos = [hoja.row_values(i) for i in range(hoja.nrows)]
    encabezado = [str(v).strip() if v is not None else "" for v in datos[0]]
    filas = [f for f in datos[1:] if any(str(v).strip() for v in f if v is not None)]
    return encabezado, filas


def col(enc, fila, nombre):
    for i, c in enumerate(enc):
        if c.upper().startswith(nombre.upper()):
            return str(fila[i]).strip() if i < len(fila) and fila[i] is not None else ""
    return ""


def main():
    for ruta in sorted(BASE.glob("*.xls*")):
        enc, filas = leer_filas(ruta)
        print("=" * 80)
        print(f"{ruta.name}: {len(filas)} filas | columnas: {enc}")

        codigos = [col(enc, f, "CODIGO") or col(enc, f, "Nro") for f in filas]
        codigos = [c for c in codigos if c]
        vacios = sum(1 for f in filas if not (col(enc, f, "CODIGO") or col(enc, f, "Nro")))
        rep = [c for c, n in Counter(codigos).items() if n > 1]
        print(f"  códigos únicos: {len(set(codigos))} | vacíos: {vacios} | repetidos: {len(rep)} {rep[:5]}")

        autores = [col(enc, f, "AUTOR") for f in filas]
        multi = [a for a in autores if ";" in a or "&" in a or " y " in a.lower()]
        print(f"  autores con separador (; & 'y'): {len(multi)}  ej: {multi[:3]}")

        tutores = [col(enc, f, "TUTOR") for f in filas]
        sin_com = sum(1 for t in tutores if t and "," not in t)
        print(f"  tutores sin coma (nombre primero): {sin_com}")
        print(f"    ej: {[t for t in tutores if t and ',' not in t][:5]}")

        revisores = [col(enc, f, "REVISOR") for f in filas]
        print(f"  revisores vacíos/'Sin Revisor'/'-': {sum(1 for r in revisores if r.strip().lower() in ('', '-', 'sin revisor'))}")

        anios = [col(enc, f, "AÑO") or col(enc, f, "ANO") for f in filas]
        anios = [a for a in anios if a]
        raros = [a for a in anios if not re.fullmatch(r"\d{4}(\.0)?", a)]
        print(f"  años: {len(anios)} | rango {min(anios) if anios else '-'}..{max(anios) if anios else '-'} | raros {raros[:5]}")

        # Descriptores
        desc_llenos = sum(1 for f in filas if col(enc, f, "DESCRIPTOR"))
        print(f"  filas con descriptor 1: {desc_llenos}")
        print()


if __name__ == "__main__":
    main()
