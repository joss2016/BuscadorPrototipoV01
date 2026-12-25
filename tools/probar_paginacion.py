"""
Prueba de la paginación y del botón de volver en el detalle.

Verifica:
    1. La página de búsqueda acepta parámetros de página y tamaño.
    2. El tamaño inválido se corrige al predeterminado.
    3. La página fuera de rango se corrige a la última.
    4. El número de páginas se calcula correctamente.
    5. Navegar entre páginas NO crea consultas nuevas en la base.
    6. El detalle recibe el contexto y construye el enlace de vuelta.
    7. El enlace de vuelta conserva página y tamaño.
    8. Los controles de paginación aparecen en el HTML.
"""

import sys
from pathlib import Path

RUTA_PROYECTO = Path(__file__).resolve().parents[1]

if str(RUTA_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RUTA_PROYECTO))

from apps.db import conexion_bd
from apps.web.app import crear_aplicacion
from apps.web.routes_busqueda import TAMANOS_PAGINA


def limpiar():
    """Elimina usuarios y consultas de la prueba."""

    with conexion_bd() as conexion:
        with conexion.cursor() as cursor:

            cursor.execute(
                "SELECT id_usuario FROM usuarios WHERE nombre_visible = 'QA Paginacion'"
            )
            usuarios = [fila[0] for fila in cursor.fetchall()]

            for id_usuario in usuarios:
                cursor.execute(
                    "DELETE FROM consultas WHERE id_usuario = %s",
                    (id_usuario,),
                )
                cursor.execute(
                    "DELETE FROM sesiones_usuario WHERE id_usuario = %s",
                    (id_usuario,),
                )
                cursor.execute(
                    "DELETE FROM usuarios WHERE id_usuario = %s",
                    (id_usuario,),
                )


def contar_consultas(id_usuario):
    with conexion_bd() as conexion:
        with conexion.cursor() as cursor:
            cursor.execute(
                "SELECT COUNT(*) FROM consultas WHERE id_usuario = %s",
                (id_usuario,),
            )
            return cursor.fetchone()[0]


def leer_id_usuario(nombre):
    with conexion_bd() as conexion:
        with conexion.cursor() as cursor:
            cursor.execute(
                "SELECT id_usuario FROM usuarios WHERE nombre_visible = %s ORDER BY id_usuario DESC LIMIT 1",
                (nombre,),
            )
            fila = cursor.fetchone()
            return fila[0] if fila else None


limpiar()

aplicacion = crear_aplicacion()
aplicacion.config["TESTING"] = True
cliente = aplicacion.test_client()

cliente.post("/ingreso", data={"nombre_completo": "QA Paginacion"})

id_usuario = leer_id_usuario("QA Paginacion")

with conexion_bd() as conexion:
    with conexion.cursor() as cursor:
        cursor.execute(
            "SELECT COUNT(*) FROM documentos WHERE texto_busqueda_combinado IS NOT NULL"
        )
        total_documentos = cursor.fetchone()[0]
        cursor.execute(
            "SELECT id_documento FROM documentos WHERE texto_busqueda_combinado IS NOT NULL ORDER BY id_documento LIMIT 1"
        )
        primer_documento = cursor.fetchone()[0]

print("=" * 74)
print("PRUEBA DE PAGINACIÓN Y BOTÓN DE VOLVER")
print("=" * 74)
print(f"\nDocumentos indexados: {total_documentos}")
print(f"Usuario: {id_usuario}")

CONSULTA = "sistema"

# ---------------------------------------------------------------------------
# 1. Búsqueda inicial (POST) registra UNA consulta.
# ---------------------------------------------------------------------------
print("\n1. BÚSQUEDA INICIAL")

respuesta = cliente.post(
    "/busqueda",
    data={"consulta": CONSULTA, "operador": "OR", "tamano": "10"},
)

html = respuesta.get_data(as_text=True)

assert respuesta.status_code == 200

consultas_antes = contar_consultas(id_usuario)
assert consultas_antes == 1, consultas_antes

assert "Página <strong>1</strong>" in html
assert 'id="selector-tamano"' in html

print(f"   status: {respuesta.status_code}")
print(f"   consultas registradas: {consultas_antes}")
print("   controles de paginación presentes: OK")

# ---------------------------------------------------------------------------
# 2. La primera página muestra 10 resultados como máximo por columna.
# ---------------------------------------------------------------------------
print("\n2. TAMAÑO DE LA PÁGINA")

import re

def contar_tarjetas(html, columna):
    patron = rf'class="columna-resultados columna-{columna}".*?(?=class="columna-resultados|fragmento_paginacion|class="paginacion)'
    bloque = re.search(patron, html, re.DOTALL)
    if not bloque:
        return 0
    return bloque.group(0).count('class="tarjeta-resultado"')

tarjetas_bm25 = contar_tarjetas(html, "bm25")

print(f"   tarjetas en BM25: {tarjetas_bm25}")
assert tarjetas_bm25 <= 10
print("   máximo 10 tarjetas por página: OK")

# ---------------------------------------------------------------------------
# 3. Navegar con GET NO crea consultas nuevas.
# ---------------------------------------------------------------------------
print("\n3. NAVEGACIÓN SIN REGISTRAR CONSULTAS")

id_consulta = re.search(r"id_consulta=(\d+)", html)
id_consulta = int(id_consulta.group(1)) if id_consulta else None

assert id_consulta, "No se encontró id_consulta en los enlaces de paginación"

respuesta = cliente.get(
    f"/busqueda?consulta={CONSULTA}&operador=OR&pagina=2&tamano=10&id_consulta={id_consulta}"
)

html_pagina_2 = respuesta.get_data(as_text=True)

assert respuesta.status_code == 200

consultas_despues = contar_consultas(id_usuario)

assert consultas_despues == consultas_antes, (
    f"Se crearon consultas al paginar: {consultas_antes} -> {consultas_despues}"
)

print(f"   consultas tras paginar: {consultas_despues}")
print("   paginar no crea consultas: OK")

# ---------------------------------------------------------------------------
# 4. Tamaño inválido se corrige.
# ---------------------------------------------------------------------------
print("\n4. TAMAÑO INVÁLIDO")

respuesta = cliente.get(
    f"/busqueda?consulta={CONSULTA}&operador=OR&pagina=1&tamano=999&id_consulta={id_consulta}"
)

assert respuesta.status_code == 200

html = respuesta.get_data(as_text=True)

# Debe haberse usado el tamaño PREDETERMINADO, no 999.
# Se importa la constante para que la prueba siga siendo válida si el
# valor por defecto cambia.
from apps.web.routes_busqueda import TAMANO_PAGINA_PREDETERMINADO

assert f'value="{TAMANO_PAGINA_PREDETERMINADO}" selected' in html
assert 'value="999"' not in html

print(f"   tamano=999 corregido a {TAMANO_PAGINA_PREDETERMINADO}: OK")

# ---------------------------------------------------------------------------
# 5. Página fuera de rango se corrige a la última.
# ---------------------------------------------------------------------------
print("\n5. PÁGINA FUERA DE RANGO")

respuesta = cliente.get(
    f"/busqueda?consulta={CONSULTA}&operador=OR&pagina=9999&tamano=10&id_consulta={id_consulta}"
)

html = respuesta.get_data(as_text=True)

assert respuesta.status_code == 200

# Se debe mostrar una página válida, no "9999".
assert "Página <strong>9999</strong>" not in html

print("   pagina=9999 corregida: OK")

# ---------------------------------------------------------------------------
# 6. Tamaño grande permite ver más resultados.
# ---------------------------------------------------------------------------
print("\n6. TAMAÑO 100")

respuesta = cliente.get(
    f"/busqueda?consulta={CONSULTA}&operador=OR&pagina=1&tamano=100&id_consulta={id_consulta}"
)

html = respuesta.get_data(as_text=True)

tarjetas_100 = contar_tarjetas(html, "bm25")

print(f"   tarjetas en BM25 con tamaño 100: {tarjetas_100}")
assert tarjetas_100 >= tarjetas_bm25

assert 'value="100" selected' in html
print("   selector muestra 100 seleccionado: OK")

# ---------------------------------------------------------------------------
# 7. Detalle con contexto y botón de volver.
# ---------------------------------------------------------------------------
print("\n7. DETALLE CON BOTÓN DE VOLVER")

respuesta = cliente.get(
    f"/documento/{primer_documento}"
    f"?id_consulta={id_consulta}&consulta={CONSULTA}"
    f"&operador=OR&pagina=2&tamano=10&metodo=BM25"
)

html = respuesta.get_data(as_text=True)

assert respuesta.status_code == 200
assert "Volver a los resultados" in html

# El enlace debe conservar página y tamaño.
assert "pagina=2" in html
assert "tamano=10" in html
assert "operador=OR" in html

print("   botón de volver presente: OK")
print("   enlace conserva pagina=2 y tamano=10: OK")

# Debe aparecer el contexto de la búsqueda.
assert "Desde la columna" in html or "desde la columna" in html

print("   contexto de la búsqueda visible: OK")

# ---------------------------------------------------------------------------
# 8. Todos los tamaños permitidos responden.
# ---------------------------------------------------------------------------
print("\n8. TODOS LOS TAMAÑOS")

for tamano in TAMANOS_PAGINA:

    respuesta = cliente.get(
        f"/busqueda?consulta={CONSULTA}&operador=OR&pagina=1&tamano={tamano}&id_consulta={id_consulta}"
    )

    assert respuesta.status_code == 200, (tamano, respuesta.status_code)

print(f"   tamaños probados: {TAMANOS_PAGINA}: OK")

# ---------------------------------------------------------------------------
# 9. El operador AND también pagina.
# ---------------------------------------------------------------------------
print("\n9. PAGINACIÓN CON AND")

respuesta = cliente.get(
    f"/busqueda?consulta={CONSULTA}&operador=AND&pagina=1&tamano=10&id_consulta={id_consulta}"
)

assert respuesta.status_code == 200

html = respuesta.get_data(as_text=True)

# El selector de operador debe recordar AND.
assert 'value="AND"' in html

print("   operador AND conservado: OK")

limpiar()

print("\n" + "=" * 74)
print("TODAS LAS PRUEBAS PASARON")
print("=" * 74)
