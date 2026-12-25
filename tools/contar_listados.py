"""
Cuenta filas utiles y compara listados de doc_tesis/ListadosTesis.

Uso:
    .venv\\Scripts\\python.exe tools\\contar_listados.py
"""

import hashlib
import sys
from pathlib import Path

RUTA_PROYECTO = Path(__file__).resolve().parents[1]

if str(RUTA_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RUTA_PROYECTO))

import xlrd
from openpyxl import load_workbook

BASE = RUTA_PROYECTO / "doc_tesis" / "ListadosTesis"


def filas_de(ruta, hoja):
    """Devuelve todas las filas (listas) de una hoja."""
    if ruta.suffix.lower() == ".xls":
        libro = xlrd.open_workbook(str(ruta))
        sh = libro.sheet_by_name(hoja)
        salida = []
        for i in range(sh.nrows):
            fila = []
            for cell in sh.row(i):
                v = cell.value
                if isinstance(v, float) and v.is_integer():
                    v = int(v)
                fila.append(v)
            salida.append(fila)
        return salida

    libro = load_workbook(filename=str(ruta), read_only=True, data_only=True)
    salida = [list(f) for f in libro[hoja].iter_rows(values_only=True)]
    libro.close()
    return salida


def hojas_de(ruta):
    if ruta.suffix.lower() == ".xls":
        return xlrd.open_workbook(str(ruta), on_demand=True).sheet_names()
    libro = load_workbook(filename=str(ruta), read_only=True)
    nombres = libro.sheetnames
    libro.close()
    return nombres


def firma(filas):
    """Huella del contenido completo de una hoja."""
    h = hashlib.sha256()
    for fila in filas:
        h.update(repr(fila).encode("utf-8", "replace"))
    return h.hexdigest()[:12]


def main():
    firmas = {}
    for archivo in sorted(BASE.glob("*.xls*")):
        print("=" * 78)
        print(f"ARCHIVO: {archivo.name}")
        for hoja in hojas_de(archivo):
            filas = filas_de(archivo, hoja)
            utiles = [f for f in filas[1:] if any(str(v).strip() for v in f if v is not None)]
            s = firma(filas)
            firmas.setdefault(s, []).append(f"{archivo.name}::{hoja}")
            print(f"  {hoja:12s} filas={len(filas):5d} utiles={len(utiles):5d} firma={s}")

    print("=" * 78)
    print("HOJAS CON CONTENIDO IDENTICO:")
    for s, nombres in firmas.items():
        if len(nombres) > 1:
            print(f"  {s}: {nombres}")


if __name__ == "__main__":
    main()
