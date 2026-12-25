"""
Inspecciona las cabeceras de los listados de Excel de doc_tesis/ListadosTesis.

Uso:
    .venv\\Scripts\\python.exe tools/inspeccionar_listados.py [ruta_carpeta]
"""

import sys
from pathlib import Path

RUTA_PROYECTO = Path(__file__).resolve().parents[1]

if str(RUTA_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RUTA_PROYECTO))

import xlrd
from openpyxl import load_workbook

from apps.documentos.importacion_excel import (
    construir_mapa_columnas,
    normalizar_cabecera,
)


def leer_excel(ruta, nombre_hoja):
    """Devuelve (cabeceras, tres filas de ejemplo) de una hoja."""

    if ruta.suffix.lower() == ".xls":

        libro = xlrd.open_workbook(str(ruta), formatting_info=False)

        hoja = libro.sheet_by_name(nombre_hoja)

        filas = []

        for i_hoja in range(min(hoja.nrows, 4)):
            fila = []

            for cell in hoja.row(i_hoja):
                valor = cell.value

                if isinstance(valor, float) and valor.is_integer():
                    valor = int(valor)

                fila.append(valor)

            filas.append(fila)

        return filas[0] if filas else [], filas[1:]

    libro = load_workbook(filename=str(ruta), read_only=True, data_only=True)

    hoja = libro[nombre_hoja]

    filas = []

    for fila in hoja.iter_rows(values_only=True, max_row=4):
        filas.append(list(fila))

    libro.close()

    return filas[0] if filas else [], filas[1:]


def hojas(ruta):
    """Devuelve los nombres de las hojas del libro."""

    if ruta.suffix.lower() == ".xls":
        libro = xlrd.open_workbook(str(ruta), on_demand=True)
        return libro.sheet_names()

    libro = load_workbook(filename=str(ruta), read_only=True)
    nombres = libro.sheetnames
    libro.close()
    return nombres


def main(carpeta):

    ruta = Path(carpeta)

    for archivo in sorted(ruta.glob("*.xls*")):

        print("=" * 78)
        print(f"ARCHIVO: {archivo.name}")

        for nombre_hoja in hojas(archivo):

            cabeceras, ejemplos = leer_excel(archivo, nombre_hoja)

            print("-" * 78)
            print(f"  HOJA: {nombre_hoja}")

            print("  CABECERAS:")
            for indice, cabecera in enumerate(cabeceras):
                print(f"    [{indice}] {cabecera!r}  -> {normalizar_cabecera(cabecera)!r}")

            mapa, ignoradas = construir_mapa_columnas(cabeceras)

            print(f"  MAPEADAS: {mapa}")
            print(f"  IGNORADAS: {ignoradas}")

            for fila in ejemplos:
                print(f"  EJEMPLO: {fila}")

        print()


if __name__ == "__main__":
    carpeta = (
        sys.argv[1]
        if len(sys.argv) > 1
        else str(RUTA_PROYECTO / "doc_tesis" / "ListadosTesis")
    )
    main(carpeta)
