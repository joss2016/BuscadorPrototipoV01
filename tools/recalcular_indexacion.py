"""
Recalcula texto_busqueda_combinado y normaliza los datos de los documentos
ya cargados por cargar_pdfs_demo.py.

Útil cuando se corrige la lógica de normalización o del texto combinado:
no hace falta borrar y volver a cargar los documentos.

Uso:
    .venv\\Scripts\\python.exe tools/recalcular_indexacion.py
"""

import sys
from pathlib import Path

RUTA_PROYECTO = Path(__file__).resolve().parents[1]

if str(RUTA_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RUTA_PROYECTO))

from apps.db import conexion_bd
from apps.documentos.repositorio_documentos import (
    _calcular_campos_derivados,
    guardar_documento,
    obtener_documento_para_edicion,
)


def main():
    """Recalcula la indexación de todos los documentos."""

    with conexion_bd() as conexion:
        with conexion.cursor() as cursor:
            cursor.execute("SELECT id_documento FROM documentos ORDER BY id_documento")
            identificadores = [fila[0] for fila in cursor.fetchall()]

    print(f"Documentos a recalcular: {len(identificadores)}")

    for id_documento in identificadores:

        datos = obtener_documento_para_edicion(id_documento)

        # Se vuelve a guardar el documento con los mismos datos: el
        # repositorio recalcula normalizados, personas y texto combinado.
        _, errores = guardar_documento(datos, id_documento=id_documento)

        if errores:
            print(f"  [ERROR] {id_documento}: {errores}")
            continue

        derivados = _calcular_campos_derivados(datos)

        print(
            f"  [OK] {id_documento}: "
            f"nivel={datos.get('nivel_academico')!r}, "
            f"texto={len(derivados.get('texto_busqueda_combinado') or '')} caracteres"
        )


if __name__ == "__main__":
    main()
