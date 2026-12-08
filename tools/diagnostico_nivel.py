"""Diagnóstico: qué nivel académico se precarga y por qué queda NULL."""

import io
import re
import sys
from pathlib import Path

RUTA_PROYECTO = Path(__file__).resolve().parents[1]

if str(RUTA_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RUTA_PROYECTO))

from apps.web.app import crear_aplicacion

aplicacion = crear_aplicacion()
aplicacion.config["TESTING"] = True
cliente = aplicacion.test_client()
cliente.post("/ingreso", data={"nombre_completo": "Diagnostico"})

ruta = RUTA_PROYECTO / "storage" / "pdfs_de_prueba" / "prueba_tesis_pregrado.pdf"

with open(ruta, "rb") as archivo:
    respuesta = cliente.post(
        "/documentos/precargar",
        data={"archivo_pdf": (io.BytesIO(archivo.read()), ruta.name)},
        content_type="multipart/form-data",
    )

html = respuesta.get_data(as_text=True)

inicio = html.find('id="nivel_academico"')

print("--- FRAGMENTO DEL SELECT ---")
print(html[inicio: inicio + 500])

print("\n--- VALORES PRECARGADOS (regex del demo) ---")

for campo in ("nivel_academico", "anio_publicacion", "titulo_original"):
    patron = r'name="' + campo + r'"[^>]*value="([^"]*)"'
    coincidencia = re.search(patron, html)
    print(f"{campo}: {coincidencia.group(1) if coincidencia else 'NO ENCONTRADO'}")
