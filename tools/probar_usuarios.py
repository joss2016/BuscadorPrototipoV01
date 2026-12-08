"""
Prueba manual del registro de usuarios y de la anonimización.

Crea tres usuarios (dos anónimos y uno registrado), verifica los
identificadores generados y limpia los registros de prueba.
"""

import sys
from pathlib import Path

RUTA_PROYECTO = Path(__file__).resolve().parents[1]

if str(RUTA_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RUTA_PROYECTO))

from apps.db import conexion_bd
from apps.usuarios.repositorio_usuarios import (
    registrar_usuario,
    obtener_usuario,
    iniciar_sesion,
    validar_datos_registro,
)


def limpiar_usuarios_de_prueba():
    """Elimina los usuarios creados por esta prueba."""

    with conexion_bd() as conexion:
        with conexion.cursor() as cursor:
            cursor.execute(
                """
                DELETE FROM sesiones_usuario
                WHERE id_usuario IN (
                    SELECT id_usuario FROM usuarios
                    WHERE nombre_visible LIKE 'anonimo%'
                       OR nombre_visible = 'Prueba de Registro'
                )
                """
            )
            cursor.execute(
                """
                DELETE FROM usuarios
                WHERE nombre_visible LIKE 'anonimo%'
                   OR nombre_visible = 'Prueba de Registro'
                """
            )


limpiar_usuarios_de_prueba()

print("=" * 70)
print("PRUEBA DE REGISTRO DE USUARIOS")
print("=" * 70)

# 1. Usuario completamente anónimo.
anonimo_1, errores = registrar_usuario()
print("\n1. Registro sin datos:", anonimo_1, "errores:", errores)

# 2. Segundo anónimo: debe generar anonimo002.
anonimo_2, errores = registrar_usuario()
print("2. Segundo registro sin datos:", anonimo_2, "errores:", errores)

# 3. Usuario registrado.
registrado, errores = registrar_usuario(
    nombre_completo="Prueba de Registro",
    correo_electronico="prueba@umsa.bo",
    numero_celular="71234567",
)
print("3. Registro con datos:", registrado, "errores:", errores)

# 4. Correo inválido.
_, errores = validar_datos_registro("", "correo-invalido", "")
print("4. Validación de correo inválido:", errores)

# 5. Celular demasiado corto.
_, errores = validar_datos_registro("", "", "12")
print("5. Validación de celular corto:", errores)

# 6. Sesión de usuario.
sesion = iniciar_sesion(
    anonimo_1["id_usuario"],
    "sesion-de-prueba-001",
    direccion_ip="127.0.0.1",
    agente_usuario="prueba manual",
)
print("6. Sesión creada:", sesion)

# 7. Recuperar el usuario.
print("7. Usuario recuperado:", obtener_usuario(anonimo_1["id_usuario"]))

print("\nVerificación de identificadores:")
assert anonimo_1["nombre_visible"].startswith("anonimo"), anonimo_1
assert anonimo_2["nombre_visible"].startswith("anonimo"), anonimo_2
assert anonimo_1["tipo_usuario"] == "ANONIMO"
assert registrado["tipo_usuario"] == "REGISTRADO"
assert anonimo_1["nombre_visible"] != anonimo_2["nombre_visible"]
print("  Todas las aserciones se cumplieron.")

# Limpieza.
limpiar_usuarios_de_prueba()
print("\nUsuarios de prueba eliminados.")

print("=" * 70)
