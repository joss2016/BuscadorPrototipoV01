"""
Compara los códigos de la lista nueva de biblioteca (T-4000... de 2026,
los que aparecen en las fotos y en el Excel que está dentro de la
carpeta de fotos) contra el listado histórico T.001..T.1631.

Solo lectura.

Uso:
    .venv\\Scripts\\python.exe tools\\comparar_listado_2026.py
"""

import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]

if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from openpyxl import load_workbook
import xlrd

from apps.documentos.importacion_excel import convertir_valor_texto

BASE = RAIZ / "doc_tesis" / "ListadosTesis"


def normalizar_codigo(texto):
    """T.001, T-4000 y t 4000 se comparan igual: T001 / T4000."""
    limpio = (texto or "").upper().strip()
    limpio = re.sub(r"[\s\.\-_/]", "", limpio)
    return limpio


def leer_listado_historico():
    ruta = BASE / "Ange.xlsx"
    libro = load_workbook(ruta, read_only=True, data_only=True)
    hoja = libro["TesisProy"]
    registros = {}
    for fila in list(hoja.iter_rows(values_only=True))[1:]:
        if not fila or fila[0] is None:
            continue
        codigo = convertir_valor_texto(fila[0])
        registros[normalizar_codigo(codigo)] = {
            "codigo": codigo.strip(),
            "titulo": convertir_valor_texto(fila[1]) if len(fila) > 1 else "",
            "autor": convertir_valor_texto(fila[2]) if len(fila) > 2 else "",
            "anio": convertir_valor_texto(fila[7]) if len(fila) > 7 else "",
        }
    libro.close()
    return registros


def imprimir_hoja(ruta, hoja_objetivo=None):
    registros = {}

    if ruta.suffix.lower() == ".xlsx":
        libro = load_workbook(ruta, read_only=True, data_only=True)
        hojas = [(h.title, list(h.iter_rows(values_only=True))) for h in libro.worksheets]
        libro.close()
    else:
        libro = xlrd.open_workbook(str(ruta))
        hojas = [(h.name, [h.row_values(i) for i in range(h.nrows)]) for h in libro.sheets()]

    print("=" * 78)
    print(f"ARCHIVO: {ruta.relative_to(RAIZ)}")

    for nombre, valores in hojas:
        if not valores:
            continue
        print("-" * 78)
        print(f"  HOJA '{nombre}': {len(valores)} filas")
        print(f"  CABECERA: {[str(c)[:22] for c in valores[0] if c is not None]}")
        for fila in valores[1:4]:
            print(f"    {[str(c)[:30] for c in fila if str(c).strip()]}")
        for fila in valores[1:]:
            if not fila:
                continue
            codigo = ""
            for celda in fila[:2]:
                texto = convertir_valor_texto(celda) if celda is not None else ""
                if texto.strip() and normalizar_codigo(texto).startswith(("T", "TM", "PG")):
                    codigo = texto
                    break
            if not codigo:
                continue
            datos = [convertir_valor_texto(c) if c is not None else "" for c in fila]
            titulo = max(datos[1:5], key=len, default="")
            registros[normalizar_codigo(codigo)] = {
                "codigo": codigo.strip(),
                "titulo": titulo,
            }

    return registros


def main():
    historico = leer_listado_historico()
    print(f"Listado histórico (Ange.xlsx): {len(historico)} códigos")

    candidatos = [
        BASE / "2026-12-01_B" / "ListadoTesistas.xlsx",
    ]

    # Cualquier otro Excel dentro de las carpetas de fotos.
    for extra in sorted(BASE.glob("2026-12-01_*/*.xls*")):
        if extra not in candidatos:
            candidatos.append(extra)
    candidatos = [c for c in candidatos if c.exists()]

    if not candidatos:
        print("No se encontraron Excel dentro de las carpetas de fotos.")
        return

    for ruta in candidatos:
        nuevo = imprimir_hoja(ruta)
        print("-" * 78)
        print(f"  CÓDIGOS LEÍDOS: {len(nuevo)}")
        print(f"  RANGO: {sorted(nuevo)[:3]} ... {sorted(nuevo)[-3:]}")
        coinciden = [c for c in nuevo if c in historico]
        print(f"  QUE YA ESTÁN EN EL HISTÓRICO: {len(coinciden)}")
        print("=" * 78)


if __name__ == "__main__":
    main()
