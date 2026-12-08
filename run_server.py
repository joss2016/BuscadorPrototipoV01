"""
===============================================================================
PROYECTO: Prototipo de búsqueda de trabajos de grado
SISTEMA: Comparación de los métodos Booleano, TF-IDF y BM25

ARCHIVO: run_server.py
VERSIÓN: 1.0
FECHA: 08/12/2026

DESCRIPCIÓN:
    Punto de entrada del servidor web del prototipo.

    Levanta la aplicación Flask con el servidor WAITRESS, que es
    apropiado para Windows y permite que varios usuarios (estudiantes,
    docentes, etc.) se conecten simultáneamente desde otros equipos
    de la red usando la dirección IP de esta computadora.

    ¿Por qué WAITRESS y no el servidor de desarrollo de Flask?
        El servidor incluido en Flask (flask run) es monohilo y no está
        diseñado para recibir múltiples usuarios concurrentes durante
        las pruebas de la tesis. WAITRESS es un servidor WSGI de
        producción ligero, multiplataforma y muy simple de configurar.

USO:

    .venv\\Scripts\\python.exe run_server.py

    o, para usar otro puerto:

    .venv\\Scripts\\python.exe run_server.py --puerto 8080

SALIDA ESPERADA EN CONSOLA:

    ============================================================
    SERVIDOR INICIADO
    ============================================================
    Acceso local:        http://127.0.0.1:5000
    Acceso en la red:
        http://192.168.x.x:5000
    ============================================================

IMPORTANTE:
    - Para que otros dispositivos se conecten, deben estar en la misma
      red y el firewall de Windows debe permitir el puerto elegido.
    - Si la URL de red no aparece, averigüe la IP con el comando
      "ipconfig" y comparta la dirección IPv4 de la computadora.

DEPENDENCIAS:
    - waitress
    - apps.web.app.crear_aplicacion

===============================================================================
"""

import argparse
import socket
import sys
from pathlib import Path

from waitress import serve


# ============================================================================
# 1. RUTAS DEL PROYECTO
# ============================================================================

RUTA_PROYECTO = Path(__file__).resolve().parent

if str(RUTA_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RUTA_PROYECTO))

from apps.web.app import crear_aplicacion  # noqa: E402


# ============================================================================
# 2. OBTENER LA DIRECCIÓN IP LOCAL
# ============================================================================

def obtener_ip_local():
    """
    Obtiene la dirección IP de esta computadora en la red local.

    ENTRADA:
        No recibe parámetros.

    SALIDA:
        Cadena con la IP (por ejemplo 192.168.1.25) o None si no se
        pudo determinar.

    NOTA:
        Se usa un socket UDP sin enviar datos: solo permite que el
        sistema operativo indique qué interfaz se utilizaría para
        salir a la red.
    """

    try:

        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as socket_udp:

            socket_udp.connect(("8.8.8.8", 80))

            return socket_udp.getsockname()[0]

    except OSError:

        return None


# ============================================================================
# 3. FUNCIÓN PRINCIPAL DEL SERVIDOR
# ============================================================================

def main():
    """
    Inicia el servidor web del prototipo.

    ENTRADA:
        Argumentos de línea de comandos:
            --puerto: puerto de escucha (por defecto 5000).
            --host:   dirección de escucha (por defecto 0.0.0.0).

    SALIDA:
        No devuelve valor. El servidor queda atendiendo peticiones
        hasta que se detiene con Ctrl+C.
    """

    analizador = argparse.ArgumentParser(
        description="Servidor web del prototipo de búsqueda de trabajos de grado."
    )

    analizador.add_argument(
        "--puerto",
        type=int,
        default=5000,
        help="Puerto de escucha (por defecto 5000).",
    )

    analizador.add_argument(
        "--host",
        default="0.0.0.0",
        help="Dirección de escucha (por defecto 0.0.0.0, accesible en la red).",
    )

    argumentos = analizador.parse_args()

    aplicacion = crear_aplicacion()

    ip_local = obtener_ip_local()

    print("\n" + "=" * 62)

    print("SERVIDOR INICIADO")

    print("=" * 62)

    print(f"  Acceso local:  http://127.0.0.1:{argumentos.puerto}")

    if ip_local:

        print(f"  Acceso en red: http://{ip_local}:{argumentos.puerto}")

    else:

        print("  Acceso en red: no se pudo determinar la IP local.")

    print("\n  Detener el servidor: Ctrl + C")

    print("=" * 62 + "\n")

    serve(
        aplicacion,
        host=argumentos.host,
        port=argumentos.puerto,
        threads=8,
    )


# ============================================================================
# 4. EJECUCIÓN
# ============================================================================

if __name__ == "__main__":

    main()
