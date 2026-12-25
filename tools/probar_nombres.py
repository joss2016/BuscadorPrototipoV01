"""
Prueba del módulo de nombres con los casos reales de los listados.

Incluye los ejemplos que el cliente describió y los casos observados en
doc_tesis/ListadosTesis (Excel y fotos).

Cada caso indica el resultado esperado. Si alguno falla, se muestra el
valor real obtenido.
"""

import sys
from pathlib import Path

RUTA_PROYECTO = Path(__file__).resolve().parents[1]

if str(RUTA_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RUTA_PROYECTO))

from apps.documentos.nombres import (
    convertir_a_formato_canonico,
    construir_clave_nombre,
    es_comodin,
    obtener_apellidos,
    obtener_nombres_de_pila,
    procesar_celda_personas,
    quitar_prefijo_academico,
    separar_personas,
    son_posible_misma_persona,
)


CASOS_CONVERSION = [
    # (entrada, esperado)
    ("Loayza Crespo, Eleazar Ramiro", "Eleazar Ramiro Loayza Crespo"),
    ("Felipez Andrade, Jhonny Roberto", "Jhonny Roberto Felipez Andrade"),
    ("Mendoza Gonzales, John Erick", "John Erick Mendoza Gonzales"),
    ("Cuevas Quiroz, Franz", "Franz Cuevas Quiroz"),
    ("Choque Aspiazu, Guillermo", "Guillermo Choque Aspiazu"),
    ("Choque Aspiazu, Guillermo Isaac", "Guillermo Isaac Choque Aspiazu"),
    ("Choque Aspiazu, Guillermo I.", "Guillermo I. Choque Aspiazu"),
    ("Flores Morales, Rosa", "Rosa Flores Morales"),
    # Sin coma: el formato ya es "Nombres Apellidos".
    ("Franz Cuevas Quiroz", "Franz Cuevas Quiroz"),
    ("Carla Mendoza Ríos", "Carla Mendoza Ríos"),
    ("Fátima Consuelo Dolz de Moreno", "Fátima Consuelo Dolz de Moreno"),
    ("Juan Carlos Quispe Mamani", "Juan Carlos Quispe Mamani"),
    # Con prefijos académicos.
    ("Lic. Juan Pérez López", "Juan Pérez López"),
    ("Ing. María López Fernández", "María López Fernández"),
    ("M.Sc. Pedro Rojas", "Pedro Rojas"),
    ("Dr. Ing. Ana Soria", "Ana Soria"),
    ("Licenciada Carla Mendoza", "Carla Mendoza"),
]


CASOS_CELDAS = [
    (
        "Choque Aspiazu, Guillermo ; Flores Morales, Rosa",
        ["Guillermo Choque Aspiazu", "Rosa Flores Morales"],
    ),
    (
        "Choque Aspiazu, Guillermo & Flores Morales, Rosa",
        ["Guillermo Choque Aspiazu", "Rosa Flores Morales"],
    ),
    (
        "Loayza Crespo, Eleazar Ramiro ; Mitre Huayta, Sebastian Mauricio",
        ["Eleazar Ramiro Loayza Crespo", "Sebastian Mauricio Mitre Huayta"],
    ),
    (
        "Lic. Juan Pérez ; Ing. María López & Pedro Rojas",
        ["Juan Pérez", "María López", "Pedro Rojas"],
    ),
    (
        "Franz Cuevas Quiroz",
        ["Franz Cuevas Quiroz"],
    ),
    (
        "Sin Revisor",
        [],
    ),
    (
        "-",
        [],
    ),
    (
        "P",
        [],
    ),
    (
        "",
        [],
    ),
]


CASOS_VARIANTES = [
    # (nombre_a, nombre_b, esperado_que_sean_la_misma_persona)
    ("Guillermo Isaac Choque Aspiazu", "Guillermo Choque Aspiazu", True),
    ("Guillermo Isaac Choque Aspiazu", "Guillermo I. Choque Aspiazu", True),
    ("Choque Aspiazu, Guillermo", "Guillermo I. Choque Aspiazu", True),
    ("Cuevas Quiroz, Franz", "Franz Cuevas Quiroz", True),
    ("Guillermo Choque Aspiazu", "Rosa Flores Morales", False),
    ("Juan Pérez", "Juan Pérez López", False),
]


def main():
    """Ejecuta todas las comprobaciones."""

    fallos = 0

    print("=" * 78)
    print("1. CONVERSIÓN AL FORMATO CANÓNICO")
    print("=" * 78)

    for entrada, esperado in CASOS_CONVERSION:

        obtenido = convertir_a_formato_canonico(entrada)

        estado = "OK" if obtenido == esperado else "FALLO"

        if obtenido != esperado:
            fallos += 1

        print(f"  [{estado}] {entrada!r}")
        print(f"         -> {obtenido!r}")

        if obtenido != esperado:
            print(f"         ESPERADO: {esperado!r}")

    print("\n" + "=" * 78)
    print("2. SEPARACIÓN DE VARIOS AUTORES")
    print("=" * 78)

    for entrada, esperado in CASOS_CELDAS:

        obtenido = procesar_celda_personas(entrada)

        estado = "OK" if obtenido == esperado else "FALLO"

        if obtenido != esperado:
            fallos += 1

        print(f"  [{estado}] {entrada!r}")
        print(f"         -> {obtenido}")

        if obtenido != esperado:
            print(f"         ESPERADO: {esperado}")

    print("\n" + "=" * 78)
    print("3. DETECCIÓN DE VARIANTES DE LA MISMA PERSONA")
    print("=" * 78)

    for nombre_a, nombre_b, esperado in CASOS_VARIANTES:

        obtenido = son_posible_misma_persona(nombre_a, nombre_b)

        estado = "OK" if obtenido == esperado else "FALLO"

        if obtenido != esperado:
            fallos += 1

        print(f"  [{estado}] {nombre_a!r} vs {nombre_b!r}")
        print(f"         -> misma persona: {obtenido} (esperado: {esperado})")

    print("\n" + "=" * 78)
    print("4. UTILIDADES")
    print("=" * 78)

    nombre = "Eleazar Ramiro Loayza Crespo"

    print(f"  Nombre: {nombre!r}")
    print(f"    apellidos: {obtener_apellidos(nombre)!r}")
    print(f"    nombres:   {obtener_nombres_de_pila(nombre)!r}")
    print(f"    clave:     {construir_clave_nombre(nombre)!r}")

    assert obtener_apellidos(nombre) == "Loayza Crespo"
    assert obtener_nombres_de_pila(nombre) == "Eleazar Ramiro"

    nombre_con_particula = "Fátima Consuelo Dolz de Moreno"

    print(f"\n  Nombre: {nombre_con_particula!r}")
    print(f"    apellidos: {obtener_apellidos(nombre_con_particula)!r}")

    assert obtener_apellidos(nombre_con_particula) == "Dolz de Moreno"

    print("\n  Prefijo académico encadenado:")
    print(f"    'Dr. Ing. Ana Soria' -> {quitar_prefijo_academico('Dr. Ing. Ana Soria')!r}")

    print("\n  Comodines:")
    for valor in ("Sin Revisor", "-", "P", "N/A", "Juan Pérez"):
        print(f"    {valor!r:16} es comodín: {es_comodin(valor)}")

    print("\n  Separación cruda:")
    for valor in (
        "A, B ; C, D",
        "A, B & C, D",
        "A, B",
    ):
        print(f"    {valor!r:16} -> {separar_personas(valor)}")

    print("\n" + "=" * 78)

    if fallos:
        print(f"RESULTADO: {fallos} FALLO(S)")
        sys.exit(1)

    print("TODAS LAS PRUEBAS PASARON")
    print("=" * 78)


if __name__ == "__main__":
    main()
