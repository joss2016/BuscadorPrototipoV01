"""
Prueba del módulo de importación de Excel y de la detección de duplicados.

Verifica:
    1. Mapeo de cabeceras independiente del orden y de las tildes.
    2. Registros nuevos creados como INCOMPLETOS.
    3. Duplicados por código omitidos.
    4. Filas sin título reportadas como error.
    5. Personas creadas y asociadas correctamente.
    6. Registro en la tabla importaciones_excel.
    7. Segunda importación del mismo archivo: todo se reporta duplicado.
    8. Completado de un registro existente al importar datos nuevos.
    9. Duplicado de PDF detectado por hash.
   10. Código de biblioteca extraído del nombre del archivo.

Los datos de prueba se eliminan al finalizar.
"""

import sys
from pathlib import Path

RUTA_PROYECTO = Path(__file__).resolve().parents[1]

if str(RUTA_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RUTA_PROYECTO))

from apps.db import conexion_bd
from apps.documentos.duplicados import (
    extraer_codigo_de_nombre_archivo,
    normalizar_codigo_biblioteca,
)
from apps.documentos.importacion_excel import (
    construir_mapa_columnas,
    importar_excel,
    normalizar_cabecera,
)
from apps.documentos.repositorio_documentos import guardar_documento
from apps.usuarios.repositorio_usuarios import registrar_usuario


RUTA_EXCEL = RUTA_PROYECTO / "storage" / "excel_de_prueba" / "listado_biblioteca.xlsx"


def limpiar():
    """Elimina documentos, personas e importaciones de prueba."""

    with conexion_bd() as conexion:
        with conexion.cursor() as cursor:

            cursor.execute(
                """
                SELECT id_documento FROM documentos
                WHERE codigo_biblioteca_original IN (
                    'T.1526', 'TM-2615', 'PG.1316', 'T.9999',
                    'T.PRUEBA.001'
                )
                """
            )
            documentos = [fila[0] for fila in cursor.fetchall()]

            for id_documento in documentos:
                cursor.execute(
                    "DELETE FROM documento_personas WHERE id_documento = %s",
                    (id_documento,),
                )
                cursor.execute(
                    "DELETE FROM documentos WHERE id_documento = %s",
                    (id_documento,),
                )

            cursor.execute("DELETE FROM importaciones_excel")

            cursor.execute(
                "SELECT id_usuario FROM usuarios WHERE nombre_visible = 'QA Importacion'"
            )
            usuarios = [fila[0] for fila in cursor.fetchall()]

            for id_usuario in usuarios:
                cursor.execute(
                    "DELETE FROM sesiones_usuario WHERE id_usuario = %s",
                    (id_usuario,),
                )
                cursor.execute(
                    "DELETE FROM usuarios WHERE id_usuario = %s",
                    (id_usuario,),
                )


def contar_documentos():
    with conexion_bd() as conexion:
        with conexion.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) FROM documentos")
            return cursor.fetchone()[0]


limpiar()

# Usuario real para la importación (importaciones_excel tiene clave foránea).
# Se crea DESPUÉS de limpiar(), porque limpiar() elimina a los usuarios
# de prueba de ejecuciones anteriores.
USUARIO, _ = registrar_usuario(nombre_completo="QA Importacion")
ID_USUARIO = USUARIO["id_usuario"]

print("=" * 72)
print("PRUEBA DE IMPORTACIÓN DE EXCEL Y DUPLICADOS")
print("=" * 72)

# ---------------------------------------------------------------------------
# 1. Normalización de cabeceras y códigos.
# ---------------------------------------------------------------------------
print("\n1. NORMALIZACIÓN")

assert normalizar_cabecera("Título") == "titulo"
assert normalizar_cabecera("AÑO") == "ano"
assert normalizar_cabecera("Código PDF") == "codigo_pdf"
print("   normalizar_cabecera: OK")

mapa, ignoradas = construir_mapa_columnas(
    ["año", "Título", "CÓDIGO", "Autor", "Tutor", "Revisor", "Asesor", "Observación"]
)

assert mapa[0] == "anio_publicacion"
assert mapa[1] == "titulo_original"
assert mapa[2] == "codigo_biblioteca_original"
assert mapa[3] == "autor_original"
assert "Observación" in ignoradas
print(f"   mapa por cabecera: {mapa}")
print(f"   ignoradas: {ignoradas}: OK")

assert normalizar_codigo_biblioteca("T.1526") == "t 1526"
assert normalizar_codigo_biblioteca("T-1526") == "t 1526"
assert normalizar_codigo_biblioteca("T_1526.pdf") == "t 1526"
assert normalizar_codigo_biblioteca("TM-2615") == "tm 2615"
print("   normalizar_codigo_biblioteca (T.1526 = T-1526 = T_1526): OK")

assert extraer_codigo_de_nombre_archivo("T.1526.pdf") == ("T.1526", "t 1526")
assert extraer_codigo_de_nombre_archivo(
    "C:\\docs\\TM-2615.pdf"
) == ("TM-2615", "tm 2615")
assert extraer_codigo_de_nombre_archivo(
    "a" * 32 + "_PG.1316.pdf"
) == ("PG.1316", "pg 1316")
print("   extraer_codigo_de_nombre_archivo (con ruta y uuid): OK")

# ---------------------------------------------------------------------------
# 2. Primera importación.
# ---------------------------------------------------------------------------
print("\n2. PRIMERA IMPORTACIÓN")

documentos_antes = contar_documentos()

resultado = importar_excel(RUTA_EXCEL, id_usuario=ID_USUARIO)

assert resultado["exito"], resultado["errores"]
assert resultado["total_filas"] == 5, resultado["total_filas"]

print(f"   filas totales: {resultado['total_filas']}")
print(f"   importadas: {len(resultado['importadas'])}")
print(f"   completadas: {len(resultado['completadas'])}")
print(f"   duplicadas: {len(resultado['duplicadas'])}")
print(f"   con error: {len(resultado['con_error'])}")

assert len(resultado["importadas"]) == 3, resultado["importadas"]
assert len(resultado["con_error"]) == 1, resultado["con_error"]
assert resultado["id_importacion"] is not None

documentos_despues = contar_documentos()

assert documentos_despues == documentos_antes + 3
print("   3 registros nuevos creados: OK")

# Verificar que los nuevos son INCOMPLETOS y sin archivo.
with conexion_bd() as conexion:
    with conexion.cursor() as cursor:

        cursor.execute(
            """
            SELECT codigo_biblioteca_original, estado_completitud,
                   origen_registro, anio_publicacion,
                   texto_busqueda_combinado IS NOT NULL
            FROM documentos
            WHERE codigo_biblioteca_original IN ('T.1526', 'TM-2615', 'PG.1316')
            ORDER BY codigo_biblioteca_original
            """
        )

        registros = cursor.fetchall()

print(f"\n   registros: {registros}")

for codigo, completitud, origen, anio, tiene_texto in registros:
    assert completitud == "INCOMPLETO", (codigo, completitud)
    assert origen == "EXCEL", (codigo, origen)
    assert anio in (2019, 2020, 2021), (codigo, anio)
    assert tiene_texto, codigo

print("   todos INCOMPLETOS, origen EXCEL, año y texto combinado: OK")

# ---------------------------------------------------------------------------
# 3. Personas asociadas.
# ---------------------------------------------------------------------------
print("\n3. PERSONAS ASOCIADAS")

with conexion_bd() as conexion:
    with conexion.cursor() as cursor:

        cursor.execute(
            """
            SELECT d.codigo_biblioteca_original, dp.rol, p.nombre_completo
            FROM documentos d
            INNER JOIN documento_personas dp ON dp.id_documento = d.id_documento
            INNER JOIN personas p ON p.id_persona = dp.id_persona
            WHERE d.codigo_biblioteca_original IN ('T.1526', 'TM-2615', 'PG.1316')
            ORDER BY d.codigo_biblioteca_original, dp.rol
            """
        )

        personas = cursor.fetchall()

for fila in personas:
    print("   ", fila)

roles_tm = {
    rol for codigo, rol, _ in personas if codigo == "TM-2615"
}

assert roles_tm == {"AUTOR", "TUTOR", "ASESOR"}, roles_tm
print("   TM-2615 tiene AUTOR, TUTOR y ASESOR: OK")

# ---------------------------------------------------------------------------
# 4. Segunda importación: todo duplicado.
# ---------------------------------------------------------------------------
print("\n4. SEGUNDA IMPORTACIÓN (IDEMPOTENCIA)")

resultado2 = importar_excel(RUTA_EXCEL, id_usuario=ID_USUARIO)

print(f"   importadas: {len(resultado2['importadas'])}")
print(f"   completadas: {len(resultado2['completadas'])}")
print(f"   duplicadas: {len(resultado2['duplicadas'])}")

assert len(resultado2["importadas"]) == 0, resultado2["importadas"]
assert len(resultado2["duplicadas"]) == 4, resultado2["duplicadas"]
assert contar_documentos() == documentos_despues
print("   0 registros nuevos, 4 duplicados omitidos: OK")

# ---------------------------------------------------------------------------
# 5. Completado de un registro existente sin código.
# ---------------------------------------------------------------------------
print("\n5. COMPLETADO DE REGISTRO EXISTENTE")

datos_incompletos = {
    "titulo_original": "Trabajo de prueba sin código de biblioteca",
    "autor_original": "Autor de Prueba",
    "estado_registro": "PENDIENTE",
}

id_existente, errores = guardar_documento(
    datos_incompletos,
    origen_registro="MANUAL",
)

assert not errores, errores

with conexion_bd() as conexion:
    with conexion.cursor() as cursor:
        cursor.execute(
            "SELECT codigo_biblioteca_original FROM documentos WHERE id_documento = %s",
            (id_existente,),
        )
        assert cursor.fetchone()[0] is None

print(f"   registro incompleto creado: id={id_existente}")

# Se simula una importación que trae el código y el tutor de ese trabajo.
from apps.documentos.importacion_excel import _completar_documento

completados = _completar_documento(
    id_existente,
    {
        "codigo_biblioteca_original": "T.PRUEBA.001",
        "tutor_original": "Tutor Completado",
        "anio_publicacion": "2022",
    },
)

print(f"   campos completados: {completados}")

assert "codigo_biblioteca_original" in completados
assert "tutor_original" in completados
assert "anio_publicacion" in completados

with conexion_bd() as conexion:
    with conexion.cursor() as cursor:

        cursor.execute(
            """
            SELECT codigo_biblioteca_original, anio_publicacion
            FROM documentos WHERE id_documento = %s
            """,
            (id_existente,),
        )
        codigo, anio = cursor.fetchone()

assert codigo == "T.PRUEBA.001"
assert anio == 2022

# El título original NO debe haber cambiado.
with conexion_bd() as conexion:
    with conexion.cursor() as cursor:
        cursor.execute(
            "SELECT titulo_original FROM documentos WHERE id_documento = %s",
            (id_existente,),
        )
        assert cursor.fetchone()[0] == "Trabajo de prueba sin código de biblioteca"

print("   código, tutor y año completados sin sobrescribir el título: OK")

# ---------------------------------------------------------------------------
# 6. Duplicado de PDF detectado por hash.
# ---------------------------------------------------------------------------
print("\n6. DUPLICADO POR HASH DE ARCHIVO")

ruta_pdf = RUTA_PROYECTO / "storage" / "pdfs_de_prueba" / "prueba_tesis_pregrado.pdf"

datos_pdf_1 = {
    "titulo_original": "Documento con hash de prueba",
    "autor_original": "Autor Hash",
    "ruta_archivo": str(ruta_pdf),
    "nombre_archivo_original": "T.PRUEBA.HASH.pdf",
    "estado_registro": "PROCESADO",
}

id_1, errores_1 = guardar_documento(datos_pdf_1, origen_registro="PDF")

assert not errores_1, errores_1
print(f"   primer guardado: id={id_1}")

# Mismo archivo, código distinto: debe rechazarse por hash.
datos_pdf_2 = dict(datos_pdf_1)
datos_pdf_2["nombre_archivo_original"] = "OTRO.CODIGO.pdf"

id_2, errores_2 = guardar_documento(datos_pdf_2, origen_registro="PDF")

print(f"   segundo guardado: id={id_2}, errores={errores_2}")

assert id_2 is None
assert errores_2
assert "ya existe" in errores_2[0].lower()
print("   duplicado por hash rechazado: OK")

# Limpieza del documento de hash.
with conexion_bd() as conexion:
    with conexion.cursor() as cursor:
        cursor.execute(
            "DELETE FROM documento_personas WHERE id_documento = %s", (id_1,)
        )
        cursor.execute(
            "DELETE FROM documentos WHERE id_documento = %s", (id_1,)
        )

# ---------------------------------------------------------------------------
# 7. Registro de la importación.
# ---------------------------------------------------------------------------
print("\n7. AUDITORÍA DE LA IMPORTACIÓN")

with conexion_bd() as conexion:
    with conexion.cursor() as cursor:

        cursor.execute(
            """
            SELECT nombre_archivo, total_filas, filas_importadas,
                   filas_duplicadas, filas_completadas, filas_con_error
            FROM importaciones_excel
            ORDER BY id_importacion
            """
        )

        auditoria = cursor.fetchall()

for fila in auditoria:
    print("   ", fila)

assert len(auditoria) == 2
assert auditoria[0][2] == 3
assert auditoria[1][3] == 4
print("   dos importaciones registradas con sus contadores: OK")

limpiar()

print("\n" + "=" * 72)
print("TODAS LAS PRUEBAS PASARON")
print("=" * 72)
