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

from datetime import datetime, timezone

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
#
# "autor_original" no es una columna de documentos (vive en personas y
# documento_personas), por lo que fuera de esta tabla no se usa como
# columna: solo sirve para que el texto combinado incluya al autor.
CAMPOS_NORMALIZADOS = {
    "titulo_original": "titulo_normalizado",
    "resumen_original": "resumen_normalizado",
    "abstract_original": "abstract_normalizado",
    "objetivo_general_original": "objetivo_general_normalizado",
    "hipotesis_original": "hipotesis_normalizada",
    "resultados_original": "resultados_normalizados",
    "conclusiones_original": "conclusiones_normalizados",
}

# Campos del formulario cuyo valor NO se escribe como columna de la tabla
# documentos porque se derivan al guardar. Se usan cuando se fusiona un
# registro traído de la base con los datos extraídos de un PDF nuevo.
CAMPOS_DERIVADOS = frozenset({
    "autor_original",
    *CAMPOS_NORMALIZADOS,
    "palabras_clave_normalizadas",
    "keywords_normalizadas",
    "tipo_trabajo_normalizado",
    "programa_postgrado_normalizado",
    "texto_busqueda_combinado",
    "hash_sha256",
    "huella_metadatos",
    "codigo_biblioteca_original",
    "codigo_biblioteca_normalizado",
    "estado_completitud",
    "fecha_hora_ultima_actualizacion",
})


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


def fusionar_datos(inferior, superior):
    """
    Combina dos juegos de campos del formulario por prioridad.

    ENTRADA:
        inferior: datos de menor prioridad (por ejemplo, el registro de
                  la base de datos, importado desde Excel).
        superior: datos de mayor prioridad (por ejemplo, lo extraído del
                  PDF).

    SALIDA:
        Copia en la que `superior` prevalece, salvo que traiga un valor
        vacío: en ese caso se conserva el valor de `inferior`.

    CRITERIOS:
        - Un campo vacío del dato de mayor prioridad NO borra el valor que
          ya existe. Así, cargar el PDF de un registro incompleto suma
          información y nunca pierde lo que revisó el usuario.
        - Los campos derivados o de control del registro inferior
          (estado_completitud, hash, huella, texto combinado, el AUTOR,
          que vive en otra tabla) NO se copian. Los recalcula
          guardar_documento() al escribir.
        - codigo_biblioteca_original sí se copia como respaldo, pero el
          formulario y guardar_documento() dan prioridad al código que
          provenga del nombre del PDF.

    USO:
        apps.documentos.precarga_formulario lo usa cuando el PDF cargado
        corresponde a un trabajo que ya estaba registrado (comunmente un
        registro INCOMPLETO importado desde Excel).
    """

    fusion = dict(superior)

    for campo, valor in inferior.items():

        if campo in CAMPOS_DERIVADOS:
            continue

        if not str(fusion.get(campo) or "").strip():
            fusion[campo] = valor

    return fusion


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
                    d.codigo_biblioteca_original,
                    d.estado_completitud,
                    d.origen_registro,
                    d.ruta_archivo,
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
            "codigo_biblioteca": fila[6],
            "estado_completitud": fila[7],
            "origen_registro": fila[8],
            "ruta_archivo": fila[9],
            "autor": fila[10],
            "tutor": fila[11],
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
                    d.codigo_biblioteca_original,
                    d.estado_registro,
                    d.estado_completitud,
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
        "codigo_biblioteca": fila[13],
        "estado_registro": fila[14],
        "estado_completitud": fila[15],
        "fecha_registro": fila[16],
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
                SELECT dp.rol, p.nombre_completo, dp.designacion_original,
                       dp.id_persona
                FROM documento_personas dp
                INNER JOIN personas p ON p.id_persona = dp.id_persona
                WHERE dp.id_documento = %s
                ORDER BY dp.orden
                """,
                (id_documento,),
            )

            for rol, nombre, designacion, id_persona in cursor.fetchall():

                clave = rol.lower()

                if not documento.get(clave + "_original"):

                    documento[clave + "_original"] = nombre
                    documento[clave + "_designacion"] = designacion

                    # IDENTIDAD DE LA PERSONA:
                    # al guardar se ACTUALIZA esta persona en lugar de crear
                    # otra cuando el usuario cambia el formato del nombre
                    # (CORONADO FLORES ROGER MARCELO ->
                    # ROGER MARCELO CORONADO FLORES).
                    documento[clave + "_id_persona"] = str(id_persona)
                    documento[clave + "_nombre_registrado"] = nombre or ""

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
        "autor_id_persona",
        "tutor_id_persona",
        "asesor_id_persona",
        "revisor_id_persona",
        "autor_nombre_registrado",
        "tutor_nombre_registrado",
        "asesor_nombre_registrado",
        "revisor_nombre_registrado",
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

    # ------------------------------------------------------------------------
    # AÑO DE PUBLICACIÓN.
    #
    # El año es un CAMPO DE BÚSQUEDA: el diseño lo incluye en la prioridad 7
    # del texto combinado, de modo que buscar "2023" recupera los trabajos
    # de ese año.
    #
    # DEFECTO CORREGIDO (sprint 05):
    #   _calcular_campos_derivados no incluía el año en el diccionario de
    #   campos, así que construir_texto_busqueda_combinado nunca lo recibía
    #   y el año quedaba FUERA del índice. Buscar un año devolvía cero
    #   resultados aunque existieran trabajos de ese año.
    #
    #   Se agrega aquí, como TEXTO, para que la normalización lo trate igual
    #   que cualquier otro término ("2024" se conserva como "2024").
    # ------------------------------------------------------------------------

    anio = datos.get("anio_publicacion")

    if anio not in (None, ""):
        campos_texto["anio_publicacion"] = str(anio)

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


def guardar_documento(datos, id_documento=None, origen_registro=None):
    """
    Inserta o actualiza un documento con sus personas.

    ENTRADA:
        datos: diccionario con los campos del formulario.
        id_documento: si se proporciona, se actualiza ese documento;
                      si es None, se inserta uno nuevo.
        origen_registro: MANUAL, PDF o EXCEL. Si no se indica, se usa
                         MANUAL al crear y se conserva el existente al
                         modificar.

    SALIDA:
        Tupla (id_documento, errores):
            id_documento: identificador del documento guardado.
            errores: lista de mensajes de validación.

    DETECCIÓN DE DUPLICADOS:
        Antes de insertar se comprueba el hash del archivo y el código de
        biblioteca (ver apps/documentos/duplicados.py). Si coinciden con
        otro documento, se rechaza la inserción. Los índices únicos de la
        base de datos son la segunda defensa ante dos guardados
        simultáneos.
    """

    from apps.documentos.duplicados import (
        calcular_estado_completitud,
        calcular_hash_archivo,
        calcular_huella_metadatos,
        extraer_codigo_de_nombre_archivo,
        normalizar_codigo_biblioteca,
    )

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

    # ------------------------------------------------------------------------
    # CÓDIGO DE BIBLIOTECA.
    #
    # Se toma del campo codigo_biblioteca_original si el usuario lo
    # escribió; en caso contrario, del nombre del archivo PDF.
    # ------------------------------------------------------------------------

    codigo_original = (
        (datos.get("codigo_biblioteca_original") or "").strip()
    )

    if not codigo_original:
        codigo_original, codigo_normalizado = extraer_codigo_de_nombre_archivo(
            datos.get("nombre_archivo_original")
        )
    else:
        codigo_normalizado = normalizar_codigo_biblioteca(codigo_original)

    # ------------------------------------------------------------------------
    # HASH DEL ARCHIVO Y HUELLA DE METADATOS.
    # ------------------------------------------------------------------------

    hash_archivo = calcular_hash_archivo(datos.get("ruta_archivo"))

    huella = calcular_huella_metadatos(
        titulo,
        datos.get("autor_original"),
        anio,
    )

    derivados = _calcular_campos_derivados(datos)

    # ------------------------------------------------------------------------
    # ESTADO DE COMPLETITUD.
    #
    # Un documento sin archivo (importado desde Excel) queda INCOMPLETO.
    # ------------------------------------------------------------------------

    tiene_archivo = bool(
        datos.get("ruta_archivo")
        and (datos.get("nombre_archivo_original") or "").strip()
    )

    derivados["hash_sha256"] = hash_archivo
    derivados["huella_metadatos"] = huella
    derivados["codigo_biblioteca_original"] = codigo_original or None
    derivados["codigo_biblioteca_normalizado"] = codigo_normalizado or None
    derivados["estado_completitud"] = calcular_estado_completitud(
        datos,
        tiene_archivo,
    )
    derivados["fecha_hora_ultima_actualizacion"] = datetime.now(timezone.utc)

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
        "codigo_biblioteca_original",
        "codigo_biblioteca_normalizado",
        "hash_sha256",
        "huella_metadatos",
        "estado_completitud",
        "estado_registro",
        "finalidad_academica_original",
        "ubicacion_original",
        "requiere_revision_manual",
        "observaciones_procesamiento",
        "fecha_hora_ultima_actualizacion",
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

    try:

        with conexion_bd() as conexion:

            with conexion.cursor() as cursor:

                if id_documento is None:

                    # --------------------------------------------------------
                    # Comprobación previa de duplicados en otro documento.
                    # --------------------------------------------------------

                    if hash_archivo or codigo_normalizado:

                        cursor.execute(
                            """
                            SELECT id_documento, titulo_original
                            FROM documentos
                            WHERE (
                                hash_sha256 = %s
                                AND %s::char(64) IS NOT NULL
                            )
                            OR (
                                codigo_biblioteca_normalizado = %s
                                AND %s::varchar(200) IS NOT NULL
                            )
                            LIMIT 1
                            """,
                            (
                                hash_archivo, hash_archivo,
                                codigo_normalizado, codigo_normalizado,
                            ),
                        )

                        existente = cursor.fetchone()

                        if existente:
                            return None, [
                                "El trabajo ya existe en el repositorio "
                                f"(id {existente[0]}: {existente[1]}). "
                                "Abra su registro para modificarlo o "
                                "completarlo, sin crear uno nuevo."
                            ]

                    marcadores = ", ".join(["%s"] * len(columnas))

                    cursor.execute(
                        f"""
                        INSERT INTO documentos (
                            {', '.join(columnas)},
                            origen_registro
                        )
                        VALUES ({marcadores}, %s)
                        RETURNING id_documento
                        """,
                        tuple(valores) + (origen_registro or "MANUAL",),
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

    except Exception as error:

        # ----------------------------------------------------------------
        # Violación de los índices únicos de duplicados.
        #
        # Ocurre si dos peticiones guardan el mismo documento a la vez:
        # la comprobación previa de ambas pasó, pero la inserción de la
        # segunda choca con el índice único.
        # ----------------------------------------------------------------

        texto_error = str(error).lower()

        if "uq_documentos_hash_sha256" in texto_error:
            return None, [
                "Ya existe un documento con el mismo archivo PDF."
            ]

        if "uq_documentos_codigo_biblioteca" in texto_error:
            return None, [
                "Ya existe un documento con el mismo código de biblioteca."
            ]

        raise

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

        # ----------------------------------------------------------------
        # DETECCIÓN DE LA VIOLACIÓN DE CLAVE FORÁNEA.
        #
        # El mensaje de PostgreSQL depende del idioma configurado en el
        # servidor (lc_messages). En español dice "viola la llave foránea";
        # en inglés, "violates foreign key constraint". Si solo se
        # buscaba "foreign key", en un servidor en español la excepción
        # no se traducía a un ValueError y Flask devolvía un error 500
        # en lugar de un mensaje al usuario.
        #
        # Se comprueban las dos formas y también el código SQLSTATE 23503
        # (foreign_key_violation), que es independiente del idioma.
        # ----------------------------------------------------------------

        mensaje = str(error).lower()

        es_clave_foranea = (
            "foreign key" in mensaje
            or "llave foránea" in mensaje
            or "llave foranea" in mensaje
            or "clave foránea" in mensaje
            or "clave foranea" in mensaje
            or getattr(error, "sqlstate", None) == "23503"
        )

        if es_clave_foranea:
            raise ValueError(
                "No se puede eliminar el documento porque tiene resultados "
                "de búsqueda o evaluaciones de relevancia asociados. "
                "Considere cambiar su estado a OBSERVADO."
            ) from error

        raise
