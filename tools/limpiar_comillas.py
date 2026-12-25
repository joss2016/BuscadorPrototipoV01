"""
Limpia las comillas que envuelven los títulos y otros campos de texto.

PROBLEMA:
    Algunos títulos quedaron almacenados como:
        "SISTEMA DE RECUPERACIÓN DE INFORMACIÓN ..."
    con comillas dobles al inicio y al final. Esas comillas provenienen
    del texto extraído del PDF o de celdas de Excel que incluían el
    valor entre comillas.

    Además de verse mal en la interfaz, afectan al texto_busqueda_combinado
    (el término 'sistema' aparece correctamente, pero la cadena contiene
    caracteres extra) y al cálculo de la huella de metadatos.

ESTRATEGIA:
    1. Detectar y quitar un par de comillas externas balanceadas.
    2. Recalcular titulo_normalizado, texto_busqueda_combinado y
       huella_metadatos de los documentos afectados.
    3. No tocar otros campos que legítimamente contengan comillas.

Uso:
    .venv\\Scripts\\python.exe tools/limpiar_comillas.py
    .venv\\Scripts\\python.exe tools/limpiar_comillas.py --aplicar
"""

import re
import sys
from pathlib import Path

RUTA_PROYECTO = Path(__file__).resolve().parents[1]

if str(RUTA_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RUTA_PROYECTO))

from apps.db import conexion_bd


# Pares de comillas que pueden envolver un valor.
#
# Se definen por separado las aperturas y los cierres porque en los PDF
# reales aparecen combinaciones mixtas:
#     "..."      (rectas)
#     “...”      (tipográficas)
#     “..."      (tipográfica que abre, recta que cierra)
#     '..."
# Todos esos casos provienen de la extracción del PDF y deben tratarse
# igual.
APERTURAS = ('"', "'", "“", "‘", "«")
CIERRES = ('"', "'", "”", "’", "»")



def quitar_comillas_externas(texto):
    """
    Quita un par de comillas externas.

    ENTRADA:
        texto: cadena original.

    SALIDA:
        Cadena sin las comillas externas y con espacios uniformes.

    CRITERIOS:
        - La cadena debe empezar con una apertura y terminar con un
          cierre. No es necesario que sean el mismo carácter.
        - Se eliminan las comillas repetidas en los extremos
          (por ejemplo ""Título"").
        - El interior PUEDE contener comillas legítimas. Por ejemplo:
              "SISTEMA DE ESTADÍSTICAS" CASO: "TRANSPORTE AÉREO"
          es un título que en el PDF ocupa varias líneas y que quedó
          con una comilla de apertura al inicio y una de cierre al
          final. Se quitan esas dos, no las internas.
        - No se quita nada si la cadena no termina con una comilla de
          cierre, porque en ese caso no está envuelta.
    """

    if not texto:
        return texto

    limpio = str(texto).strip()

    cambio = True

    while cambio and len(limpio) >= 2:

        cambio = False

        # Caso 1: comillas en ambos extremos (el título está envuelto).
        if limpio[0] in APERTURAS and limpio[-1] in CIERRES:

            interior = limpio[1:-1].strip()

            # Solo se exige que quede contenido. Las comillas internas
            # son legítimas y se conservan.
            if interior:
                limpio = interior
                cambio = True
                continue

        # Caso 2: solo hay comilla de apertura al inicio.
        #
        # Ocurre cuando la extracción del PDF tomó la comilla de apertura
        # de una frase que continuaba en otra línea y nunca capturó la
        # de cierre:
        #     “MODELO DE REALIDAD AUMENTADA PARA DIFUNDIR LAS DANZAS...
        #
        # Si el resto de la cadena no contiene ninguna otra comilla, la
        # de apertura es un residuo y se elimina. Si hay comillas dentro
        # (por ejemplo “SISTEMA DE... ” CASO: ...), se conserva, porque
        # forman parte del título original.
        if (
            limpio[0] in APERTURAS
            and not any(caracter in limpio[1:] for caracter in APERTURAS + CIERRES)
        ):

            interior = limpio[1:].strip()

            if interior:
                limpio = interior
                cambio = True

    return re.sub(r"\s+", " ", limpio).strip()


def main(aplicar=False):
    """Recorre los documentos y corrige los títulos con comillas."""

    with conexion_bd() as conexion:

        with conexion.cursor() as cursor:

            cursor.execute(
                """
                SELECT id_documento, titulo_original
                FROM documentos
                WHERE left(btrim(titulo_original), 1) = ANY(%s::text[])
                ORDER BY id_documento
                """,
                (list(APERTURAS),),
            )

            filas = cursor.fetchall()

    print(f"Documentos con comillas en el título: {len(filas)}")

    if not filas:
        print("No hay nada que corregir.")
        return

    for id_documento, titulo in filas[:10]:
        print(f"  {id_documento}: {titulo[:70]}")

    if not aplicar:
        print("\nModo simulación. Use --aplicar para corregir.")
        return

    # ------------------------------------------------------------------------
    # Corrección: se reutiliza guardar_documento para recalcular
    # normalizados, huella y texto combinado con la misma lógica.
    # ------------------------------------------------------------------------

    from apps.documentos.repositorio_documentos import (
        guardar_documento,
        obtener_documento_para_edicion,
    )

    corregidos = 0

    for id_documento, titulo in filas:

        nuevo = quitar_comillas_externas(titulo)

        if nuevo == titulo:
            continue

        datos = obtener_documento_para_edicion(id_documento)

        if not datos:
            continue

        datos["titulo_original"] = nuevo

        _, errores = guardar_documento(datos, id_documento=id_documento)

        if errores:
            print(f"  [ERROR] {id_documento}: {errores}")
            continue

        corregidos += 1

        print(f"  [OK] {id_documento}: {nuevo[:70]}")

    print(f"\nTítulos corregidos: {corregidos}")


if __name__ == "__main__":
    main(aplicar="--aplicar" in sys.argv)
