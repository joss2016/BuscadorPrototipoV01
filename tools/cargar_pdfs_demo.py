"""
Carga los tres PDFs de prueba en el repositorio mediante la aplicación web.

Se ejecuta una sola vez para dejar un repositorio con contenido con el
que probar las búsquedas y la interfaz.

Uso:
    .venv\\Scripts\\python.exe tools\\cargar_pdfs_demo.py
"""

import io
import sys
from pathlib import Path

RUTA_PROYECTO = Path(__file__).resolve().parents[1]

if str(RUTA_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RUTA_PROYECTO))

from apps.db import conexion_bd
from apps.web.app import crear_aplicacion


RUTA_PDFS = RUTA_PROYECTO / "storage" / "pdfs_de_prueba"

ARCHIVOS = [
    "prueba_tesis_pregrado.pdf",
    "prueba_tesis_postgrado.pdf",
    "prueba_proyecto_grado.pdf",
]


def ya_existe(nombre):
    """Comprueba si un archivo ya está cargado."""

    with conexion_bd() as conexion:
        with conexion.cursor() as cursor:
            cursor.execute(
                "SELECT COUNT(*) FROM documentos WHERE nombre_archivo_original = %s",
                (nombre,),
            )
            return cursor.fetchone()[0] > 0


def cargar(cliente, nombre_archivo):
    """
    Carga un PDF: precarga el formulario y luego lo guarda.

    ENTRADA:
        cliente: cliente de pruebas de Flask.
        nombre_archivo: nombre del PDF en storage/pdfs_de_prueba.

    SALIDA:
        True si se guardó.
    """

    ruta = RUTA_PDFS / nombre_archivo

    with open(ruta, "rb") as archivo:
        respuesta = cliente.post(
            "/documentos/precargar",
            data={"archivo_pdf": (io.BytesIO(archivo.read()), ruta.name)},
            content_type="multipart/form-data",
        )

    if respuesta.status_code != 200:
        print(f"  [ERROR] precarga: {respuesta.status_code}")
        return False

    html = respuesta.get_data(as_text=True)

    # Se recuperan los campos precargados del propio HTML del formulario.
    import re

    def valor_de(campo):
        patron = rf'name="{campo}"[^>]*value="([^"]*)"'
        coincidencia = re.search(patron, html)
        return coincidencia.group(1) if coincidencia else ""

    def valor_textarea(campo):
        patron = rf'name="{campo}"[^>]*>(.*?)</textarea>'
        coincidencia = re.search(patron, html, re.DOTALL)
        return coincidencia.group(1).strip() if coincidencia else ""

    def valor_select(campo):
        """Recupera la opción seleccionada de un <select>. """
        patron = (
            r'name="' + campo
            + r'"[^>]*>.*?<option value="([^"]+)"\s*selected'
        )
        coincidencia = re.search(patron, html, re.DOTALL)
        return coincidencia.group(1) if coincidencia else ""

    datos = {
        "titulo_original": valor_de("titulo_original"),
        "tipo_trabajo_original": valor_de("tipo_trabajo_original"),
        "nivel_academico": valor_select("nivel_academico"),
        "programa_postgrado_original": valor_de("programa_postgrado_original"),
        "programa_version_original": valor_de("programa_version_original"),
        "programa_gestion_original": valor_de("programa_gestion_original"),
        "programa_paralelo_original": valor_de("programa_paralelo_original"),
        "autor_original": valor_de("autor_original"),
        "autor_designacion": valor_de("autor_designacion"),
        "tutor_original": valor_de("tutor_original"),
        "tutor_designacion": valor_de("tutor_designacion"),
        "asesor_original": valor_de("asesor_original"),
        "asesor_designacion": valor_de("asesor_designacion"),
        "revisor_original": valor_de("revisor_original"),
        "revisor_designacion": valor_de("revisor_designacion"),
        "anio_publicacion": valor_de("anio_publicacion"),
        "resumen_original": valor_textarea("resumen_original"),
        "palabras_clave_original": valor_de("palabras_clave_original"),
        "abstract_original": valor_textarea("abstract_original"),
        "keywords_original": valor_de("keywords_original"),
        "objetivo_general_original": "",
        "hipotesis_original": "",
        "resultados_original": "",
        "conclusiones_original": "",
        "nombre_archivo_original": valor_de("nombre_archivo_original") or nombre_archivo,
        "ruta_archivo": valor_de("ruta_archivo"),
        "estado_registro": valor_select("estado_registro") or "PROCESADO",
        "finalidad_academica_original": valor_de("finalidad_academica_original"),
        "ubicacion_original": valor_de("ubicacion_original"),
        "observaciones_procesamiento": "",
    }

    respuesta = cliente.post("/documentos/guardar", data=datos)

    return respuesta.status_code == 302


if __name__ == "__main__":

    aplicacion = crear_aplicacion()
    aplicacion.config["TESTING"] = True
    cliente = aplicacion.test_client()

    cliente.post("/ingreso", data={"nombre_completo": "Investigador Demo"})

    print("=" * 70)
    print("CARGA DE PDFs DE DEMOSTRACIÓN")
    print("=" * 70)

    for nombre_archivo in ARCHIVOS:

        if ya_existe(nombre_archivo):
            print(f"\n[SKIP] {nombre_archivo}: ya está cargado")
            continue

        print(f"\n... {nombre_archivo}")

        if cargar(cliente, nombre_archivo):
            print(f"[OK] {nombre_archivo}")
        else:
            print(f"[ERROR] {nombre_archivo}")

    with conexion_bd() as conexion:
        with conexion.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) FROM documentos")
            total = cursor.fetchone()[0]

    print("\nDocumentos en el repositorio:", total)
    print("=" * 70)
