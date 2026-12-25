"""
Tercer diagnóstico: analiza los separadores y variantes de nombres.

Responde a las preguntas del cliente:
    - ¿Cuántos campos traen ';', '&', ' y ', '/' como separador?
    - ¿Cuántos traen coma invertida (Apellido, Nombre)?
    - ¿Cuántos autores por trabajo hay realmente?
    - ¿Hay campos con 'Sin Revisor', 'P', vacíos, etc.?
"""

import re
import sys
from collections import Counter
from pathlib import Path

RUTA_PROYECTO = Path(__file__).resolve().parents[1]
CARPETA = RUTA_PROYECTO / "doc_tesis" / "ListadosTesis"

sys.path.insert(0, str(RUTA_PROYECTO))

from tools.diagnostico_listados import abrir_libro

CAMPOS_PERSONA = ("AUTOR", "TUTOR", "REVISOR", "ASESOR", "Asesor")

RUIDO = {
    "", "-", "p", "sin revisor", "sin asesor", "sin tutor", "ninguno",
    "no", "n/a", "na", "x", "xxx",
}

PATRON_SEPARADORES = [
    (";", re.compile(r";")),
    ("&", re.compile(r"&")),
    (" y ", re.compile(r"\s+y\s+", re.IGNORECASE)),
    ("/", re.compile(r"/")),
    (" + ", re.compile(r"\s\+\s")),
]


def analizar(ruta):
    print("=" * 78)
    print(f"ARCHIVO: {ruta.name}")
    print("=" * 78)

    hojas = abrir_libro(ruta)

    for nombre, filas in hojas:

        if not filas:
            continue

        cabecera = [str(c).strip().upper() for c in filas[0]]

        indices = {
            campo: cabecera.index(campo)
            for campo in CAMPOS_PERSONA
            if campo in cabecera
        }

        if not indices:
            print(f"  HOJA '{nombre}': sin columnas de personas.")
            continue

        print(f"\n  HOJA '{nombre}' -> columnas: {indices}")

        for campo, indice in indices.items():

            valores = []

            for fila in filas[1:]:
                if indice < len(fila):
                    valores.append(str(fila[indice]).strip())

            no_vacios = [v for v in valores if v.lower() not in RUIDO]

            print(f"\n    CAMPO {campo}:")
            print(f"      celdas totales ........ {len(valores)}")
            print(f"      celdas con valor ...... {len(no_vacios)}")
            print(f"      celdas vacías/ruido ... {len(valores) - len(no_vacios)}")

            for etiqueta, patron in PATRON_SEPARADORES:
                n = sum(1 for v in no_vacios if patron.search(v))
                if n:
                    print(f"      con separador '{etiqueta}' ... {n}")

            con_coma = sum(1 for v in no_vacios if "," in v)
            print(f"      con coma (Apellido, Nombre) ... {con_coma}")

            # Distribución de cantidad de personas por celda
            conteo = Counter()

            for v in no_vacios:
                partes = re.split(r"\s*[;&]\s*|\s+y\s+", v, flags=re.IGNORECASE)
                partes = [p for p in partes if p.strip()]
                conteo[len(partes)] += 1

            print(f"      personas por celda .... {dict(sorted(conteo.items()))}")

            # Ejemplos con más de un nombre
            ejemplos = [
                v for v in no_vacios
                if re.search(r"[;&]|\s+y\s+", v, re.IGNORECASE)
            ][:6]

            for ejemplo in ejemplos:
                print(f"        MULTI: {ejemplo}")

            # Ejemplos con abreviaturas
            abreviados = [
                v for v in no_vacios
                if re.search(r"\b[A-ZÁÉÍÓÚÑ]\.", v)
            ][:5]

            for ejemplo in abreviados:
                print(f"        ABREV: {ejemplo}")


def main():
    archivos = sorted(
        p for p in CARPETA.iterdir()
        if p.suffix.lower() in (".xls", ".xlsx")
    )

    for ruta in archivos:
        analizar(ruta)
        print()


if __name__ == "__main__":
    main()
