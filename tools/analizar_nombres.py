"""
Analiza la VARIABILIDAD REAL de los nombres en los listados.

Responde preguntas clave antes de diseñar el parser:
    - ¿Qué separadores aparecen en las celdas de personas?
    - ¿Cuántas celdas tienen varios autores?
    - ¿Qué prefijos académicos aparecen (Lic., Ing., Dr., M.Sc.)?
    - ¿Qué comodines aparecen ("Sin Revisor", "-", "P", vacío)?
    - ¿Cuántos nombres únicos hay por rol?
    - ¿El formato es siempre "Apellidos, Nombres"?
"""

import re
import sys
from collections import Counter
from pathlib import Path

RUTA_PROYECTO = Path(__file__).resolve().parents[1]

if str(RUTA_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RUTA_PROYECTO))

from openpyxl import load_workbook

RUTA_LISTADOS = RUTA_PROYECTO / "doc_tesis" / "ListadosTesis"


def leer_columna(ruta, hoja_nombre, columna, desde_fila=2):
    """Lee todos los valores de una columna."""

    libro = load_workbook(ruta, read_only=True, data_only=True)

    hoja = libro[hoja_nombre]

    valores = []

    for fila in hoja.iter_rows(min_row=desde_fila, values_only=True):
        if columna < len(fila):
            valor = fila[columna]
            if valor is not None and str(valor).strip():
                valores.append(str(valor).strip())

    libro.close()

    return valores


def analizar_columna(nombre, valores):
    """Analiza una columna de personas."""

    print(f"\n{'-' * 78}")
    print(f"COLUMNA: {nombre}  ({len(valores)} celdas con contenido)")
    print(f"{'-' * 78}")

    separadores = Counter()

    for valor in valores:
        if ";" in valor:
            separadores["punto y coma"] += 1
        if "&" in valor:
            separadores["ampersand"] += 1
        if " y " in valor.lower():
            separadores["' y '"] += 1
        if "," in valor:
            separadores["coma"] += 1

    print(f"  Separadores: {dict(separadores)}")

    # Celdas con varios nombres.
    multiples = [
        valor for valor in valores
        if ";" in valor or "&" in valor
    ]

    print(f"  Celdas con varios nombres (; o &): {len(multiples)}")

    for valor in multiples[:6]:
        print(f"    {valor!r}")

    # Prefijos académicos.
    prefijos = Counter()

    for valor in valores:
        coincidencia = re.match(
            r"^(Lic\.?|Ing\.?|Dr\.?|Dra\.?|M\.?Sc\.?|Ph\.?D\.?|Mag\.?|Umsa\.?|Univ\.?)\b",
            valor.strip(),
            re.IGNORECASE,
        )
        if coincidencia:
            prefijos[coincidencia.group(1)] += 1

    print(f"  Prefijos académicos: {dict(prefijos)}")

    # Comodines y valores vacíos de significado.
    comodines = Counter()

    for valor in valores:
        limpio = valor.strip().lower()
        if limpio in (
            "sin revisor", "sin tutor", "sin asesor", "-", "p", "--",
            "sin", "ninguno", "n/a", "no", "sin datos",
        ):
            comodines[valor.strip()] += 1

    print(f"  Comodines: {dict(comodines)}")

    # Formato "Apellidos, Nombres".
    con_coma = sum(1 for valor in valores if "," in valor)
    sin_coma = len(valores) - con_coma

    print(f"  Con coma (Apellidos, Nombres): {con_coma}")
    print(f"  Sin coma: {sin_coma}")

    if sin_coma:
        ejemplos = [valor for valor in valores if "," not in valor][:5]
        for ejemplo in ejemplos:
            print(f"    sin coma: {ejemplo!r}")

    # Nombres abreviados (iniciales).
    abreviados = [
        valor for valor in valores
        if re.search(r"\b[A-Z]\.", valor)
    ]

    print(f"  Nombres con iniciales abreviadas: {len(abreviados)}")
    for valor in abreviados[:5]:
        print(f"    {valor!r}")

    # Nombres únicos.
    print(f"  Nombres únicos (literal): {len(set(valores))}")


if __name__ == "__main__":

    ruta = RUTA_LISTADOS / "Ange.xlsx"

    print("=" * 78)
    print("ANÁLISIS DE VARIABILIDAD DE NOMBRES")
    print(f"Fuente: {ruta.name}")
    print("=" * 78)

    for indice, nombre in ((2, "AUTOR"), (3, "TUTOR"), (4, "REVISOR")):

        valores = leer_columna(ruta, "TesisProy", indice)

        analizar_columna(nombre, valores)
