"""
===============================================================================
PROYECTO: Prototipo de búsqueda de trabajos de grado
BASE DE DATOS: tesis_busquedav01

ARCHIVO: apps/documentos/repositorio_documentos.py
MÓDULO: Acceso al repositorio de documentos (Modelo)
VERSIÓN: 2.0
FECHA: 08/12/2026

DESCRIPCIÓN:
    Gestiona la lectura y escritura de los documentos del repositorio
    (tablas documentos, personas y documento_personas).

FUNCIONES PRINCIPALES:

    LECTURA:
    1. contar_documentos():
       Devuelve el número de documentos almacenados.

    2. obtener_documentos():
       Lista los documentos con los datos mínimos de la interfaz.

    3. obtener_documento_detalle():
       Recupera un documento completo con sus participantes por rol.

    4. obtener_documento_para_edicion():
       Recupera un documento con la estructura plana que necesita el
       formulario de carga y modificación.

    5. obtener_documentos_para_busqueda():
       Devuelve los documentos con el texto combinado normalizado que
       consumen los tres motores de búsqueda.

    ESCRITURA:
    6. guardar_documento():
       Inserta o actualiza un documento con sus personas, generando
       los campos normalizados y el texto de búsqueda combinado.

    7. eliminar_documento():
       Elimina un documento y sus relaciones con personas.

NORMALIZACIÓN:
    Los valores normalizados se calculan con
    apps.busqueda.preprocesamiento.normalizar_texto(), que es la misma
    función que usan los motores. De este modo, lo que se guarda y lo
    que se busca son exactamente comparables.

TEXTO DE BÚSQUEDA COMBINADO:
    Se construye con
    preprocesamiento.construir_texto_busqueda_combinado(), respetando
    el orden de prioridad documentado en database/02_crear_tablas.sql.

DEPENDENCIAS:
    - apps.db.conexion_bd
    - apps.busqueda.preprocesamiento

IMPORTANTE:
    - Todas las consultas usan parámetros (%s) para evitar inyección SQL.
    - La escritura de un documento y de sus personas ocurre en una sola
      transacción: si falla cualquier paso, no queda un documento
      incompleto.
    - La restricción uq_documento_un_autor de la base de datos limita a
      un AUTOR por documento; el repositorio lo valida antes de escribir.
===============================================================================
"""

from apps.busqueda.preprocesamiento import (
    construir_texto_busqueda_combinado,
    normalizar_texto,
)
from apps.db import conexion_bd


# ============================================================================
# 1. CONSTANTES
# ============================================================================

# Roles admitidos en documento_personas (deben coincidir con el CHECK
# de la tabla).
ROLES_VALIDOS = ("AUTOR", "TUTOR", "ASESOR", "REVISOR")

# Estados admitidos en documentos.estado_registro.
ESTADOS_VALIDOS = ("PENDIENTE", "PROCESADO", "OBSERVADO", "ERROR")

# Correspondencia entre el nombre del campo del formulario y la columna
# normalizada de la base de datos.
CAMPOS_NORMALIZADOS = {
    "titulo_original": "titulo_normalizado",
    "resumen_original": "resumen_normalizado",
    "abstract_original": "abstract_normalizado",
    "objetivo_general_original": "objetivo_general_normalizado",
    "hipotesis_original": "hipotesis_normalizada",
    "resultados_original": "resultados_normalizados",
    "conclusiones_original": "conclusiones_normalizados",
}


# ============================================================================
# 2. UTILIDADES DE NORMALIZACIÓN
# ============================================================================

def normalizar_campo(valor):
    """
    Normaliza un campo de texto para almacenarlo.

    ENTRADA:
        valor: texto original (puede ser None).

    SALIDA:
        Cadena normalizada o None si el valor está vacío.
    """

    if not valor:
        return None

    resultado = normalizar_texto(valor)

    return resultado or None


def normalizar_lista(valor):
    """
    Normaliza una lista de palabras clave conservando las frases.

    ENTRADA:
        valor: cadena con términos separados por coma, o lista.

    SALIDA:
        Cadena normalizada con los términos separados por coma, o None.

    CRITERIOS:
        - Cada expresión se normaliza por separado.
        - Se conserva la coma como separador, porque así lo exige la
          definición de palabras clave del proyecto.
        - Los espacios internos de cada expresión se conservan.
    """

    if not valor:
        return None

    if isinstance(valor, (list, tuple)):
        elementos = [str(elemento) for elemento in valor]
    else:
        elementos = str(valor).split(",")

    normalizados = []

    for elemento in elementos:

        normalizado = normalizar_texto(elemento)

        if normalizado:
            normalizados.append(normalizado)

    if not normalizados:
        return None

    return ", ".join(normalizados)


# ============================================================================
# 3. LECTURA
# ============================================================================

def contar_documentos():
    """
    Cuenta los documentos almacenados en el repositorio.

    ENTRADA:
        No recibe parámetros.

    SALIDA:
        Número entero de documentos.
    """

    with conexion_bd() as conexion:

        with conexion.cursor() as cursor:

            cursor.execute("SELECT COUNT(*) FROM documentos")

            return cursor.fetchone()[0]


def obtener_documentos(limite=100):
    """
    Lista los documentos del repositorio con sus datos principales.

    ENTRADA:
        limite: número máximo de documentos a devolver.

    SALIDA:
        Lista de diccionarios con:
            id_documento, titulo, anio, tipo_trabajo, nivel_academico,
            autor, tutor, estado_registro.
    """

    with conexion_bd() as conexion:

        with conexion.cursor() as cursor:

            cursor.execute(
                """
                SELECT
                    d.id_documento,
                    d.titulo_original,
                    d.anio_publicacion,
                    d.tipo_trabajo_normalizado,
                    d.nivel_academico,
                    d.estado_registro,
                    (
                        SELECT p.nombre_completo
                        FROM documento_personas dp
                        INNER JOIN personas p ON p.id_persona = dp.id_persona
                        WHERE dp.id_documento = d.id_documento
                          AND dp.rol = 'AUTOR'
                        LIMIT 1
                    ) AS autor,
                    (
                        SELECT p.nombre_completo
                        FROM documento_personas dp
                        INNER JOIN personas p ON p.id_persona = dp.id_persona
                        WHERE dp.id_documento = d.id_documento
                          AND dp.rol = 'TUTOR'
                        LIMIT 1
                    ) AS tutor
                FROM documentos d
                ORDER BY d.fecha_registro DESC, d.id_documento DESC
                LIMIT %s
                """,
                (limite,),
            )

            filas = cursor.fetchall()

    return [
        {
            "id_documento": fila[0],
            "titulo": fila[1],
            "anio": fila[2],
            "tipo_trabajo": fila[3],
            "nivel_academico": fila[4],
            "estado_registro": fila[5],
            "autor": fila[6],
            "tutor": fila[7],
        }
        for fila in filas
    ]


def _agrupar_participantes(filas):
    """
    Agrupa las filas de personas por rol.

    ENTRADA:
        filas: lista de tuplas (rol, nombre, designacion).

    SALIDA:
        Diccionario con las claves autores, tutores, asesores y revisores.
    """

    grupos = {
        "autores": [],
        "tutores": [],
        "asesores": [],
        "revisores": [],
    }

    claves_por_rol = {
        "AUTOR": "autores",
        "TUTOR": "tutores",
        "ASESOR": "asesores",
        "REVISOR": "revisores",
    }

    for rol, nombre, designacion in filas:

        clave = claves_por_rol.get(rol)

        if clave:
            grupos[clave].append(
                {
                    "nombre": nombre,
                    "designacion": designacion,
                }
            )

    return grupos


def obtener_documento_detalle(id_documento):
    """
    Recupera todos los datos de un documento para la página de detalle.

    ENTRADA:
        id_documento: identificador del documento.

    SALIDA:
        Diccionario con los datos del documento y sus participantes
        agrupados por rol, o None si no existe.
    """

    with conexion_bd() as conexion:

        with conexion.cursor() as cursor:

            cursor.execute(
                """
                SELECT
                    d.id_documento,
                    d.titulo_original,
                    d.tipo_trabajo_original,
                    d.tipo_trabajo_normalizado,
                    d.nivel_academico,
                    d.anio_publicacion,
                    d.resumen_original,
                    d.palabras_clave_original,
                    d.abstract_original,
                    d.keywords_original,
                    d.programa_postgrado_original,
                    d.nombre_archivo_original,
                    d.ruta_archivo,
                    d.estado_registro,
                    d.fecha_registro
                FROM documentos d
                WHERE d.id_documento = %s
                """,
                (id_documento,),
            )

            fila = cursor.fetchone()

            if not fila:
                return None

            cursor.execute(
                """
                SELECT
                    dp.rol,
                    p.nombre_completo,
                    dp.designacion_original
                FROM documento_personas dp
                INNER JOIN personas p ON p.id_persona = dp.id_persona
                WHERE dp.id_documento = %s
                ORDER BY dp.rol, dp.orden
                """,
                (id_documento,),
            )

            participantes = cursor.fetchall()

    documento = {
        "id_documento": fila[0],
        "titulo": fila[1],
        "tipo_trabajo": fila[2] or fila[3],
        "nivel_academico": fila[4],
        "anio": fila[5],
        "resumen": fila[6],
        "palabras_clave": fila[7],
        "abstract": fila[8],
        "keywords": fila[9],
        "programa_postgrado": fila[10],
        "nombre_archivo": fila[11],
        "ruta_archivo": fila[12],
        "estado_registro": fila[13],
        "fecha_registro": fila[14],
    }

    documento.update(_agrupar_participantes(participantes))

    return documento


def obtener_documento_para_edicion(id_documento):
    """
    Recupera un documento con la estructura plana del formulario.

    ENTRADA:
        id_documento: identificador del documento.

    SALIDA:
        Diccionario con una clave por campo del formulario, o None.

    DIFERENCIA CON obtener_documento_detalle():
        Esta función devuelve un AUTOR, un TUTOR, un ASESOR y un
        REVISOR como texto simple (el primero de cada rol), porque el
        formulario de carga edita un valor por campo. Los participantes
        adicionales se conservan en la base de datos, pero no se
        muestran en el formulario.
    """

    with conexion_bd() as conexion:

        with conexion.cursor() as cursor:

            cursor.execute(
                """
                SELECT
                    id_documento,
                    titulo_original,
                    tipo_trabajo_original,
                    nivel_academico,
                    anio_publicacion,
                    resumen_original,
                    palabras_clave_original,
                    abstract_original,
                    keywords_original,
                    programa_postgrado_original,
                    programa_version_original,
                    programa_gestion_original,
                    programa_paralelo_original,
                    objetivo_general_original,
                    hipotesis_original,
                    resultados_original,
                    conclusiones_original,
                    texto_busqueda_combinado,
                    nombre_archivo_original,
                    ruta_archivo,
                    estado_registro,
                    finalidad_academica_original,
                    ubicacion_original,
                    requiere_revision_manual,
                    observaciones_procesamiento
                FROM documentos
                WHERE id_documento = %s
                """,
                (id_documento,),
            )

            fila = cursor.fetchone()

            if not fila:
                return None

            nombres_columnas = [
                "id_documento",
                "titulo_original",
                "tipo_trabajo_original",
                "nivel_academico",
                "anio_publicacion",
                "resumen_original",
                "palabras_clave_original",
                "abstract_original",
                "keywords_original",
                "programa_postgrado_original",
                "programa_version_original",
                "programa_gestion_original",
                "programa_paralelo_original",
                "objetivo_general_original",
                "hipotesis_original",
                "resultados_original",
                "conclusiones_original",
                "texto_busqueda_combinado",
                "nombre_archivo_original",
                "ruta_archivo",
                "estado_registro",
                "finalidad_academica_original",
                "ubicacion_original",
                "requiere_revision_manual",
                "observaciones_procesamiento",
            ]

            documento = dict(zip(nombres_columnas, fila))

            # Personas: se toma la primera de cada rol.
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

            for rol, nombre, designacion in cursor.fetchall():

                clave = rol.lower()

                if not documento.get(clave + "_original"):

                    documento[clave + "_original"] = nombre
                    documento[clave + "_designacion"] = designacion

    # Se garantiza que todas las claves del formulario existan.
    for clave in (
        "autor_original",
        "tutor_original",
        "asesor_original",
        "revisor_original",
        "autor_designacion",
        "tutor_designacion",
        "asesor_designacion",
        "revisor_designacion",
    ):
        documento.setdefault(clave, "")

    return documento


def obtener_documentos_para_busqueda():
    """
    Recupera los documentos con el texto combinado normalizado.

    ENTRADA:
        No recibe parámetros.

    SALIDA:
        Lista de diccionarios con:
            id_documento, titulo, autor, anio, texto.

    CRITERIOS:
        - Solo se incluyen documentos con texto_busqueda_combinado no
          vacío: un documento sin texto no puede ser recuperado por
          ningún método.
        - El autor se obtiene de la relación documento_personas.
        - El texto se devuelve tal como está almacenado (ya normalizado
          al guardar el documento).
    """

    with conexion_bd() as conexion:

        with conexion.cursor() as cursor:

            cursor.execute(
                """
                SELECT
                    d.id_documento,
                    d.titulo_original,
                    d.anio_publicacion,
                    d.texto_busqueda_combinado,
                    (
                        SELECT p.nombre_completo
                        FROM documento_personas dp
                        INNER JOIN personas p ON p.id_persona = dp.id_persona
                        WHERE dp.id_documento = d.id_documento
                          AND dp.rol = 'AUTOR'
                        LIMIT 1
                    ) AS autor
                FROM documentos d
                WHERE d.texto_busqueda_combinado IS NOT NULL
                  AND d.texto_busqueda_combinado <> ''
                ORDER BY d.id_documento
                """
            )

            filas = cursor.fetchall()

    return [
        {
            "id_documento": fila[0],
            "titulo": fila[1],
            "anio": fila[2],
            "texto": fila[3],
            "autor": fila[4],
        }
        for fila in filas
    ]


# ============================================================================
# 4. ESCRITURA
# ============================================================================

def _calcular_campos_derivados(datos):
    """
    Calcula los campos normalizados y el texto combinado.

    ENTRADA:
        datos: diccionario con los campos del formulario.

    SALIDA:
        Diccionario con los campos normalizados listos para escribir.
    """

    derivados = {}

    for campo_original, campo_normalizado in CAMPOS_NORMALIZADOS.items():
        derivados[campo_normalizado] = normalizar_campo(
            datos.get(campo_original)
        )

    derivados["palabras_clave_normalizadas"] = normalizar_lista(
        datos.get("palabras_clave_original")
    )

    derivados["keywords_normalizadas"] = normalizar_lista(
        datos.get("keywords_original")
    )

    derivados["tipo_trabajo_normalizado"] = (
        normalizar_texto(datos.get("tipo_trabajo_original", "")).upper()
        or None
    )

    derivados["programa_postgrado_normalizado"] = normalizar_campo(
        datos.get("programa_postgrado_original")
    )

    derivados["titulo_normalizado"] = normalizar_campo(
        datos.get("titulo_original")
    )

    # ------------------------------------------------------------------------
    # PERSONAS EN EL TEXTO COMBINADO.
    #
    # Las personas no son una columna de documentos: viven en las
    # tablas personas y documento_personas. Sin embargo, el diseño de
    # la tesis exige que el autor participe en la búsqueda (es el campo
    # de prioridad 4).
    #
    # Por eso se agregan al texto combinado los nombres de autor, tutor,
    # asesor y revisor, además de sus designaciones académicas
    # (Lic., Ing., M.Sc.), que son un dato de búsqueda legítimo.
    #
    # El valor queda en el documento (no en documento_personas) para
    # que los motores puedan recuperarlo sin consultar otra tabla.
    # ------------------------------------------------------------------------

    nombres_personas = []

    for rol in (
        "autor_original",
        "tutor_original",
        "asesor_original",
        "revisor_original",
        "autor_designacion",
        "tutor_designacion",
        "asesor_designacion",
        "revisor_designacion",
    ):
        valor = datos.get(rol)

        if valor:
            nombre = normalizar_texto(valor)

            if nombre:
                nombres_personas.append(nombre)

    derivados["autor_normalizado"] = normalizar_campo(
        datos.get("autor_original")
    )

    # ------------------------------------------------------------------------
    # Texto combinado: se construye con los campos normalizados ya
    # calculados, en el orden de prioridad del proyecto.
    #
    # "autor_normalizado" no es una columna de documentos; se agrega
    # al diccionario solo para la construcción del texto combinado.
    # ------------------------------------------------------------------------

    campos_texto = dict(derivados)

    if nombres_personas:
        campos_texto["autor_normalizado"] = " ".join(nombres_personas)

    derivados["texto_busqueda_combinado"] = (
        construir_texto_busqueda_combinado(campos_texto) or None
    )

    return derivados


def _sincronizar_personas(cursor, id_documento, datos):
    """
    Crea o actualiza las personas del documento y sus roles.

    ENTRADA:
        cursor: cursor de la conexión abierta.
        id_documento: documento cuyas personas se sincronizan.
        datos: diccionario con autor_original, tutor_original, etc.

    SALIDA:
        No devuelve valor.

    PROCESO:
        1. Eliminar las relaciones actuales del documento.
        2. Para cada rol con valor, buscar o crear la persona en la
           tabla personas (por nombre normalizado, para no duplicar).
        3. Insertar la relación en documento_personas.

    IMPORTANTE:
        La restricción uq_documento_un_autor de la base de datos impide
        más de un AUTOR por documento, lo que coincide con el
        formulario (un solo campo de autor).
    """

    roles = {
        "AUTOR": ("autor_original", "autor_designacion"),
        "TUTOR": ("tutor_original", "tutor_designacion"),
        "ASESOR": ("asesor_original", "asesor_designacion"),
        "REVISOR": ("revisor_original", "revisor_designacion"),
    }

    cursor.execute(
        "DELETE FROM documento_personas WHERE id_documento = %s",
        (id_documento,),
    )

    for orden, (rol, (campo_nombre, campo_designacion)) in enumerate(
        roles.items(),
        start=1,
    ):

        nombre = (datos.get(campo_nombre) or "").strip()

        if not nombre:
            continue

        nombre_normalizado = normalizar_texto(nombre)

        # --------------------------------------------------------------------
        # Buscar la persona por nombre normalizado para reutilizarla.
        # --------------------------------------------------------------------

        cursor.execute(
            """
            SELECT id_persona FROM personas
            WHERE nombre_normalizado = %s
            LIMIT 1
            """,
            (nombre_normalizado,),
        )

        fila = cursor.fetchone()

        if fila:

            id_persona = fila[0]

        else:

            cursor.execute(
                """
                INSERT INTO personas (nombre_completo, nombre_normalizado)
                VALUES (%s, %s)
                RETURNING id_persona
                """,
                (nombre, nombre_normalizado),
            )

            id_persona = cursor.fetchone()[0]

        # --------------------------------------------------------------------
        # Crear la relación con su rol.
        # --------------------------------------------------------------------

        cursor.execute(
            """
            INSERT INTO documento_personas
            (id_documento, id_persona, rol, designacion_original, orden)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                id_documento,
                id_persona,
                rol,
                datos.get(campo_designacion) or None,
                orden,
            ),
        )


def guardar_documento(datos, id_documento=None):
    """
    Inserta o actualiza un documento con sus personas.

    ENTRADA:
        datos: diccionario con los campos del formulario.
        id_documento: si se proporciona, se actualiza ese documento;
                      si es None, se inserta uno nuevo.

    SALIDA:
        Tupla (id_documento, errores):
            id_documento: identificador del documento guardado.
            errores: lista de mensajes de validación.

    VALIDACIONES:
        - El título es obligatorio (la columna es NOT NULL).
        - El estado debe ser uno de los admitidos.
        - El año, si se proporciona, debe estar entre 1979 y 2100
          (restricción chk_documentos_anio de la base de datos).
    """

    errores = []

    titulo = (datos.get("titulo_original") or "").strip()

    if not titulo:
        errores.append("El título es obligatorio.")

    estado = (datos.get("estado_registro") or "PENDIENTE").upper()

    if estado not in ESTADOS_VALIDOS:
        errores.append(
            "El estado de registro debe ser uno de: "
            + ", ".join(ESTADOS_VALIDOS)
            + "."
        )

    anio = datos.get("anio_publicacion")

    if anio not in (None, ""):

        try:
            anio = int(anio)

            if not 1979 <= anio <= 2100:
                errores.append(
                    "El año de publicación debe estar entre 1979 y 2100."
                )

        except (TypeError, ValueError):
            errores.append("El año de publicación debe ser un número.")

    if errores:
        return None, errores

    derivados = _calcular_campos_derivados(datos)

    columnas = (
        "titulo_original",
        "titulo_normalizado",
        "tipo_trabajo_original",
        "tipo_trabajo_normalizado",
        "nivel_academico",
        "resumen_original",
        "resumen_normalizado",
        "palabras_clave_original",
        "palabras_clave_normalizadas",
        "abstract_original",
        "abstract_normalizado",
        "keywords_original",
        "keywords_normalizadas",
        "programa_postgrado_original",
        "programa_postgrado_normalizado",
        "programa_version_original",
        "programa_gestion_original",
        "programa_paralelo_original",
        "objetivo_general_original",
        "objetivo_general_normalizado",
        "hipotesis_original",
        "hipotesis_normalizada",
        "resultados_original",
        "resultados_normalizados",
        "conclusiones_original",
        "conclusiones_normalizados",
        "anio_publicacion",
        "texto_busqueda_combinado",
        "nombre_archivo_original",
        "ruta_archivo",
        "estado_registro",
        "finalidad_academica_original",
        "ubicacion_original",
        "requiere_revision_manual",
        "observaciones_procesamiento",
    )

    valores = []

    for columna in columnas:

        if columna in derivados:
            valores.append(derivados[columna])
            continue

        if columna == "anio_publicacion":
            valores.append(int(anio) if anio not in (None, "") else None)
            continue

        if columna == "estado_registro":
            valores.append(estado)
            continue

        if columna == "nivel_academico":
            nivel = (datos.get("nivel_academico") or "").upper() or None
            valores.append(nivel)
            continue

        if columna == "requiere_revision_manual":
            valores.append(bool(datos.get("requiere_revision_manual")))
            continue

        valor = datos.get(columna)

        if isinstance(valor, str):
            valor = valor.strip() or None

        valores.append(valor)

    with conexion_bd() as conexion:

        with conexion.cursor() as cursor:

            if id_documento is None:

                marcadores = ", ".join(["%s"] * len(columnas))

                cursor.execute(
                    f"""
                    INSERT INTO documentos ({", ".join(columnas)})
                    VALUES ({marcadores})
                    RETURNING id_documento
                    """,
                    tuple(valores),
                )

                id_documento = cursor.fetchone()[0]

            else:

                asignaciones = ", ".join(
                    f"{columna} = %s" for columna in columnas
                )

                cursor.execute(
                    f"""
                    UPDATE documentos
                    SET {asignaciones}
                    WHERE id_documento = %s
                    """,
                    tuple(valores) + (id_documento,),
                )

                if cursor.rowcount == 0:
                    return None, ["El documento que desea modificar no existe."]

            _sincronizar_personas(cursor, id_documento, datos)

    return id_documento, []


def eliminar_documento(id_documento):
    """
    Elimina un documento y sus relaciones con personas.

    ENTRADA:
        id_documento: identificador del documento.

    SALIDA:
        True si se eliminó; False si no existía.

    PROCESO:
        1. Eliminar las filas de documento_personas.
        2. Eliminar el documento.

    IMPORTANTE:
        No se eliminan las personas de la tabla personas: pueden estar
        relacionadas con otros documentos. Se conservan como catálogo.

    NOTA:
        Si existen resultados de búsqueda o juicios de relevancia que
        referencian el documento, la clave foránea ON DELETE RESTRICT
        impedirá la eliminación. En ese caso se informa al usuario y se
        recomienda cambiar el estado a OBSERVADO en lugar de eliminarlo,
        para no perder la evidencia experimental de la tesis.
    """

    try:

        with conexion_bd() as conexion:

            with conexion.cursor() as cursor:

                cursor.execute(
                    "DELETE FROM documento_personas WHERE id_documento = %s",
                    (id_documento,),
                )

                cursor.execute(
                    "DELETE FROM documentos WHERE id_documento = %s",
                    (id_documento,),
                )

                return cursor.rowcount > 0

    except Exception as error:

        if "foreign key" in str(error).lower():
            raise ValueError(
                "No se puede eliminar el documento porque tiene resultados "
                "de búsqueda o evaluaciones de relevancia asociados. "
                "Considere cambiar su estado a OBSERVADO."
            ) from error

        raise
