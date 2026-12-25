"""
Compara los listados grandes por CODIGO para medir solapamiento.

Uso:
    .venv\\Scripts\\python.exe tools\\comparar_listados.py
"""

import sys
from pathlib import Path

RUTA_PROYECTO = Path(__file__).resolve().parents[1]

if str(RUTA_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RUTA_PROYECTO))

from tools.contar_listados import filas_de, BASE


FUENTES = [
    ("alejandro.xls", "TesisProy"),
    ("Ange.xlsx", "TesisProy"),
    ("AvanceGisel.xlsx", "TesisProy"),
    ("rosario.xls", "INFT"),
]

PRIMER_CODIGO = {}
ULTIMO_CODIGO = {}


def normalizar_codigo(valor):
    return str(valor or "").strip().upper().replace("-", ".").replace(" ", "")


def cargar():
    conjuntos = {}
    for nombre, hoja in FUENTES:
        filas = filas_de(BASE / nombre, hoja)
        conjuntos[nombre] = {
            normalizar_codigo(f[0]) for f in filas[1:] if f and str(f[0] or "").strip()
        }
    return conjuntos


def main():
    conjuntos = cargar()

    for nombre, codigos in conjuntos.items():
        print(f"{nombre:24s} codigos unicos = {len(codigos)}")

    todos = set()
    for codigos in conjuntos.values():
        todos |= codigos

    print(f"\nUNION de codigos en los 4 listados = {len(todos)}")

    # Detecta codigos que aparecen en TODOS los listados
    comunes = set.intersection(*conjuntos.values())
    print(f"Codigos presentes en los 4 listados = {len(comunes)}")

    # Diferencia entre rosario y alejandro (el primero como base)
    base = conjuntos["alejandro.xls"]
    for nombre, codigos in conjuntos.items():
        if nombre == "alejandro.xls":
            continue
        print(
            f"  alejandro vs {nombre:24s}: solo en alejandro={len(base - codigos):5d} "
            f"solo en {nombre.split('.')[0]}={len(codigos - base):5d}"
        )

    # Rango de anos por libro
    for nombre, hoja in FUENTES:
        filas = filas_de(BASE / nombre, hoja)
        anios = []
        for f in filas[1:]:
            if len(f) > 7:
                try:
                    anio = int(str(f[7]).strip())
                    if 1900 < anio < 2030:
                        anios.append(anio)
                except (ValueError, TypeError):
                    pass
        if anios:
            print(f"{nombre:24s} anos {min(anios)}..{max(anios)}  n_con_anio={len(anios)}")


if __name__ == "__main__":
    main()
