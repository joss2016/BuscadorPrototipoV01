"""Diagnóstico: por qué el año no entra al texto combinado."""

import sys
from pathlib import Path

RUTA_PROYECTO = Path(__file__).resolve().parents[1]

if str(RUTA_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RUTA_PROYECTO))

from apps.busqueda.preprocesamiento import (
    construir_texto_busqueda_combinado,
    normalizar_texto,
)

print("=== 1. PRUEBA AISLADA ===")

resultado = construir_texto_busqueda_combinado({
    "titulo_normalizado": "sistema de prueba",
    "anio_publicacion": 2024,
})

print(f"  construir_texto_busqueda_combinado(anio=2024) -> {resultado!r}")
print(f"  ¿contiene 2024?: {'2024' in resultado}")

print("\n=== 2. CON AÑO COMO TEXTO ===")

resultado = construir_texto_busqueda_combinado({
    "titulo_normalizado": "sistema de prueba",
    "anio_publicacion": "2024",
})

print(f"  anio='2024' -> {resultado!r}")
print(f"  ¿contiene 2024?: {'2024' in resultado}")

print("\n=== 3. normalizar_texto DE UN ENTERO ===")

print(f"  normalizar_texto(2024) -> {normalizar_texto(2024)!r}")

print("\n=== 4. HAY UN DOCUMENTO SIN AÑO EN EL TEXTO ===")

from apps.db import conexion_bd

with conexion_bd() as conexion:
    with conexion.cursor() as cursor:
        cursor.execute(
            """
            SELECT id_documento, anio_publicacion,
                   texto_busqueda_combinado
            FROM documentos
            WHERE id_documento = 12
            """
        )
        fila = cursor.fetchone()

print(f"  d12 anio={fila[1]}")
print(f"  texto (primeros 200): {fila[2][:200]!r}")
print(f"  ¿2024 en el texto?: {'2024' in (fila[2] or '')}")

print("\n=== 5. CÓMO SE GUARDA _calcular_campos_derivados ===")

from apps.documentos.repositorio_documentos import _calcular_campos_derivados

derivados = _calcular_campos_derivados({
    "titulo_original": "Sistema de prueba",
    "anio_publicacion": "2024",
    "autor_original": "Juan Perez",
})

print(f"  claves de derivados: {sorted(derivados.keys())}")
print(f"  ¿hay anio en derivados?: {'anio_publicacion' in derivados}")
print(f"  texto: {derivados.get('texto_busqueda_combinado')!r}")
