"""
===============================================================================
PROYECTO: Prototipo de búsqueda de trabajos de grado
SISTEMA: Comparación de los métodos Booleano, TF-IDF y BM25

ARCHIVO: apps/documentos/nombres.py
MÓDULO: Normalización y separación de nombres de personas
VERSIÓN: 1.0
FECHA: 12/12/2026

DESCRIPCIÓN:
    Convierte los nombres tal como aparecen en los listados de la
    biblioteca en una forma canónica y uniforme, y separa los casos de
    varios autores en una misma celda.

PROBLEMA QUE RESUELVE:

    Los listados usan formatos muy variados. Ejemplos reales tomados de
    doc_tesis/ListadosTesis:

        AUTOR (con coma, apellidos primero):
            "Loayza Crespo, Eleazar Ramiro"
            "Felipez Andrade, Jhonny Roberto"
            "Mendoza Gonzales, John Erick"

        TUTOR (sin coma, nombres primero):
            "Franz Cuevas Quiroz"
            "Fátima Consuelo Dolz de Moreno"

        VARIOS AUTORES (separados por punto y coma):
            "Choque Aspiazu, Guillermo ; Flores Morales, Rosa"

        VARIOS AUTORES (separados por ampersand):
            "Choque Aspiazu, Guillermo & Flores Morales, Rosa"

        NOMBRE ABREVIADO:
            "Choque Aspiazu, Guillermo I."

        NOMBRE SIN SEGUNDO NOMBRE:
            "Cuevas Quiroz, Franz"   (el mismo docente que
                                      "Franz Cuevas Quiroz")

FORMATO CANÓNICO DE SALIDA:

    "Nombres ApellidoPaterno ApellidoMaterno"

        "Loayza Crespo, Eleazar Ramiro"
            -> "Eleazar Ramiro Loayza Crespo"

        "Franz Cuevas Quiroz"
            -> "Franz Cuevas Quiroz"

        "Fátima Consuelo Dolz de Moreno"
            -> "Fátima Consuelo Dolz de Moreno"   (conserva la partícula)

ESTRATEGIA DE CONVERSIÓN:

    CASO A. La celda contiene una coma.
        La coma marca el límite: lo que está a la izquierda son los
        APELLIDOS y lo que está a la derecha son los NOMBRES.
        Se reordena: nombres + apellidos.

    CASO B. La celda NO contiene coma.
        No hay marca explícita. Se asume el formato "Nombres Apellidos"
        (que es el que usan las columnas de tutor y revisor) y se
        conserva tal cual, solo limpiando espacios.

    Esta heurística es la única posible sin un diccionario de apellidos.
    Debe declararse en la tesis.

SEPARACIÓN DE VARIOS AUTORES:

    Se reconoce como separador, en este orden:
        " ; "   (punto y coma con espacios)
        ";"     (punto y coma)
        " & "   (ampersand)
        "&"     (ampersand)

    NO se usa la coma como separador de personas, porque la coma ya
    separa apellidos de nombres dentro de un mismo nombre.

    Resultado: "Choque Aspiazu, Guillermo ; Flores Morales, Rosa"
        -> ["Guillermo Choque Aspiazu", "Rosa Flores Morales"]

LIMPIEZA DE PREFIJOS ACADÉMICOS:

    Se eliminan al inicio: Lic., Ing., Dr., Dra., M.Sc., Ph.D., Mag.,
    Univ. Los listados los incluyen de forma inconsistente.

LIMPIEZA DE COMODINES:

    Se reconoce como "sin persona" un conjunto de valores usados por la
    biblioteca para indicar ausencia: "Sin Revisor", "-", "P", "--",
    "Ninguno", "N/A", etc. Se devuelve lista vacía.

DEPENDENCIAS:
    - unicodedata, re: bibliotecas estándar.

IMPORTANTE:
    - No se inventan nombres ni se completan segundos nombres.
      Si el listado dice "Guillermo I. Choque Aspiazu", se conserva la
      inicial. Unificarlo con "Guillermo Isaac Choque Aspiazu" requiere
      un diccionario de docentes, que es una decisión aparte (ver
      apps/documentos/personas_docentes.py, pendiente).
    - La función devuelve también una CLAVE de comparación
      (nombre_normalizado) que sirve para detectar que dos variantes
      son la misma persona: "Guillermo I. Choque Aspiazu" y
      "Guillermo Choque Aspiazu" comparten apellidos, lo que permite
      agruparlos con una advertencia.
===============================================================================
"""

import re
import unicodedata


# ============================================================================
# 1. CONSTANTES
# ============================================================================

# Prefijos académicos que se eliminan del inicio del nombre.
# Se escriben normalizados (sin tildes) porque la comparación se hace
# sobre texto normalizado.
PREFIJOS_ACADEMICOS = (
    "licenciado", "licenciada", "lic",
    "ingeniero", "ingeniera", "ing",
    "doctor", "doctora", "dr", "dra",
    "magister", "mag",
    "msc", "m sc", "phd", "ph d", "ph",
    "univ", "universidad",
    "prof", "profesor", "profesora",
)

# Valores que la biblioteca usa para indicar que no hay persona.
COMODINES_SIN_PERSONA = frozenset({
    "sin revisor", "sin tutor", "sin asesor", "sin autor",
    "sin datos", "sin", "ninguno", "ninguna",
    "n a", "na", "n/a", "no", "p", "-", "--", "---",
    "", ".", "x", "xx",
})

# Partículas que forman parte del apellido y NO deben tratarse como
# nombres: "Dolz de Moreno", "de la Cruz", "del Castillo".
PARTICULAS_APELLIDO = frozenset({
    "de", "del", "la", "las", "los", "y", "van", "von", "da", "das", "dos",
})

# Separadores entre varias personas de una misma celda, en orden de
# prioridad. El punto y coma y el ampersand NO se usan dentro de un
# nombre, por lo que son separadores seguros.
SEPARADORES_PERSONAS = (
    re.compile(r"\s*;\s*"),
    re.compile(r"\s*&\s*"),
)

# Patrón de inicial: una sola letra seguida de punto.
PATRON_INICIAL = re.compile(r"\b([A-ZÁÉÍÓÚÜÑ])\.", re.IGNORECASE)


# ============================================================================
# 2. NORMALIZACIÓN BÁSICA
# ============================================================================

def quitar_tildes(texto):
    """
    Elimina las marcas diacríticas de un texto.

    ENTRADA:
        texto: cadena original.

    SALIDA:
        Cadena sin tildes ni diéresis.
    """

    if not texto:
        return ""

    descompuesto = unicodedata.normalize("NFD", str(texto))

    return "".join(
        caracter
        for caracter in descompuesto
        if unicodedata.category(caracter) != "Mn"
    )


def limpiar_espacios(texto):
    """
    Unifica espacios y elimina los extremos.

    ENTRADA:
        texto: cadena original.

    SALIDA:
        Cadena limpia.
    """

    if not texto:
        return ""

    return re.sub(r"\s+", " ", str(texto)).strip()


def quitar_prefijo_academico(nombre):
    """
    Elimina los prefijos académicos del inicio del nombre.

    ENTRADA:
        nombre: nombre tal como aparece, posiblemente con "Lic.", "Ing.".

    SALIDA:
        Nombre sin el prefijo.

    EJEMPLOS:
        "Lic. Juan Perez"     -> "Juan Perez"
        "Ing. María López"    -> "María López"
        "M.Sc. Pedro Rojas"   -> "Pedro Rojas"
        "Dr. Ing. Ana Soria"  -> "Ana Soria"   (prefijos encadenados)
    """

    limpio = limpiar_espacios(nombre)

    cambio = True

    while cambio and limpio:

        cambio = False

        # Se prueba con el nombre normalizado para comparar sin tildes,
        # pero se corta el texto ORIGINAL para no perder mayúsculas.
        normalizado = quitar_tildes(limpio).lower()

        # Los puntos internos del prefijo se ignoran: "M.Sc." se compara
        # como "msc" y "Ph.D." como "phd".
        sin_puntos = normalizado.replace(".", "")

        for prefijo in PREFIJOS_ACADEMICOS:

            prefijo_sin_puntos = prefijo.replace(".", "")

            if sin_puntos.startswith(prefijo_sin_puntos):

                # Longitud consumida en el texto ORIGINAL: se cuenta
                # hasta haber visto tantas letras como el prefijo.
                corte = 0
                letras = 0

                for indice, caracter in enumerate(limpio):

                    if caracter != ".":
                        letras += 1

                    if letras >= len(prefijo_sin_puntos):
                        corte = indice + 1
                        break

                resto = sin_puntos[len(prefijo_sin_puntos):]

                # Debe seguir un separador: espacio, punto o coma.
                if not resto or resto[0] in " .,;:":

                    limpio = limpio[corte:].lstrip(" .,;:")
                    limpio = limpiar_espacios(limpio)
                    cambio = True
                    break

    return limpio


def es_comodin(valor):
    """
    Determina si una celda indica ausencia de persona.

    ENTRADA:
        valor: contenido de la celda.

    SALIDA:
        True si es un comodín ("Sin Revisor", "-", "P", ...).
    """

    if valor is None:
        return True

    normalizado = quitar_tildes(limpiar_espacios(valor)).lower()

    return normalizado in COMODINES_SIN_PERSONA


# ============================================================================
# 3. SEPARACIÓN DE VARIAS PERSONAS
# ============================================================================

def separar_personas(celda):
    """
    Divide una celda con varios nombres en una lista.

    ENTRADA:
        celda: contenido de la celda, por ejemplo
               "Choque Aspiazu, Guillermo ; Flores Morales, Rosa".

    SALIDA:
        Lista de cadenas, una por persona.

    CRITERIOS:
        - Se separa por punto y coma y por ampersand.
        - NO se separa por coma: la coma marca "Apellidos, Nombres".
        - Se descartan los fragmentos vacíos y los comodines.
    """

    if celda is None:
        return []

    texto = limpiar_espacios(celda)

    if not texto or es_comodin(texto):
        return []

    # Normalizar el separador "y" entre personas solo si está rodeado de
    # espacios y hay comas alrededor. Se evita porque "y" puede formar
    # parte de un apellido compuesto ("Pérez y Fernández").
    fragmentos = [texto]

    for patron in SEPARADORES_PERSONAS:

        nuevos = []

        for fragmento in fragmentos:
            nuevos.extend(patron.split(fragmento))

        fragmentos = nuevos

    return [
        limpiar_espacios(fragmento)
        for fragmento in fragmentos
        if fragmento and not es_comodin(fragmento)
    ]


# ============================================================================
# 4. CONVERSIÓN AL FORMATO CANÓNICO
# ============================================================================

def convertir_a_formato_canonico(nombre):
    """
    Convierte un nombre al formato "Nombres Apellidos".

    ENTRADA:
        nombre: nombre en cualquier formato de los listados.

    SALIDA:
        Nombre en formato "Nombres ApellidoPaterno ApellidoMaterno".

    REGLAS:
        - Si contiene coma: lo de la izquierda son apellidos y lo de la
          derecha, nombres. Se reordena.
        - Si no contiene coma: se conserva el orden, que corresponde a
          "Nombres Apellidos" (columnas de tutor y revisor).
        - Se eliminan los prefijos académicos.

    EJEMPLOS:
        "Loayza Crespo, Eleazar Ramiro"  -> "Eleazar Ramiro Loayza Crespo"
        "Franz Cuevas Quiroz"            -> "Franz Cuevas Quiroz"
        "Cuevas Quiroz, Franz"           -> "Franz Cuevas Quiroz"
        "Mendoza Gonzales, John Erick"   -> "John Erick Mendoza Gonzales"
    """

    limpio = quitar_prefijo_academico(nombre)

    if not limpio:
        return ""

    if "," not in limpio:
        return limpiar_espacios(limpio)

    # Solo la PRIMERA coma marca el límite. Si hubiera más, se conservan
    # en la parte de los nombres (casos raros de listados).
    apellidos, nombres = limpio.split(",", 1)

    apellidos = limpiar_espacios(apellidos)
    nombres = limpiar_espacios(nombres)

    if not apellidos:
        return nombres

    if not nombres:
        return apellidos

    return limpiar_espacios(f"{nombres} {apellidos}")


def procesar_celda_personas(celda):
    """
    Procesa una celda completa y devuelve los nombres canónicos.

    ENTRADA:
        celda: contenido de la celda de autor, tutor, revisor o asesor.

    SALIDA:
        Lista de nombres en formato canónico.

    EJEMPLO:
        "Choque Aspiazu, Guillermo ; Flores Morales, Rosa"
        -> ["Guillermo Choque Aspiazu", "Rosa Flores Morales"]
    """

    return [
        convertir_a_formato_canonico(persona)
        for persona in separar_personas(celda)
        if convertir_a_formato_canonico(persona)
    ]


# ============================================================================
# 5. CLAVE DE COMPARACIÓN Y VARIANTES
# ============================================================================

def construir_clave_nombre(nombre):
    """
    Construye una clave para comparar nombres y detectar variantes.

    ENTRADA:
        nombre: nombre en cualquier formato.

    SALIDA:
        Cadena normalizada en minúsculas, sin tildes ni puntuación.

    USO:
        "Guillermo I. Choque Aspiazu" y "Guillermo Choque Aspiazu"
        producen claves distintas, pero comparten los APELLIDOS, lo que
        permite detectarlas como posibles variantes de la misma persona.
    """

    canonico = convertir_a_formato_canonico(nombre)

    if not canonico:
        return ""

    normalizado = quitar_tildes(canonico).lower()

    normalizado = re.sub(r"[^a-z0-9 ]+", " ", normalizado)

    return limpiar_espacios(normalizado)


def obtener_apellidos(nombre):
    """
    Extrae los apellidos de un nombre canónico.

    ENTRADA:
        nombre: nombre en formato "Nombres Apellidos".

    SALIDA:
        Cadena con los apellidos.

    CRITERIOS:
        Se toman las dos últimas palabras, salvo que la penúltima sea una
        partícula ("de", "del", "la"), en cuyo caso se incluye.
    """

    canonico = convertir_a_formato_canonico(nombre)

    palabras = canonico.split()

    if len(palabras) <= 2:
        return canonico

    # Se parte de las dos últimas palabras y se retrocede mientras la
    # palabra anterior sea una partícula o mientras la palabra en la
    # posición de inicio sea una partícula.
    #   "Fatima Consuelo Dolz de Moreno"
    #        inicio = 3 -> "de" es partícula -> inicio = 2 -> "Dolz de Moreno"
    inicio = len(palabras) - 2

    while inicio > 0 and quitar_tildes(
        palabras[inicio]
    ).lower() in PARTICULAS_APELLIDO:
        inicio -= 1

    return " ".join(palabras[inicio:])


def obtener_nombres_de_pila(nombre):
    """
    Extrae los nombres de pila de un nombre canónico.

    ENTRADA:
        nombre: nombre en formato "Nombres Apellidos".

    SALIDA:
        Cadena con los nombres.
    """

    canonico = convertir_a_formato_canonico(nombre)

    apellidos = obtener_apellidos(canonico)

    if not apellidos or not canonico.endswith(apellidos):
        return ""

    return limpiar_espacios(canonico[: -len(apellidos)])


def expandir_iniciales(nombre):
    """
    Convierte las iniciales con punto en palabras completas posibles.

    ENTRADA:
        nombre: nombre con iniciales, por ejemplo "Guillermo I. Choque".

    SALIDA:
        Tupla (nombre_sin_iniciales, lista_de_iniciales).

    USO:
        Permite comparar "Guillermo I. Choque Aspiazu" con
        "Guillermo Isaac Choque Aspiazu" sabiendo qué inicial falta.
    """

    canonico = convertir_a_formato_canonico(nombre)

    iniciales = PATRON_INICIAL.findall(canonico)

    sin_iniciales = PATRON_INICIAL.sub("", canonico)

    return limpiar_espacios(sin_iniciales), iniciales


def son_posible_misma_persona(nombre_a, nombre_b):
    """
    Estima si dos nombres podrían referirse a la misma persona.

    ENTRADA:
        nombre_a, nombre_b: nombres en cualquier formato.

    SALIDA:
        True si comparten los apellidos y los nombres son compatibles.

    CRITERIOS (conservadores):
        1. Los apellidos deben coincidir exactamente (normalizados).
        2. Los nombres deben coincidir, o uno debe ser prefijo del otro,
           o el que tiene iniciales debe ser compatible con el completo.

    ADVERTENCIA:
        Devuelve True también en casos dudosos, para que el usuario
        confirme. No se usa para fusionar automáticamente.
    """

    apellidos_a = quitar_tildes(obtener_apellidos(nombre_a)).lower()
    apellidos_b = quitar_tildes(obtener_apellidos(nombre_b)).lower()

    if not apellidos_a or apellidos_a != apellidos_b:
        return False

    nombres_a, iniciales_a = expandir_iniciales(nombre_a)
    nombres_b, iniciales_b = expandir_iniciales(nombre_b)

    pila_a = quitar_tildes(obtener_nombres_de_pila(nombres_a)).lower()
    pila_b = quitar_tildes(obtener_nombres_de_pila(nombres_b)).lower()

    if pila_a == pila_b:
        return True

    # Uno es prefijo del otro: "Guillermo" vs "Guillermo Isaac".
    if pila_a.startswith(pila_b) or pila_b.startswith(pila_a):
        return True

    # Iniciales compatibles: se comprueba que cada inicial corresponda a
    # una palabra del otro nombre.
    for iniciales, otro in ((iniciales_a, pila_b), (iniciales_b, pila_a)):

        for inicial in iniciales:

            if not any(
                palabra.startswith(inicial.lower())
                for palabra in otro.split()
            ):
                return False

        if iniciales:
            return True

    return False


def normalizar_nombre(celda):
    """
    Normaliza una celda de persona a una lista de diccionarios.

    COMPATIBILIDAD:
        coincidencias_excel.apellidos_autor() espera esta función y
        acepta tanto una lista de dicts como de cadenas. Se devuelve
        una lista de dicts con las mismas claves que usa esa función.

    ENTRADA:
        celda: contenido de la celda de autor, tutor, revisor o asesor.

    SALIDA:
        Lista de {"nombre_completo", "nombre_invertido", "apellidos",
        "nombres"}, una entrada por persona detectada.

    EJEMPLO:
        "Choque Aspiazu, Guillermo ; Flores Morales, Rosa" ->
            [{"nombre_completo": "Guillermo Choque Aspiazu", ...},
             {"nombre_completo": "Rosa Flores Morales", ...}]
    """

    personas = []

    for canonico in procesar_celda_personas(celda):

        apellidos = obtener_apellidos(canonico)

        nombres = limpiar_espacios(canonico[: -len(apellidos)]) if apellidos else ""

        personas.append(
            {
                "nombre_completo": canonico,
                "nombre_invertido": (
                    f"{apellidos}, {nombres}" if apellidos and nombres else canonico
                ),
                "apellidos": apellidos,
                "nombres": nombres,
            }
        )

    return personas
