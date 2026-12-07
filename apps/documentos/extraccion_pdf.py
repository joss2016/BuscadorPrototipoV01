
"""
MÓDULO: extraccion_pdf.py

PROPÓSITO:
Extraer el contenido textual de documentos PDF previamente validados.

FUNCIONALIDADES:
1. Validar el documento antes de extraer su contenido.
2. Abrir el documento PDF mediante PyMuPDF.
3. Extraer el texto de cada página individualmente.
4. Conservar la separación y numeración de las páginas.
5. Identificar páginas que no contienen texto extraíble.
6. Generar un resultado estructurado para los módulos posteriores.

DEPENDENCIAS:
- pathlib
- argparse
- PyMuPDF (fitz)
- apps.documentos.validacion_pdf

IMPORTANTE:
Este módulo no realiza OCR. Por tanto, los documentos escaneados
como imágenes pueden no producir texto extraíble.
"""

from pathlib import Path
import argparse
import pymupdf  #import fitz 



from apps.documentos.validacion_pdf import validar_pdf


def crear_resultado_inicial(ruta_pdf):
    """
    Construye la estructura inicial del resultado de extracción.

    ENTRADA:
        ruta_pdf: ubicación del archivo PDF.

    SALIDA:
        Diccionario con los resultados inicializados.
    """

    return {
        "exito": False,
        "estado": "PENDIENTE",
        "nombre_archivo": Path(ruta_pdf).name,
        "ruta_archivo": str(ruta_pdf),
        "cantidad_paginas": 0,
        "cantidad_caracteres": 0,
        "paginas_extraidas": [],
        "paginas_sin_texto": [],
        "texto_completo": "",
        "observaciones": [],
        "errores": []
    }


def extraer_texto_pdf(ruta_pdf, resultado_validacion=None,
                      ordenar_texto=True):
    """
    Extrae el texto de un documento PDF página por página.

    ENTRADAS:
        ruta_pdf:
            Ruta del documento PDF.

        resultado_validacion:
            Resultado opcional obtenido mediante validar_pdf().
            Si no se proporciona, el módulo ejecuta la validación.

        ordenar_texto:
            True: solicita a PyMuPDF ordenar el texto según su
            posición en la página.
            False: conserva el orden interno de extracción de PyMuPDF.

    SALIDA:
        Diccionario con el texto extraído, separado por páginas,
        y los datos necesarios para comprobar el resultado.
    """

    resultado = crear_resultado_inicial(ruta_pdf)
    ruta = Path(ruta_pdf)

    # ---------------------------------------------------------
    # PASO 1. Comprobar que existe un resultado de validación.
    # ---------------------------------------------------------

    if resultado_validacion is None:

        resultado_validacion = validar_pdf(ruta)

    estado_validacion = resultado_validacion.get("estado")

    # Solo se permite continuar si el PDF pudo abrirse.
    if estado_validacion not in ("VALIDADO", "ADVERTENCIA"):

        resultado["estado"] = "ERROR"

        resultado["errores"].append(
            "El documento no superó la validación técnica. "
            "Estado recibido: " + str(estado_validacion)
        )

        return resultado

    # ---------------------------------------------------------
    # PASO 2. Comprobar nuevamente la existencia del archivo.
    # ---------------------------------------------------------

    if not ruta.exists() or not ruta.is_file():

        resultado["estado"] = "ERROR"

        resultado["errores"].append(
            "No se encontró el archivo PDF indicado."
        )

        return resultado

    documento = None

    try:

        # -----------------------------------------------------
        # PASO 3. Abrir el documento PDF.
        # -----------------------------------------------------

        documento = pymupdf.open(ruta) #documento = fitz.open(ruta)

        # Comprobar si el documento necesita contraseña.
        if documento.needs_pass:

            resultado["estado"] = "PROTEGIDO"

            resultado["errores"].append(
                "El documento PDF está protegido con contraseña."
            )

            return resultado

        resultado["cantidad_paginas"] = documento.page_count

        textos_paginas = []

        # -----------------------------------------------------
        # PASO 4. Recorrer todas las páginas del documento.
        # -----------------------------------------------------

        for numero_pagina, pagina in enumerate(documento, start=1):

            try:

                # Extraer el texto de la página.
                texto = pagina.get_text(
                    "text",
                    sort=ordenar_texto
                )

                # Eliminar espacios innecesarios al inicio y final.
                texto = texto.strip()

                # Guardar la información individual de la página.
                informacion_pagina = {
                    "numero_pagina": numero_pagina,
                    "texto": texto,
                    "cantidad_caracteres": len(texto),
                    "contiene_texto": bool(texto)
                }

                resultado["paginas_extraidas"].append(
                    informacion_pagina
                )

                # Conservar el texto para construir el documento completo.
                if texto:

                    textos_paginas.append(
                        f"--- PÁGINA {numero_pagina} ---\n{texto}"
                    )

                else:

                    resultado["paginas_sin_texto"].append(
                        numero_pagina
                    )

                    resultado["observaciones"].append(
                        f"La página {numero_pagina} no contiene "
                        "texto extraíble."
                    )

            except Exception as error_pagina:

                # Registrar el problema sin detener la extracción
                # de las demás páginas.
                resultado["errores"].append(
                    f"Error al extraer la página {numero_pagina}: "
                    f"{error_pagina}"
                )

        # -----------------------------------------------------
        # PASO 5. Construir el texto completo.
        # -----------------------------------------------------

        resultado["texto_completo"] = "\n\n".join(
            textos_paginas
        )

        resultado["cantidad_caracteres"] = len(
            resultado["texto_completo"]
        )

        # -----------------------------------------------------
        # PASO 6. Determinar el estado de la extracción.
        # -----------------------------------------------------

        if resultado["cantidad_caracteres"] == 0:

            resultado["estado"] = "ADVERTENCIA"

            resultado["observaciones"].append(
                "No se obtuvo texto del documento. "
                "Podría tratarse de un PDF escaneado que "
                "requiere reconocimiento OCR."
            )

        elif (
            resultado["paginas_sin_texto"]
            or resultado["errores"]
            or estado_validacion == "ADVERTENCIA"
        ):

            resultado["estado"] = "ADVERTENCIA"

            resultado["exito"] = True

        else:

            resultado["estado"] = "EXTRAIDO"

            resultado["exito"] = True

    except Exception as error:

        resultado["estado"] = "ERROR"

        resultado["errores"].append(
            f"No fue posible extraer el contenido del PDF: {error}"
        )

    finally:

        # -----------------------------------------------------
        # PASO 7. Cerrar el documento para liberar recursos.
        # -----------------------------------------------------

        if documento is not None:

            documento.close()

    return resultado


def ejecutar_prueba(ruta_pdf):
    """
    Ejecuta una extracción y presenta un resumen en consola.

    ENTRADA:
        ruta_pdf: ruta del documento PDF.

    SALIDA:
        Imprime el resultado general de la extracción.
    """

    resultado = extraer_texto_pdf(ruta_pdf)

    print("\n========================================")
    print(" RESULTADO DE EXTRACCIÓN DE DOCUMENTO PDF")
    print("========================================")

    print(f"Archivo: {resultado['nombre_archivo']}")
    print(f"Estado: {resultado['estado']}")
    print(f"Extracción exitosa: {resultado['exito']}")

    print(
        f"Cantidad de páginas: "
        f"{resultado['cantidad_paginas']}"
    )

    print(
        f"Caracteres extraídos: "
        f"{resultado['cantidad_caracteres']}"
    )

    print(
        f"Páginas sin texto: "
        f"{resultado['paginas_sin_texto']}"
    )

    print("\nObservaciones:")

    if resultado["observaciones"]:

        for observacion in resultado["observaciones"]:

            print(f"- {observacion}")

    else:

        print("- Ninguna")

    print("\nErrores:")

    if resultado["errores"]:

        for error in resultado["errores"]:

            print(f"- {error}")

    else:

        print("- Ninguno")

    print("\n========================================")

    return resultado


# -------------------------------------------------------------
# EJECUCIÓN DIRECTA DESDE LA TERMINAL.
# -------------------------------------------------------------

if __name__ == "__main__":

    analizador = argparse.ArgumentParser(
        description="Extrae texto de documentos PDF."
    )

    analizador.add_argument(
        "ruta_pdf",
        help="Ruta del documento PDF que se desea procesar."
    )

    argumentos = analizador.parse_args()

    ejecutar_prueba(argumentos.ruta_pdf)
