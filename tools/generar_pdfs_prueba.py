"""
Genera PDFs de prueba con carátula de trabajo de grado UMSA.

Sirve para probar el flujo completo de carga:
    PDF -> validacion_pdf -> extraccion_pdf -> metadatos_pdf -> formulario.

Los PDF se escriben en storage/pdfs_de_prueba/.

Uso:
    .venv\\Scripts\\python.exe tools\\generar_pdfs_prueba.py
"""

import sys
from pathlib import Path

RUTA_PROYECTO = Path(__file__).resolve().parents[1]

if str(RUTA_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RUTA_PROYECTO))

import pymupdf


RUTA_SALIDA = RUTA_PROYECTO / "storage" / "pdfs_de_prueba"


# ============================================================================
# CONTENIDO DE LAS PRUEBAS
# ============================================================================

TRABAJOS = [
    {
        "archivo": "prueba_tesis_pregrado.pdf",
        "portada": [
            "UNIVERSIDAD MAYOR DE SAN ANDRÉS",
            "FACULTAD DE CIENCIAS PURAS Y NATURALES",
            "CARRERA DE INFORMÁTICA",
            "",
            "TESIS DE GRADO",
            "",
            "SISTEMA DE RECUPERACIÓN DE INFORMACIÓN PARA",
            "REPOSITORIOS DE TRABAJOS DE GRADO",
            "",
            "Postulante: Juan Pérez López",
            "",
            "Tutor: Lic. María López Fernández",
            "Tutor Metodológica: Ing. Ana Gutiérrez Rojas",
            "",
            "Revisor: M.Sc. Carlos Fernández Rojas",
            "",
            "La Paz - Bolivia",
            "2024",
            "",
            "Para optar al título de Licenciado en Informática",
        ],
        "resumen": [
            "RESUMEN",
            "",
            "El presente trabajo propone un sistema de recuperación de "
            "información basado en la comparación de los modelos booleano, "
            "vectorial y probabilístico para repositorios de trabajos de "
            "grado de la Carrera de Informática.",
            "",
            "Se evaluaron tres métodos de recuperación: el modelo booleano, "
            "el modelo TF-IDF y el modelo BM25, utilizando métricas de "
            "precisión, recall y medida F1 sobre un conjunto de consultas.",
            "",
            "Palabras clave: recuperación de información, TF-IDF, BM25, "
            "modelo booleano, evaluación de sistemas",
        ],
        "abstract": [
            "ABSTRACT",
            "",
            "This work proposes an information retrieval system based on the "
            "comparison of boolean, vector and probabilistic models for "
            "theses repositories.",
            "",
            "Keywords: information retrieval, TF-IDF, BM25, boolean model",
        ],
        "cuerpo": [
            "CAPÍTULO I INTRODUCCIÓN",
            "",
            "La recuperación de información es un área de la informática "
            "que estudia la representación, almacenamiento y recuperación "
            "de documentos relevantes para una consulta.",
        ],
    },
    {
        "archivo": "prueba_tesis_postgrado.pdf",
        "portada": [
            "UNIVERSIDAD MAYOR DE SAN ANDRÉS",
            "FACULTAD DE CIENCIAS PURAS Y NATURALES",
            "PROGRAMA DE MAESTRÍA EN INGENIERÍA DE SISTEMAS",
            "VERSIÓN III",
            "GESTIÓN 2022-2023",
            "PARALELO A",
            "",
            "TESIS DE MAESTRÍA",
            "",
            "APLICACIÓN DE TÉCNICAS DE APRENDIZAJE AUTOMÁTICO",
            "PARA LA CLASIFICACIÓN DE DOCUMENTOS ACADÉMICOS",
            "",
            "Tesista: Michael-Alexander Quispe Flores",
            "",
            "Tutor: Ph.D. Roberto Carlos Aguilar Santander",
            "",
            "La Paz - Bolivia",
            "2023",
            "",
            "Para obtener el grado de Magíster en Ingeniería de Sistemas",
        ],
        "resumen": [
            "RESUMEN",
            "",
            "Se aplican técnicas de aprendizaje automático, específicamente "
            "máquinas de soporte vectorial y redes neuronales, para la "
            "clasificación automática de documentos académicos.",
            "",
            "Palabras clave: aprendizaje automático, redes neuronales, "
            "clasificación de documentos",
        ],
        "abstract": [
            "ABSTRACT",
            "",
            "Machine learning techniques such as support vector machines and "
            "neural networks are applied to automatic classification of "
            "academic documents.",
            "",
            "Keywords: machine learning, neural networks, document classification",
        ],
        "cuerpo": [
            "CAPÍTULO I INTRODUCCIÓN",
            "",
            "El crecimiento exponencial de documentos académicos dificulta "
            "su organización manual.",
        ],
    },
    {
        "archivo": "prueba_proyecto_grado.pdf",
        "portada": [
            "UNIVERSIDAD MAYOR DE SAN ANDRÉS",
            "FACULTAD DE CIENCIAS PURAS Y NATURALES",
            "CARRERA DE INFORMÁTICA",
            "",
            "PROYECTO DE GRADO",
            "",
            "DESARROLLO DE UN SISTEMA WEB PARA LA GESTIÓN",
            "DE BIBLIOTECAS DIGITALES",
            "",
            "Autor: Pedro Sánchez Cárdenas",
            "",
            "Tutor: Lic. Beatriz Ramírez Otálora",
            "",
            "La Paz - Bolivia",
            "2022",
            "",
            "Para optar al título de Licenciado en Informática",
        ],
        "resumen": [
            "RESUMEN",
            "",
            "Se desarrolla un sistema web para la gestión de bibliotecas "
            "digitales, con módulos de catalogación, préstamo y consulta "
            "de documentos electrónicos.",
            "",
            "Palabras clave: bibliotecas digitales, sistemas web, gestión documental",
        ],
        "abstract": [
            "ABSTRACT",
            "",
            "A web system for digital library management is developed, "
            "including cataloging, lending and electronic document "
            "consultation modules.",
            "",
            "Keywords: digital libraries, web systems, document management",
        ],
        "cuerpo": [
            "CAPÍTULO I INTRODUCCIÓN",
            "",
            "Las bibliotecas digitales requieren sistemas de gestión "
            "adaptados a sus procesos.",
        ],
    },
]


# ============================================================================
# GENERACIÓN
# ============================================================================

def agregar_pagina(documento, lineas, tamano=11):
    """
    Agrega una página al documento con las líneas indicadas.

    ENTRADA:
        documento: documento pymupdf abierto.
        lineas: lista de textos.
        tamano: tamaño de fuente.

    SALIDA:
        No devuelve valor.
    """

    pagina = documento.new_page()

    y = 80

    for linea in lineas:

        # Las líneas vacías solo avanzan el cursor.
        if linea.strip():

            pagina.insert_text(
                (60, y),
                linea,
                fontsize=tamano,
                fontname="helv",
            )

        y += 24

    return pagina


def generar_pdf(trabajo):
    """
    Genera un PDF completo con portada, resumen, abstract y cuerpo.

    ENTRADA:
        trabajo: diccionario con portada, resumen, abstract y cuerpo.

    SALIDA:
        Ruta del archivo generado.
    """

    documento = pymupdf.open()

    # Portada.
    agregar_pagina(documento, trabajo["portada"], tamano=12)

    # Resumen y palabras clave.
    agregar_pagina(documento, trabajo["resumen"], tamano=11)

    # Abstract y keywords.
    agregar_pagina(documento, trabajo["abstract"], tamano=11)

    # Cuerpo del documento.
    agregar_pagina(documento, trabajo["cuerpo"], tamano=11)

    # Contenido adicional al final del documento.
    paginas_extra = [
        "CAPÍTULO II MARCO TEÓRICO",
        "",
        "Se describen los fundamentos de la recuperación de información, la "
        "evaluación de sistemas y las métricas de efectividad.",
        "",
        "CAPÍTULO III METODOLOGÍA",
        "",
        "Se aplica una metodología de investigación experimental con "
        "recopilación de datos y análisis cuantitativo.",
        "",
        "CONCLUSIONES",
        "",
        "Los resultados permiten verificar la hipótesis planteada.",
        "",
        "REFERENCIAS BIBLIOGRÁFICAS",
        "",
        "Salton, G. (1989). Automatic Text Processing.",
        "Robertson, S. (2009). The Probabilistic Relevance Framework.",
    ]

    agregar_pagina(documento, paginas_extra, tamano=11)

    ruta = RUTA_SALIDA / trabajo["archivo"]

    documento.save(ruta)

    documento.close()

    return ruta


if __name__ == "__main__":

    RUTA_SALIDA.mkdir(parents=True, exist_ok=True)

    print("=" * 70)
    print("GENERACIÓN DE PDFs DE PRUEBA")
    print("=" * 70)

    for trabajo in TRABAJOS:

        ruta = generar_pdf(trabajo)

        print(f"\n[OK] {ruta.name} ({ruta.stat().st_size} bytes)")

    print("\nUbicación:", RUTA_SALIDA)
    print("=" * 70)
