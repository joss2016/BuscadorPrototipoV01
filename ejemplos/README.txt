===============================================================================
PROYECTO: Prototipo de búsqueda de trabajos de grado

CARPETA: ejemplos/
VERSIÓN: 1.0
FECHA: 11/12/2026

DESCRIPCIÓN:
    Esta carpeta documenta, con ejemplos verificables, cómo funcionan los
    módulos del prototipo en cada sprint.

    El objetivo es triple:
        1. Que el desarrollador comprenda el sistema.
        2. Que el jurado pueda verificar los cálculos.
        3. Que los ejemplos sirvan como anexo de la tesis.

    Cada sprint tiene su propia subcarpeta.

ORGANIZACIÓN:

    ejemplos/
        generar_ejemplo_trazado.py       Genera la traza del sprint 03.
        sprint03/
            GUIA_DEL_BUSCADOR.txt        Guía completa del buscador.
            salida_traza.txt             Traza con valores reales.
            GUIA_DE_PRUEBAS.txt          Guía de pruebas del buscador.

CÓMO REGENERAR LA TRAZA:

    .venv\\Scripts\\python.exe ejemplos/generar_ejemplo_trazado.py

    El script imprime la traza y la guarda en sprint03/salida_traza.txt.

DIFERENCIA ENTRE LOS DOCUMENTOS:

    GUIA_DEL_BUSCADOR.txt
        Explicación conceptual y matemática. Responde "por qué".

    salida_traza.txt
        Valores numéricos reales, paso a paso. Responde "cuánto".
        Es el documento que se adjunta como anexo y se puede verificar
        con una calculadora.

    GUIA_DE_PRUEBAS.txt
        Procedimiento para probar el buscador. Responde "cómo lo pruebo".

NOTA:
    La traza se genera con un corpus de 5 documentos deliberadamente
    pequeño, para que todos los cálculos se puedan reproducir a mano.
    No usa el repositorio real, cuyo tamaño haría ilegible el ejemplo.
===============================================================================
