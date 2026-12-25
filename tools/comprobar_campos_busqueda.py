"""Comprueba si el AÑO se indexa y se puede buscar."""

import re
import sys
from pathlib import Path

RUTA_PROYECTO = Path(__file__).resolve().parents[1]

if str(RUTA_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RUTA_PROYECTO))

from apps.busqueda.comparador import ejecutar_busqueda_comparativa
from apps.documentos.repositorio_documentos import obtener_documentos_para_busqueda

documentos = obtener_documentos_para_busqueda()

print(f"Documentos indexados: {len(documentos)}\n")

print("¿El año aparece en el texto indexado?")
for documento in documentos[:5]:
    anios_en_texto = re.findall(r"\b(?:19|20)\d{2}\b", documento["texto"])
    print(
        f"  d{documento['id_documento']}  anio={documento['anio']}  "
        f"años en texto={anios_en_texto}  len={len(documento['texto'])}"
    )

print("\nBúsqueda del año '2023':")
ejecucion = ejecutar_busqueda_comparativa("2023", limite=5, documentos=documentos)
for metodo in ("BOOLEANO", "TFIDF", "BM25"):
    print(f"  {metodo}: {len(ejecucion['resultados'][metodo])} resultados")

print("\nBúsqueda de palabras clave ('redes neuronales'):")
ejecucion = ejecutar_busqueda_comparativa(
    "redes neuronales", limite=5, documentos=documentos
)
for metodo in ("BOOLEANO", "TFIDF", "BM25"):
    print(f"  {metodo}: {len(ejecucion['resultados'][metodo])} resultados")
