"""
Señales de duplicado para importación masiva desde Excel.

El importador recibe listados que se solapan (Ange, Alejandro, Rosario,
Gisel, Master 2017, los de 2026 en fotos, etc.). Un mismo trabajo puede
aparecer en varios con un código de biblioteca distinto o sin código.

Este módulo NO decide: sólo calcula señales. La decisión de si dos filas
son el mismo trabajo se toma en el importador (ver puntaje_similitud).

SEÑALES:
    - código de biblioteca normalizado y coincidencia por número.
    - título normalizado (sin tildes, sin signos, sin stopwords).
    - apellidos del autor principal normalizados.
    - año.
    - similitud de títulos (SequenceMatcher sobre el título normalizado).

Uso típico:
    from apps.documentos.coincidencias_excel import comparar_filas, clave_codigo
"""

import re
import unicodedata
from difflib import SequenceMatcher

from apps.documentos.nombres import normalizar_nombre


# ============================================================
# 1. NORMALIZADORES
# ============================================================

STOPWORDS_TITULO = {
    "de", "del", "la", "las", "el", "los", "en", "para", "por", "con",
    "un", "una", "unos", "unas", "y", "o", "a", "al", "su", "sus",
    "que", "como", "sobre", "se", "the", "of", "and", "in", "for", "to",
}

# "IA" -> "inteligencia artificial"? No: se normaliza la sigla al mismo
# token en ambos lados, así títulos con sigla y sin ella no coinciden.
# Pero sí se unifican separadores y mayúsculas.


def sin_tildes(texto):
    """Devuelve el texto sin acentos, en minúsculas."""
    if not texto:
        return ""
    descompuesto = unicodedata.normalize("NFD", str(texto))
    sin_marcas = "".join(c for c in descompuesto if unicodedata.category(c) != "Mn")
    return sin_marcas.lower()


def normalizar_titulo(texto):
    """
    Normaliza un título para comparar.

    ENTRADA:  'Sistema de Gestión Académica (SGA) - 2020'
    SALIDA:   'sistema gestion academica sga'

    Se eliminan signos, stopwords y palabras de una sola letra, y se
    conservan las siglas entre paréntesis (son distintivas).
    """
    limpio = sin_tildes(texto)
    limpio = limpio.replace("ñ", "n")
    limpio = re.sub(r"[^a-z0-9]+", " ", limpio)
    tokens = [t for t in limpio.split() if len(t) > 1 and t not in STOPWORDS_TITULO]
    return " ".join(tokens)


def clave_codigo(texto):
    """
    Clave numérica del código de biblioteca.

    ENTRADA:  'T.1526', 'T-1526', 'TM.2615', 'PG.1316', 't 1526'
    SALIDA:   '1526'

    El prefijo (T, TM, PG, TD, ...) NO se usa como parte de la clave:
    la biblioteca reutiliza números con prefijos distintos y el mismo
    trabajo puede haberse citado como TM-2615 y como T.2615.
    """
    if not texto:
        return ""
    limpio = sin_tildes(texto).upper()
    match = re.search(r"\d{1,5}", limpio)
    return match.group(0).lstrip("0") if match else ""


def apellidos_autor(texto):
    """
    Primer apellido del autor principal, sin tildes.

    ENTRADA:  'Choque Aspiazu, Guillermo ; Flores Morales, Rosa'
    SALIDA:   'choque'

    Se usa normalizar_nombre, que ya ordena el nombre y separa autores.
    """
    if not texto:
        return ""
    try:
        personas = normalizar_nombre(texto)
    except Exception:
        return ""
    if not personas:
        return ""
    principal = personas[0] if isinstance(personas, list) else personas
    nombre = principal.get("nombre_completo") if isinstance(principal, dict) else str(principal)
    tokens = sin_tildes(nombre).replace("ñ", "n").split()
    return tokens[0] if tokens else ""


# ============================================================
# 2. SEÑALES DE COMPARACIÓN
# ============================================================


def similitud_titulos(titulo_a, titulo_b):
    """
    Similitud entre dos títulos normalizados, 0.0 a 1.0.
    """
    a = normalizar_titulo(titulo_a)
    b = normalizar_titulo(titulo_b)
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a, b).ratio()


def comparar_filas(fila_a, fila_b):
    """
    Compara dos filas de importación.

    ENTRADA:
        fila_a, fila_b: diccionarios con al menos las claves
            codigo_biblioteca / titulo / anio / autor (pueden faltar).

    SALIDA: diccionario con las señales y 'puntaje'

        codigo_igual    -> True si comparten clave numérica de código.
        titulo_igual    -> True si los títulos normalizados son idénticos.
        similitud       -> 0.0 a 1.0 de los títulos normalizados.
        apellido_igual  -> True si el primer apellido del autor coincide.
        anio_igual      -> True si el año coincide (o falta en ambos).

    CRITERIOS:
        - Un código distinto NO impide que sea el mismo trabajo: la
          biblioteca recodificó los antiguos.
        - El año se usa como refuerzo, no como exclusión.
    """
    codigo_a = clave_codigo(fila_a.get("codigo_biblioteca"))
    codigo_b = clave_codigo(fila_b.get("codigo_biblioteca"))

    similitud = similitud_titulos(fila_a.get("titulo"), fila_b.get("titulo"))
    apellido_a = apellidos_autor(fila_a.get("autor"))
    apellido_b = apellidos_autor(fila_b.get("autor"))

    anio_a = str(fila_a.get("anio") or "").strip()
    anio_b = str(fila_b.get("anio") or "").strip()

    return {
        "codigo_igual": bool(codigo_a and codigo_a == codigo_b),
        "titulo_igual": similitud >= 0.94,
        "similitud": round(similitud, 3),
        "apellido_igual": bool(apellido_a and apellido_a == apellido_b),
        "anio_igual": (not anio_a or not anio_b or anio_a == anio_b),
    }


def es_duplicado_problable(senales):
    """
    Convierte señales en veredicto (sólo para reportes).

    DUPLICADO seguro:
        título normalizado idéntico, o similitud >= 0.94.
        código igual y apellido igual.

    DUPLICADO probable:
        similitud >= 0.84 con apellido igual.

    NO es duplicado:
        cualquier otro caso.

    El importador usa estos umbrales para fusionar; el reporte los usa
    para avisar al usuario de lo que se agrupó.
    """
    if senales["titulo_igual"]:
        return "DUPLICADO"
    if senales["codigo_igual"] and senales["apellido_igual"]:
        return "DUPLICADO"
    if senales["similitud"] >= 0.84 and senales["apellido_igual"]:
        return "DUPLICADO"
    return "DISTINTO"
