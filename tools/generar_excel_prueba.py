"""
Genera archivos Excel de prueba para el módulo de importación.

Crea:
    storage/excel_de_prueba/listado_biblioteca.xlsx
        Con cabeceras en distinto orden y con variantes de nombre
        (año, Título, CÓDIGO), para comprobar que el mapeo no depende
        del orden.

Contenido:
    - 3 trabajos nuevos.
    - 1 fila duplicada por código (T.1526, que ya existe si se cargó
      la demo).
    - 1 fila sin título (debe reportarse como error).

Uso:
    .venv\\Scripts\\python.exe tools\\generar_excel_prueba.py
"""

from pathlib import Path

from openpyxl import Workbook

RUTA_PROYECTO = Path(__file__).resolve().parents[1]
RUTA_SALIDA = RUTA_PROYECTO / "storage" / "excel_de_prueba"


def main():
    """Genera el archivo Excel de prueba."""

    RUTA_SALIDA.mkdir(parents=True, exist_ok=True)

    libro = Workbook()

    hoja = libro.active
    hoja.title = "Trabajos"

    # Cabeceras en un orden deliberadamente distinto y con variantes.
    hoja.append([
        "año",
        "Título",
        "CÓDIGO",
        "Autor",
        "Tutor",
        "Revisor",
        "Asesor",
        "Observación",
    ])

    filas = [
        # Trabajos nuevos.
        (
            2019,
            "Implementación de un sistema de control de inventarios para la "
            "empresa distribuidora Andina",
            "T.1526",
            "Roberto Carlos Quispe Mamani",
            "Lic. Silvia Condori Apaza",
            "Ing. Mario Herrera Vargas",
            "",
            "",
        ),
        (
            2021,
            "Análisis de seguridad informática en redes inalámbricas "
            "de la Facultad de Ciencias Puras y Naturales",
            "TM-2615",
            "Ana Belén Chura Soria",
            "M.Sc. Jorge Villarroel Paz",
            "",
            "Ing. Carla Mendoza Ríos",
            "",
        ),
        (
            2020,
            "Prototipo de aplicación móvil para el registro de asistencia "
            "de estudiantes universitarios",
            "PG.1316",
            "Luis Fernando Ticona Pari",
            "Lic. Roxana Bustillos Cruz",
            "",
            "",
            "",
        ),
        # Duplicado por código (ya registrado por la demo de PDFs).
        (
            2024,
            "Sistema de recuperación de información para repositorios académicos",
            "T.1526",
            "Juan Pérez López",
            "María López Fernández",
            "Carlos Fernández Rojas",
            "",
            "Duplicado intencional para la prueba",
        ),
        # Fila sin título.
        (
            2023,
            "",
            "T.9999",
            "Sin Título",
            "",
            "",
            "",
            "",
        ),
    ]

    for fila in filas:
        hoja.append(fila)

    # Anchos de columna para legibilidad.
    anchos = (8, 70, 12, 35, 35, 35, 35, 30)

    for indice, ancho in enumerate(anchos, start=1):
        hoja.column_dimensions[
            chr(64 + indice)
        ].width = ancho

    ruta = RUTA_SALIDA / "listado_biblioteca.xlsx"

    libro.save(ruta)

    print(f"[OK] Archivo generado: {ruta}")
    print(f"     Filas de datos: {len(filas)}")


if __name__ == "__main__":
    main()
