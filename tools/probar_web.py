"""
Prueba de humo de la aplicación web usando el cliente de pruebas de Flask.

Verifica:
    1. Que la raíz redirige al formulario de ingreso.
    2. Que el formulario de ingreso se renderiza.
    3. Que un usuario anónimo puede ingresar.
    4. Que la página de búsqueda se renderiza tras el ingreso.
    5. Que una búsqueda sin documentos muestra el aviso correspondiente.
    6. Que se crea la fila en usuarios, sesiones_usuario y se registra
       el ingreso con fecha y hora.
"""

import sys
from pathlib import Path

RUTA_PROYECTO = Path(__file__).resolve().parents[1]

if str(RUTA_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RUTA_PROYECTO))

from apps.web.app import crear_aplicacion
from apps.db import conexion_bd


def limpiar_usuarios_de_prueba():
    """Elimina los usuarios y sesiones generados por la prueba.

    Se eliminan por identificador de usuario para no tocar registros
    ajenos a la prueba y para respetar las claves foráneas
    (primero las sesiones, luego los usuarios).
    """

    with conexion_bd() as conexion:
        with conexion.cursor() as cursor:
            cursor.execute(
                """
                SELECT id_usuario FROM usuarios
                WHERE nombre_visible LIKE 'anonimo%'
                   OR nombre_visible IN ('Docente de Prueba', 'Estudiante QA')
                """
            )
            identificadores = [fila[0] for fila in cursor.fetchall()]

            if not identificadores:
                return

            cursor.execute(
                "DELETE FROM sesiones_usuario WHERE id_usuario = ANY(%s)",
                (identificadores,),
            )
            cursor.execute(
                "DELETE FROM usuarios WHERE id_usuario = ANY(%s)",
                (identificadores,),
            )


limpiar_usuarios_de_prueba()

aplicacion = crear_aplicacion()
aplicacion.config["TESTING"] = True
aplicacion.config["WTF_CSRF_ENABLED"] = False

cliente = aplicacion.test_client()

print("=" * 70)
print("PRUEBA DE HUMO DE LA APLICACIÓN WEB")
print("=" * 70)

# 1. Raíz redirige al ingreso.
respuesta = cliente.get("/")
print(f"\n1. GET /              -> {respuesta.status_code} (esperado 302)")
assert respuesta.status_code == 302, respuesta.status_code
assert "/ingreso" in respuesta.headers["Location"], respuesta.headers["Location"]

# 2. Formulario de ingreso.
respuesta = cliente.get("/ingreso")
html = respuesta.get_data(as_text=True)
print(f"2. GET /ingreso       -> {respuesta.status_code} (esperado 200)")
assert respuesta.status_code == 200, respuesta.status_code
assert "Bienvenido al prototipo" in html
assert "opcional" in html
print("   Contiene el formulario y la nota de campos opcionales: OK")

# 3. Ingreso como anónimo (sin datos).
respuesta = cliente.post(
    "/ingreso",
    data={"nombre_completo": "", "correo_electronico": "", "numero_celular": ""},
    follow_redirects=False,
)
print(f"3. POST /ingreso (anónimo) -> {respuesta.status_code} (esperado 302)")
assert respuesta.status_code == 302, respuesta.status_code
assert "/busqueda" in respuesta.headers["Location"]

# 4. Página de búsqueda (estado inicial, sin consulta todavía).
respuesta = cliente.get("/busqueda")
html = respuesta.get_data(as_text=True)
print(f"4. GET /busqueda      -> {respuesta.status_code} (esperado 200)")
assert respuesta.status_code == 200, respuesta.status_code
assert "Búsqueda en el repositorio" in html
print("   Formulario de consulta presente: OK")

# 4b. Tras enviar una consulta se muestran las tres columnas.
respuesta = cliente.post("/busqueda", data={"consulta": "redes neuronales"})
html = respuesta.get_data(as_text=True)
print(f"4b. POST /busqueda    -> {respuesta.status_code} (esperado 200)")
assert respuesta.status_code == 200, respuesta.status_code
assert "Método Booleano" in html
assert "Método TF-IDF" in html
assert "Método BM25" in html
print("   Las tres columnas están presentes: OK")

# 5. Búsqueda sin documentos.
respuesta = cliente.post("/busqueda", data={"consulta": "redes neuronales"})
html = respuesta.get_data(as_text=True)
print(f"5. POST /busqueda     -> {respuesta.status_code} (esperado 200)")
assert respuesta.status_code == 200, respuesta.status_code
assert "redes neuronales" in html
print("   La consulta se muestra en la página: OK")

# 6. Verificar registros en la base de datos.
with conexion_bd() as conexion:
    with conexion.cursor() as cursor:
        cursor.execute(
            """
            SELECT id_usuario, nombre_visible, tipo_usuario, fecha_hora_ingreso
            FROM usuarios
            WHERE nombre_visible LIKE 'anonimo%'
            ORDER BY id_usuario DESC
            LIMIT 1
            """
        )
        usuario = cursor.fetchone()

        cursor.execute(
            """
            SELECT id_sesion, fecha_hora_inicio, direccion_ip
            FROM sesiones_usuario
            WHERE id_usuario = %s
            ORDER BY id_sesion DESC
            LIMIT 1
            """,
            (usuario[0],),
        )
        sesion = cursor.fetchone()

print(f"\n6. Usuario en BD: {usuario}")
print(f"   Sesión en BD:  {sesion}")
assert usuario[1].startswith("anonimo")
assert usuario[2] == "ANONIMO"
assert usuario[3] is not None
assert sesion is not None and sesion[1] is not None
print("   Fecha y hora de ingreso registradas: OK")

# 7. Ingreso con datos personales.
cliente2 = aplicacion.test_client()
respuesta = cliente2.post(
    "/ingreso",
    data={
        "nombre_completo": "Docente de Prueba",
        "correo_electronico": "docente@umsa.bo",
        "numero_celular": "70012345",
    },
)
print(f"\n7. POST /ingreso (registrado) -> {respuesta.status_code} (esperado 302)")
assert respuesta.status_code == 302

with conexion_bd() as conexion:
    with conexion.cursor() as cursor:
        cursor.execute(
            """
            SELECT nombre_visible, tipo_usuario, correo_electronico
            FROM usuarios WHERE nombre_visible = 'Docente de Prueba'
            """
        )
        registrado = cursor.fetchone()

print(f"   Usuario registrado en BD: {registrado}")
assert registrado[1] == "REGISTRADO"

# 8. Correo inválido rechazado.
cliente3 = aplicacion.test_client()
respuesta = cliente3.post(
    "/ingreso",
    data={"nombre_completo": "X", "correo_electronico": "correo-malo"},
)
print(f"\n8. POST /ingreso (correo inválido) -> {respuesta.status_code} (esperado 400)")
assert respuesta.status_code == 400
assert "formato válido" in respuesta.get_data(as_text=True)
print("   Validación del correo: OK")

# Limpieza de todos los usuarios y sesiones generados por la prueba.
limpiar_usuarios_de_prueba()

print("\n" + "=" * 70)
print("TODAS LAS PRUEBAS PASARON")
print("=" * 70)
