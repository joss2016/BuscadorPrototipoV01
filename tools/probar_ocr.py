"""
Prueba del OCR nativo de Windows (winocr) sobre una imagen del listado.

OBJETIVO:
    Medir la calidad del OCR antes de decidir si sirve para extraer los
    datos de las fotos de WhatsApp.

    Se extrae el texto CON COORDENADAS, porque para reconstruir la tabla
    es imprescindible saber qué palabras están en la misma fila y en qué
    columna.

USO:
    .venv\\Scripts\\python.exe tools\\probar_ocr.py [ruta_imagen]
"""

import asyncio
import sys
from pathlib import Path

RUTA_PROYECTO = Path(__file__).resolve().parents[1]

RUTA_POR_DEFECTO = (
    RUTA_PROYECTO
    / "doc_tesis"
    / "ListadosTesis"
    / "2026-12-01_B"
    / "WhatsApp Image 2026-12-01 at 16.50.15.jpeg"
)


async def ejecutar_ocr(ruta):
    """Ejecuta el OCR de Windows y devuelve las líneas con coordenadas."""

    from winocr import recognize_cv2

    import cv2

    imagen = cv2.imread(str(ruta))

    print(f"  Imagen: {imagen.shape[1]} x {imagen.shape[0]} px")

    resultado = await recognize_cv2(imagen, "es")

    return resultado


async def main(ruta):
    """Muestra el texto reconocido y su estructura por líneas."""

    print("=" * 78)
    print("PRUEBA DE OCR NATIVO DE WINDOWS")
    print(f"Archivo: {Path(ruta).name}")
    print("=" * 78)

    resultado = await ejecutar_ocr(ruta)

    print(f"\n  Idioma detectado: {getattr(resultado, 'text_angle', 'n/d')}")
    print(f"  Líneas reconocidas: {len(resultado.lines)}")

    print("\n" + "-" * 78)
    print("TEXTO POR LÍNEA CON COORDENADAS (x0, y0, x1, y1)")
    print("-" * 78)

    for linea in resultado.lines[:40]:

        texto = linea.text

        # Bounding box de la línea (winrt usa métodos get_*).
        rect = linea.words[0].bounding_rect

        print(
            f"  y={int(rect.y):5}  x={int(rect.x):5}  "
            f"{texto}"
        )

    print("\n" + "-" * 78)
    print("PALABRAS CON COORDENADAS (primeras 60)")
    print("-" * 78)

    for palabra in resultado.words[:60]:
        rect = palabra.bounding_rect
        print(
            f"  y={int(rect.y):5} x={int(rect.x):5}  {palabra.text!r}"
        )

    print("\n" + "=" * 78)
    print("TEXTO COMPLETO")
    print("=" * 78)
    print(resultado.text)


if __name__ == "__main__":

    ruta = Path(sys.argv[1]) if len(sys.argv) > 1 else RUTA_POR_DEFECTO

    asyncio.run(main(ruta))
