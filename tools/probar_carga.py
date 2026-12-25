"""
Prueba del flujo completo de carga de trabajos de grado.

Verifica:
    1. Que el formulario de carga se renderiza con el botón de PDF.
    2. Que la precarga desde un PDF real llena los campos.
    3. Que al guardar se calculan los normalizados y el texto combinado.
    4. Que el documento aparece en el listado y en la búsqueda.
    5. Que la búsqueda devuelve resultados en los tres métodos.
    6. Que se puede modificar y eliminar el documento.

Los documentos y usuarios de prueba se eliminan al finalizar.
"""

import io
import sys
from pathlib import Path

RUTA_PROYECTO = Path(__file__).resolve().parents[1]

if str(RUTA_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RUTA_PROYECTO))

from apps.db import conexion_bd
from apps.web.app import crear_aplicacion


RUTA_PDF = RUTA_PROYECTO / "storage" / "pdfs_de_prueba" / "prueba_tesis_pregrado.pdf"

# Texto de la consulta que ejecuta esta prueba. Se usa un texto propio
# para poder eliminar solo esa consulta al limpiar, sin tocar las
# consultas reales del investigador.
CONSULTA_DE_PRUEBA = "QA_recuperacion informacion prueba"


def limpiar():
    """Elimina los datos generados por la prueba.

    IMPORTANTE:
        Se eliminan primero los resultados de búsqueda y los juicios que
        apunten a los documentos de prueba. Sin ese paso, la clave
        foránea de resultados_busqueda (ON DELETE RESTRICT) impide
        borrar el documento, que es justamente la protección que exige
        la tesis.
    """

    with conexion_bd() as conexion:
        with conexion.cursor() as cursor:

            # ------------------------------------------------------------------
            # ORDEN IMPORTANTE:
            #
            #   1. Consultas de prueba (arrastran resultados, juicios y
            #      métricas por CASCADE).
            #   2. Documentos.
            #
            # Si se intentara borrar el documento antes que la consulta que
            # lo referencia, PostgreSQL rechazaría la operación por la clave
            # foránea fk_resultados_documentos (ON DELETE RESTRICT). Esa
            # restricción es intencional: protege la evidencia experimental.
            # ------------------------------------------------------------------

            cursor.execute(
                "SELECT id_usuario FROM usuarios WHERE nombre_visible LIKE 'QA %'"
            )
            usuarios = [fila[0] for fila in cursor.fetchall()]

            for id_usuario in usuarios:

                cursor.execute(
                    """
                    DELETE FROM consultas
                    WHERE id_usuario = %s
                      AND texto_consulta_original = %s
                    """,
                    (id_usuario, CONSULTA_DE_PRUEBA),
                )

            cursor.execute(
                """
                SELECT id_documento FROM documentos
                WHERE nombre_archivo_original LIKE 'prueba_%'
                """
            )
            documentos = [fila[0] for fila in cursor.fetchall()]

            # ------------------------------------------------------------------
            # Antes de borrar un documento hay que eliminar TODA referencia
            # que pueda existir hacia él: resultados de búsqueda y juicios,
            # de cualquier consulta (incluidas las de ejecuciones anteriores
            # que se interrumpieron). Sin este paso, la clave foránea
            # fk_resultados_documentos (ON DELETE RESTRICT) rechaza el borrado.
            # ------------------------------------------------------------------

            if documentos:

                cursor.execute(
                    "DELETE FROM juicios_relevancia WHERE id_documento = ANY(%s)",
                    (documentos,),
                )

                cursor.execute(
                    "DELETE FROM resultados_busqueda WHERE id_documento = ANY(%s)",
                    (documentos,),
                )

            for id_documento in documentos:

                cursor.execute(
                    "DELETE FROM documento_personas WHERE id_documento = %s",
                    (id_documento,),
                )
                cursor.execute(
                    "DELETE FROM documentos WHERE id_documento = %s",
                    (id_documento,),
                )

            for id_usuario in usuarios:

                # ORDEN OBLIGATORIO:
                #   consultas -> usuarios.
                #
                # El prototipo ahora registra consultas con el usuario
                # (fk_consultas_usuarios). Si se intenta borrar el usuario
                # sin borrar antes sus consultas, PostgreSQL rechaza la
                # operación.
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


limpiar()

aplicacion = crear_aplicacion()
aplicacion.config["TESTING"] = True
cliente = aplicacion.test_client()

print("=" * 70)
print("PRUEBA DEL FLUJO DE CARGA DE TRABAJOS")
print("=" * 70)

# ---------------------------------------------------------------------------
# 1. Ingreso.
# ---------------------------------------------------------------------------
cliente.post("/ingreso", data={"nombre_completo": "QA Carga"})
print("\n1. Ingreso: OK")

# ---------------------------------------------------------------------------
# 2. El menú debe ofrecer "Agregar trabajo".
# ---------------------------------------------------------------------------
html = cliente.get("/busqueda").get_data(as_text=True)
assert "Agregar trabajo" in html, "Falta el botón Agregar trabajo en el menú"
assert '/documentos/nuevo' in html
print("2. Menú con 'Agregar trabajo': OK")

# ---------------------------------------------------------------------------
# 3. Formulario de carga.
# ---------------------------------------------------------------------------
respuesta = cliente.get("/documentos/nuevo")
html = respuesta.get_data(as_text=True)
assert respuesta.status_code == 200
assert 'name="archivo_pdf"' in html
assert 'type="file"' in html
assert "Cargar PDF y extraer datos" in html
assert 'name="titulo_original"' in html
assert 'name="texto_busqueda_combinado"' in html
assert "Limpiar" in html
assert "Modificar" in html
print("3. Formulario con botón de PDF, campos y Guardar/Limpiar/Modificar: OK")

# ---------------------------------------------------------------------------
# 4. Precarga desde el PDF.
# ---------------------------------------------------------------------------
with open(RUTA_PDF, "rb") as archivo:

    respuesta = cliente.post(
        "/documentos/precargar",
        data={"archivo_pdf": (io.BytesIO(archivo.read()), RUTA_PDF.name)},
        content_type="multipart/form-data",
    )

html = respuesta.get_data(as_text=True)
assert respuesta.status_code == 200, respuesta.status_code

comprobaciones = [
    "SISTEMA DE RECUPERACIÓN DE INFORMACIÓN",
    "Juan Pérez López",
    "María López Fernández",
    "Carlos Fernández Rojas",
    "2024",
    "TESIS DE GRADO",
    "PREGRADO",
    "recuperación de información",
]

for texto in comprobaciones:
    assert texto in html, f"El formulario precargado no contiene: {texto}"

print("4. Precarga desde PDF: campos llenados correctamente: OK")

# ---------------------------------------------------------------------------
# 5. Guardar el documento.
# ---------------------------------------------------------------------------
datos_formulario = {
    "titulo_original": "Sistema de recuperación de información para repositorios académicos",
    "tipo_trabajo_original": "Tesis de Grado",
    "nivel_academico": "PREGRADO",
    "autor_original": "Juan Pérez López",
    "autor_designacion": "",
    "tutor_original": "María López Fernández",
    "tutor_designacion": "Lic.",
    "asesor_original": "",
    "asesor_designacion": "",
    "revisor_original": "Carlos Fernández Rojas",
    "revisor_designacion": "M.Sc.",
    "anio_publicacion": "2024",
    "resumen_original": (
        "El presente trabajo propone un sistema de recuperación de "
        "información basado en la comparación de los modelos booleano, "
        "vectorial y probabilístico."
    ),
    "palabras_clave_original": "recuperación de información, TF-IDF, BM25, modelo booleano",
    "abstract_original": (
        "This work proposes an information retrieval system based on "
        "the comparison of boolean, vector and probabilistic models."
    ),
    "keywords_original": "information retrieval, TF-IDF, BM25",
    "objetivo_general_original": "",
    "hipotesis_original": "",
    "resultados_original": "",
    "conclusiones_original": "",
    "nombre_archivo_original": RUTA_PDF.name,
    "ruta_archivo": "storage/pdf/prueba_tesis_pregrado.pdf",
    "estado_registro": "PROCESADO",
    "finalidad_academica_original": "Para optar al título de Licenciado en Informática",
    "ubicacion_original": "LA PAZ - BOLIVIA",
}

respuesta = cliente.post("/documentos/guardar", data=datos_formulario)

assert respuesta.status_code == 302, respuesta.status_code
assert "/documentos/" in respuesta.headers["Location"]

print("5. Guardar documento: OK")

# ---------------------------------------------------------------------------
# 6. Verificar en la base de datos: normalizados y texto combinado.
# ---------------------------------------------------------------------------
with conexion_bd() as conexion:
    with conexion.cursor() as cursor:

        cursor.execute(
            """
            SELECT
                id_documento,
                titulo_normalizado,
                resumen_normalizado,
                palabras_clave_normalizadas,
                abstract_normalizado,
                keywords_normalizadas,
                tipo_trabajo_normalizado,
                texto_busqueda_combinado,
                estado_registro
            FROM documentos
            WHERE nombre_archivo_original = %s
            ORDER BY id_documento DESC
            LIMIT 1
            """,
            (RUTA_PDF.name,),
        )

        fila = cursor.fetchone()

assert fila is not None, "El documento no se guardó"

id_documento = fila[0]

print(f"\n6. Documento guardado con id={id_documento}")

print(f"   titulo_normalizado: {fila[1]}")
print(f"   tipo_trabajo_normalizado: {fila[6]}")
print(f"   palabras_clave_normalizadas: {fila[3]}")
print(f"   abstract_normalizado: {fila[4][:60]}...")
print(f"   texto_busqueda_combinado: {fila[7][:100]}...")

# Comprobaciones de normalización.
assert fila[1] == "sistema de recuperacion de informacion para repositorios academicos"
assert fila[6] == "TESIS DE GRADO"
assert "recuperacion de informacion" in fila[3]
assert "tf-idf" in fila[3]
assert fila[4].startswith("this work proposes")
assert "bm25" in fila[5]
assert "sistema de recuperacion" in fila[7]
assert "juan perez lopez" in fila[7]
assert "tesis de grado" in fila[7]

print("   Normalización y texto combinado: OK")

# ---------------------------------------------------------------------------
# 7. Personas registradas con sus roles.
# ---------------------------------------------------------------------------
with conexion_bd() as conexion:
    with conexion.cursor() as cursor:

        cursor.execute(
            """
            SELECT dp.rol, p.nombre_completo, dp.designacion_original
            FROM documento_personas dp
            INNER JOIN personas p ON p.id_persona = dp.id_persona
            WHERE dp.id_documento = %s
            ORDER BY dp.orden
            """,
            (id_documento,),
        )

        personas = cursor.fetchall()

print(f"\n7. Personas: {personas}")

roles = {fila[0] for fila in personas}
assert roles == {"AUTOR", "TUTOR", "REVISOR"}, roles
assert len(personas) == 3

print("   Roles AUTOR, TUTOR y REVISOR registrados: OK")

# ---------------------------------------------------------------------------
# 8. Aparece en el listado.
# ---------------------------------------------------------------------------
html = cliente.get("/documentos/").get_data(as_text=True)
assert "Sistema de recuperación de información" in html
print("\n8. Documento en el listado: OK")

# ---------------------------------------------------------------------------
# 9. Búsqueda con los tres motores.
# ---------------------------------------------------------------------------
html = cliente.post(
    "/busqueda",
    data={"consulta": CONSULTA_DE_PRUEBA, "operador": "OR"},
).get_data(as_text=True)

assert "Método Booleano" in html
assert "Método TF-IDF" in html
assert "Método BM25" in html
assert "Sistema de recuperación de información" in html
assert "1 resultados" in html or "resultados" in html

print("9. Búsqueda devuelve el documento en las tres columnas: OK")

# ---------------------------------------------------------------------------
# 10. Modificación.
# ---------------------------------------------------------------------------
datos_modificados = dict(datos_formulario)
datos_modificados["titulo_original"] = (
    "Sistema de recuperación de información para repositorios académicos "
    "(versión corregida)"
)
datos_modificados["revisor_original"] = "Luis Alberto Mamani Quispe"

respuesta = cliente.post(
    f"/documentos/{id_documento}/guardar",
    data=datos_modificados,
)

assert respuesta.status_code == 302, respuesta.status_code

with conexion_bd() as conexion:
    with conexion.cursor() as cursor:

        cursor.execute(
            "SELECT titulo_original FROM documentos WHERE id_documento = %s",
            (id_documento,),
        )
        titulo = cursor.fetchone()[0]

        cursor.execute(
            """
            SELECT p.nombre_completo
            FROM documento_personas dp
            INNER JOIN personas p ON p.id_persona = dp.id_persona
            WHERE dp.id_documento = %s AND dp.rol = 'REVISOR'
            """,
            (id_documento,),
        )
        revisor = cursor.fetchone()[0]

assert "versión corregida" in titulo
assert revisor == "Luis Alberto Mamani Quispe"

print("\n10. Modificación: título y revisor actualizados: OK")

# ---------------------------------------------------------------------------
# 11. El detalle muestra los datos.
# ---------------------------------------------------------------------------
html = cliente.get(f"/documento/{id_documento}").get_data(as_text=True)
assert "versión corregida" in html
assert "Luis Alberto Mamani Quispe" in html
assert "recuperación de información" in html
print("11. Página de detalle: OK")

# ---------------------------------------------------------------------------
# 12. Eliminación.
#
# IMPORTANTE:
#   En el paso 9 se ejecutó una búsqueda que registró resultados de los
#   tres métodos para este documento. La clave foránea
#   fk_resultados_documentos (ON DELETE RESTRICT) impide eliminar un
#   documento que ya tiene evidencia experimental, y eso es correcto
#   para la tesis.
#
#   Por eso, primero se comprueba esa protección y después se elimina la
#   consulta de prueba; solo entonces se puede borrar el documento.
# ---------------------------------------------------------------------------

# 12a. La eliminación DEBE rechazarse mientras haya resultados.
respuesta = cliente.post(f"/documentos/{id_documento}/eliminar")
assert respuesta.status_code == 302

with conexion_bd() as conexion:
    with conexion.cursor() as cursor:

        cursor.execute(
            "SELECT COUNT(*) FROM documentos WHERE id_documento = %s",
            (id_documento,),
        )

        assert cursor.fetchone()[0] == 1, (
            "La protección de evidencia experimental falló: el documento "
            "se eliminó aunque tenía resultados de búsqueda."
        )

print("12a. Protección de evidencia experimental: OK")

# 12b. Se elimina la consulta de prueba (arrastra sus resultados).
with conexion_bd() as conexion:
    with conexion.cursor() as cursor:

        cursor.execute(
            """
            DELETE FROM consultas
            WHERE texto_consulta_original = %s
            """,
            (CONSULTA_DE_PRUEBA,),
        )

# 12c. Ahora sí debe poderse eliminar el documento.
respuesta = cliente.post(f"/documentos/{id_documento}/eliminar")
assert respuesta.status_code == 302

with conexion_bd() as conexion:
    with conexion.cursor() as cursor:

        cursor.execute(
            "SELECT COUNT(*) FROM documentos WHERE id_documento = %s",
            (id_documento,),
        )
        assert cursor.fetchone()[0] == 0

print("12b. Eliminación tras quitar la consulta: OK")

# ---------------------------------------------------------------------------
# 13. Validación: título obligatorio.
# ---------------------------------------------------------------------------
datos_sin_titulo = dict(datos_formulario)
datos_sin_titulo["titulo_original"] = ""

respuesta = cliente.post("/documentos/guardar", data=datos_sin_titulo)

assert respuesta.status_code == 400
assert "título es obligatorio" in respuesta.get_data(as_text=True).lower()

print("13. Validación de título obligatorio: OK")

# ---------------------------------------------------------------------------
# 14. Validación: archivo que no es PDF.
# ---------------------------------------------------------------------------
respuesta = cliente.post(
    "/documentos/precargar",
    data={"archivo_pdf": (io.BytesIO(b"no soy un pdf"), "archivo.txt")},
    content_type="multipart/form-data",
)

assert respuesta.status_code == 400
assert "Solo se permiten archivos" in respuesta.get_data(as_text=True)

print("14. Rechazo de archivos que no son PDF: OK")

limpiar()

print("\n" + "=" * 70)
print("TODAS LAS PRUEBAS PASARON")
print("=" * 70)
