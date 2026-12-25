"""
Mide la calidad de los listados para el prototipo (solo lectura).

Uso:
    .venv\\Scripts\\python.exe tools\\calidad_listados.py
"""

import sys
import unicodedata
from collections import Counter
from pathlib import Path

RUTA_PROYECTO = Path(__file__).resolve().parents[1]

if str(RUTA_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RUTA_PROYECTO))

from tools.contar_listados import filas_de, BASE


def sin_tildes(texto):
    t = unicodedata.normalize("NFKD", str(texto or ""))
    return "".join(c for c in t if not unicodedata.combining(c))


def longitud_resumen(filas):
    largos = [len(str(f[12] or "").strip()) for f in filas[1:]]
    largos.sort()
    n = len(largos)
    return {
        "vacios": sum(1 for x in largos if x == 0),
        "mediana": largos[n // 2],
        "p90": largos[int(n * 0.9)],
        "max": largos[-1],
    }


def main():
    for nombre, hoja in [
        ("alejandro.xls", "TesisProy"),
        ("TF_070515-2.xls", None),
        ("Listado Tesis.xls", None),
        ("TSIS INF-2022.xlsx", None),
    ]:
        ruta = BASE / nombre
        if not ruta.exists():
            continue

        if hoja is None:
            from tools.contar_listados import hojas_de

            hoja = hojas_de(ruta)[0]

        filas = filas_de(ruta, hoja)
        datos = filas[1:]
        print("=" * 78)
        print(f"{nombre} :: {hoja}  filas={len(datos)}")

        cab = [sin_tildes(c).upper() for c in filas[0]]
        print(f"  CABECERA: {cab}")

        # resumen
        idx_resumen = next(
            (i for i, c in enumerate(cab) if "RESUMEN" in c or "CONTENIDO" in c),
            None,
        )
        if idx_resumen is not None:
            largos = sorted(len(str(f[idx_resumen] or "").strip()) for f in datos)
            n = len(largos)
            print(
                f"  RESUMEN col[{idx_resumen}] vacios={sum(1 for x in largos if x==0)} "
                f"mediana={largos[n//2]} p90={largos[int(n*0.9)]} max={largos[-1]}"
            )
            print(f"  EJEMPLO resumen: {str(datos[0][idx_resumen])[:220]!r}")

        # descriptores / palabras clave
        idx_desc = [
            i for i, c in enumerate(cab) if "DESCRIPTOR" in c or "PALABRA" in c or "KEYWORD" in c
        ]
        if idx_desc:
            con = sum(
                1
                for f in datos
                if any(str(f[i] or "").strip() for i in idx_desc if i < len(f))
            )
            print(f"  DESCRIPTORES cols={idx_desc} filas_con_alguno={con}/{len(datos)}")
            print(f"  EJEMPLO: {[str(datos[0][i]) for i in idx_desc if i < len(datos[0])]}")

        # lugar
        idx_lugar = next((i for i, c in enumerate(cab) if c in ("LUGAR",)), None)
        if idx_lugar is not None:
            c = Counter(str(f[idx_lugar] or "").strip() for f in datos)
            print(f"  LUGAR top: {c.most_common(4)}")

        # tipo de pagina tipografica
        idx_tipo = next((i for i, c in enumerate(cab) if c in ("T/PG", "TIPO")), None)
        if idx_tipo is not None:
            c = Counter(str(f[idx_tipo] or "").strip() for f in datos)
            print(f"  T/PG: {c.most_common(6)}")

        # metodologia
        idx_met = next((i for i, c in enumerate(cab) if "METODOLOG" in c), None)
        if idx_met is not None:
            c = Counter(str(f[idx_met] or "").strip() for f in datos)
            print(f"  METODOLOGIA: {c.most_common(6)}")


if __name__ == "__main__":
    main()
