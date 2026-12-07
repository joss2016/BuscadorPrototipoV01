
"""
===============================================================================
PROYECTO: Prototipo de búsqueda de trabajos de grado
SISTEMA: Comparación de los métodos Booleano, TF-IDF y BM25
BASE DE DATOS: tesis_busquedav01

ARCHIVO: validacion_pdf.py
MÓDULO: Validación y lectura inicial de archivos PDF
VERSIÓN: 1.0
FECHA: 22/11/2026

DESCRIPCIÓN:
    Este módulo permite comprobar que los archivos PDF de los trabajos
    de grado puedan abrirse y que su contenido textual sea accesible.

    También permite detectar documentos que posiblemente sean imágenes
    escaneadas y que podrían necesitar OCR posteriormente.

FUNCIONES PRINCIPALES:

    1. validar_pdf():
       Verifica la existencia, apertura, integridad y legibilidad textual
       básica de un archivo PDF.

    2. ejecutar_prueba():
       Presenta un diagnóstico de un archivo PDF desde la consola.

INFORMACIÓN OBTENIDA:
    - Nombre del archivo.
    - Ruta del archivo.
    - Tamaño en bytes.
    - Cantidad de páginas.
    - Metadatos disponibles.
    - Texto extraído.
    - Cantidad de caracteres extraídos.
    - Páginas sin texto extraíble.
    - Advertencias y errores detectados.

DEPENDENCIAS:
    - Python
    - PyMuPDF (fitz)

IMPORTANTE:
    Este módulo NO modifica el PDF original.
    Este módulo NO registra información en PostgreSQL.
    Este módulo NO realiza OCR.
    Este módulo NO identifica automáticamente autores, títulos ni otros
    datos bibliográficos.

===============================================================================
"""


# =============================================================================
# 1. IMPORTAR LIBRERÍAS
# =============================================================================

"""
    pathlib:
        Permite trabajar con rutas y archivos.

    fitz:
        Es el módulo de PyMuPDF utilizado para abrir documentos PDF
        y extraer su contenido textual.
"""

from pathlib import Path

import pymupdf
#import fitz # antigua libreria que se actualizo a pymupdf



# =============================================================================
# 2. DEFINIR CONSTANTES
# =============================================================================

"""
    Se utiliza un mínimo orientativo de caracteres para detectar
    documentos que posiblemente sean escaneados.

    IMPORTANTE:
        Este valor no determina que un PDF esté dañado.

        Un documento con poco texto puede ser válido, pero requerir
        una revisión manual.
"""

CARACTERES_MINIMOS_TEXTO = 50


# =============================================================================
# 3. FUNCIÓN AUXILIAR: CREAR RESULTADO INICIAL
# =============================================================================

def crear_resultado_inicial(ruta_pdf):
    """
    Crea la estructura inicial del resultado de validación.

    ENTRADA:
        ruta_pdf:
            Ruta del archivo PDF que se desea analizar.

    SALIDA:
        Diccionario con los campos que posteriormente se completarán.

    EJEMPLO:
        resultado = crear_resultado_inicial("documento.pdf")
    """

    return {

        "valido": False,

        "estado": "ERROR",

        "nombre_archivo": Path(ruta_pdf).name,

        "ruta_archivo": str(ruta_pdf),

        "tamano_bytes": 0,

        "cantidad_paginas": 0,

        "cantidad_caracteres": 0,

        "paginas_sin_texto": [],

        "texto_extraido": "",

        "metadatos": {},

        "observaciones": [],

        "errores": []

    }


# =============================================================================
# 4. FUNCIÓN PRINCIPAL: VALIDAR PDF
# =============================================================================

def validar_pdf(
    ruta_pdf,
    minimo_caracteres=CARACTERES_MINIMOS_TEXTO
):
    """
    Verifica la integridad y legibilidad inicial de un archivo PDF.

    ENTRADAS:
        ruta_pdf:
            Ruta completa o relativa del archivo PDF.

        minimo_caracteres:
            Cantidad mínima orientativa de caracteres extraídos para
            considerar que el documento contiene texto suficiente.

            Valor predeterminado: 50.

    PROCESO:
        1. Comprueba que el archivo exista.
        2. Comprueba que sea un archivo PDF.
        3. Comprueba que tenga contenido.
        4. Intenta abrir el documento.
        5. Detecta si está protegido.
        6. Comprueba que tenga páginas.
        7. Extrae el texto de cada página.
        8. Detecta páginas sin texto extraíble.
        9. Genera un diagnóstico.

    SALIDA:
        Diccionario con el resultado de la validación.

        ESTADOS POSIBLES:

            VALIDADO:
                El PDF se abrió correctamente y contiene texto extraíble.

            ADVERTENCIA:
                El PDF se abrió, pero presenta alguna situación que
                requiere revisión, como ausencia de texto suficiente.

            PROTEGIDO:
                El PDF requiere contraseña para acceder a su contenido.

            ERROR:
                El archivo no existe, está vacío, no puede abrirse
                o presenta otro problema técnico.

    EJEMPLO:
        resultado = validar_pdf(
            r"C:\\Documentos\\trabajo_grado.pdf"
        )

        print(resultado["estado"])
        print(resultado["cantidad_paginas"])
    """

    # -------------------------------------------------------------------------
    # 4.1. Preparar la ruta y el resultado inicial
    # -------------------------------------------------------------------------

    ruta = Path(ruta_pdf)

    resultado = crear_resultado_inicial(ruta)


    # -------------------------------------------------------------------------
    # 4.2. Comprobar que el archivo exista
    # -------------------------------------------------------------------------

    if not ruta.exists():

        resultado["errores"].append(
            "El archivo indicado no existe."
        )

        return resultado


    # -------------------------------------------------------------------------
    # 4.3. Comprobar que sea un archivo y no una carpeta
    # -------------------------------------------------------------------------

    if not ruta.is_file():

        resultado["errores"].append(
            "La ruta indicada no corresponde a un archivo."
        )

        return resultado


    # -------------------------------------------------------------------------
    # 4.4. Comprobar la extensión
    # -------------------------------------------------------------------------

    if ruta.suffix.lower() != ".pdf":

        resultado["errores"].append(
            "El archivo no tiene extensión PDF."
        )

        return resultado


    # -------------------------------------------------------------------------
    # 4.5. Comprobar el tamaño del archivo
    # -------------------------------------------------------------------------

    resultado["tamano_bytes"] = ruta.stat().st_size

    if resultado["tamano_bytes"] == 0:

        resultado["errores"].append(
            "El archivo está vacío."
        )

        return resultado


    # -------------------------------------------------------------------------
    # 4.6. Intentar abrir el PDF
    # -------------------------------------------------------------------------

    try:

        with pymupdf.open(str(ruta)) as documento:

            # ---------------------------------------------------------------
            # Comprobar si el documento está protegido
            # ---------------------------------------------------------------

            if documento.needs_pass:

                resultado["estado"] = "PROTEGIDO"

                resultado["observaciones"].append(
                    "El PDF está protegido mediante contraseña."
                )

                return resultado


            # ---------------------------------------------------------------
            # Obtener la cantidad de páginas
            # ---------------------------------------------------------------

            resultado["cantidad_paginas"] = documento.page_count


            if documento.page_count == 0:

                resultado["errores"].append(
                    "El PDF no contiene páginas."
                )

                return resultado


            # ---------------------------------------------------------------
            # Obtener los metadatos disponibles
            # ---------------------------------------------------------------

            resultado["metadatos"] = documento.metadata or {}


            # ---------------------------------------------------------------
            # Extraer texto de todas las páginas
            # ---------------------------------------------------------------

            textos_paginas = []

            paginas_sin_texto = []


            for numero_pagina, pagina in enumerate(
                documento,
                start=1
            ):

                # Extraer el texto de la página actual.
                texto_pagina = pagina.get_text("text")

                # Eliminar espacios exteriores para comprobar
                # si realmente existe contenido textual.
                texto_limpio = texto_pagina.strip()

                textos_paginas.append(texto_pagina)


                # Registrar las páginas sin texto extraíble.
                if not texto_limpio:

                    paginas_sin_texto.append(numero_pagina)


            # ---------------------------------------------------------------
            # Unir el texto extraído de todas las páginas
            # ---------------------------------------------------------------

            texto_completo = "\n\n".join(textos_paginas)

            resultado["texto_extraido"] = texto_completo

            resultado["cantidad_caracteres"] = len(
                texto_completo.strip()
            )

            resultado["paginas_sin_texto"] = paginas_sin_texto


            # ---------------------------------------------------------------
            # Evaluar la cantidad de texto extraído
            # ---------------------------------------------------------------

            if resultado["cantidad_caracteres"] == 0:

                resultado["observaciones"].append(
                    "No se pudo extraer texto del documento. "
                    "Podría tratarse de un PDF escaneado que requiere OCR."
                )


            elif resultado["cantidad_caracteres"] < minimo_caracteres:

                resultado["observaciones"].append(
                    "El documento contiene muy poco texto extraíble. "
                    "Se recomienda revisión manual."
                )


            # ---------------------------------------------------------------
            # Informar si existen páginas sin texto
            # ---------------------------------------------------------------

            if paginas_sin_texto:

                resultado["observaciones"].append(
                    "Existen páginas sin texto extraíble. "
                    "Algunas podrían contener imágenes escaneadas."
                )


            # ---------------------------------------------------------------
            # Determinar el estado final
            # ---------------------------------------------------------------

            resultado["valido"] = True


            if resultado["observaciones"]:

                resultado["estado"] = "ADVERTENCIA"

            else:

                resultado["estado"] = "VALIDADO"


    except Exception as error:

        """
            Si PyMuPDF no puede abrir o procesar el documento,
            se captura el error y se informa al usuario.

            El PDF original no se modifica.
        """

        resultado["estado"] = "ERROR"

        resultado["errores"].append(
            f"No fue posible procesar el PDF: {error}"
        )


    return resultado


# =============================================================================
# 5. FUNCIÓN: PRESENTAR RESULTADO DE VALIDACIÓN
# =============================================================================

def ejecutar_prueba(ruta_pdf):
    """
    Ejecuta la validación y presenta el diagnóstico en consola.

    ENTRADA:
        ruta_pdf:
            Ruta del archivo que se desea comprobar.

    PROCESO:
        1. Ejecuta validar_pdf().
        2. Presenta la información principal.
        3. Muestra advertencias y errores.
        4. Devuelve el resultado completo.

    SALIDA:
        Diccionario con los datos obtenidos durante la validación.
    """

    resultado = validar_pdf(ruta_pdf)


    print("\n" + "=" * 70)

    print("VALIDACIÓN DE ARCHIVO PDF")

    print("=" * 70)


    # -------------------------------------------------------------------------
    # Mostrar información general
    # -------------------------------------------------------------------------

    print(
        f"\nArchivo: {resultado['nombre_archivo']}"
    )

    print(
        f"Ruta: {resultado['ruta_archivo']}"
    )

    print(
        f"Tamaño: {resultado['tamano_bytes']} bytes"
    )

    print(
        f"Páginas: {resultado['cantidad_paginas']}"
    )

    print(
        f"Caracteres extraídos: {resultado['cantidad_caracteres']}"
    )

    print(
        f"Estado: {resultado['estado']}"
    )


    # -------------------------------------------------------------------------
    # Mostrar observaciones
    # -------------------------------------------------------------------------

    if resultado["observaciones"]:

        print("\nOBSERVACIONES:")

        for observacion in resultado["observaciones"]:

            print(f" - {observacion}")


    # -------------------------------------------------------------------------
    # Mostrar errores
    # -------------------------------------------------------------------------

    if resultado["errores"]:

        print("\nERRORES:")

        for error in resultado["errores"]:

            print(f" - {error}")


    # -------------------------------------------------------------------------
    # Mostrar metadatos disponibles
    # -------------------------------------------------------------------------

    if resultado["metadatos"]:

        print("\nMETADATOS DEL PDF:")

        for clave, valor in resultado["metadatos"].items():

            if valor:

                print(f" - {clave}: {valor}")


    # -------------------------------------------------------------------------
    # Mostrar páginas sin texto extraíble
    # -------------------------------------------------------------------------

    if resultado["paginas_sin_texto"]:

        print("\nPÁGINAS SIN TEXTO EXTRAÍBLE:")

        print(resultado["paginas_sin_texto"])


    print("\n" + "=" * 70)


    return resultado


# =============================================================================
# 6. EJECUCIÓN DIRECTA DESDE LA CONSOLA
# =============================================================================

"""
    Permite ejecutar este módulo directamente desde la terminal.

    EJEMPLO EN WINDOWS:

        python -m apps.documentos.validacion_pdf ^
        "C:\\Documentos\\trabajo_grado.pdf"

    También puede utilizarse:

        python -m apps.documentos.validacion_pdf "C:\\Documentos\\trabajo_grado.pdf"

    El resultado se presenta en la consola.
"""

if __name__ == "__main__":

    import argparse


    # Crear el analizador de argumentos.
    parser = argparse.ArgumentParser(
        description="Validación inicial de archivos PDF."
    )


    # Definir el argumento obligatorio: ruta del PDF.
    parser.add_argument(
        "ruta_pdf",
        help="Ruta completa o relativa del archivo PDF."
    )


    # Recuperar los argumentos enviados desde la terminal.
    argumentos = parser.parse_args()


    # Ejecutar la validación.
    ejecutar_prueba(argumentos.ruta_pdf)


# =============================================================================
# FIN DEL MÓDULO validacion_pdf.py
# =============================================================================
