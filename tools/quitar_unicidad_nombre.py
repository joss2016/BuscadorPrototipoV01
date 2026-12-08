"""Quita la restricción único de usuarios.nombre_visible y agrega un índice."""

import sys
from pathlib import Path

RUTA_PROYECTO = Path(__file__).resolve().parents[1]

if str(RUTA_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RUTA_PROYECTO))

from apps.db import conexion_bd

with conexion_bd() as conexion:
    with conexion.cursor() as cursor:

        cursor.execute(
            """
            ALTER TABLE usuarios
            DROP CONSTRAINT IF EXISTS uq_usuarios_nombre_visible
            """
        )

        cursor.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_usuarios_nombre_visible
            ON usuarios (nombre_visible)
            """
        )

        cursor.execute(
            """
            SELECT conname FROM pg_constraint
            WHERE conrelid = 'usuarios'::regclass AND contype = 'u'
            """
        )
        print("Restricciones UNIQUE restantes en usuarios:",
              [fila[0] for fila in cursor.fetchall()])
