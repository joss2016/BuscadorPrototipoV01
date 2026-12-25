"""
Segundo diagnóstico: rango de códigos por hoja y columnas completas.

Para cada libro informa:
    - El código (primera columna) de la primera y última fila con datos.
    - Las columnas de la cabecera completas (para ver DESCRIPTOR 2, etc.).
    - Una fila completa aleatoria del medio.
"""

import sys
from pathlib import Path

RUTA_PROYECTO = Path(__file__).resolve().parents[1]
CARPETA = RUTA_PROYECTO / "doc_tesis" / "ListadosTesis"

sys.path.insert(0, str(RUTA_PROYECTO))

from tools.diagnostico_listados import abrir_libro


def resumen(ruta):
    print("=" * 78)
    print(f"ARCHIVO: {ruta.name}")
    print("=" * 78)

    hojas = abrir_libro(ruta)

    for nombre, filas in hojas:

        con_datos = [f for f in filas if any(str(c).strip() for c in f)]

        if not con_datos:
            print(f"  HOJA '{nombre}': vacía")
            continue

        cabecera = filas[0] if filas else []
        primera = con_datos[0]
        ultima = con_datos[-1]

        print(f"\n  HOJA '{nombre}' ({len(con_datos)} filas)")
        print(f"    CABECERA ({len(cabecera)}): {cabecera}")
        print(f"    PRIMERA: {primera[0] if primera else ''}")
        print(f"    ULTIMA : {ultima[0] if ultima else ''}")

        medio = con_datos[len(con_datos) // 2]
        print(f"    FILA MEDIA (completa):")

        for indice, valor in enumerate(medio):
            if str(valor).strip():
                print(f"        [{indice}] {str(valor)[:90]}")


def main():
    archivos = sorted(
        p for p in CARPETA.iterdir()
        if p.suffix.lower() in (".xls", ".xlsx")
    )

    for ruta in archivos:
        resumen(ruta)
        print()


if __name__ == "__main__":
    main()
