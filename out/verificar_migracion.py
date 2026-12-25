# -*- coding: utf-8 -*-
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from apps.db import conexion_bd

with conexion_bd() as c:
    with c.cursor() as cur:
        cur.execute("""
            SELECT column_name, data_type, is_nullable FROM information_schema.columns
            WHERE table_name='metricas_evaluacion' AND column_name='id_usuario'
        """)
        print("columna:", cur.fetchall())
        cur.execute("""
            SELECT conname FROM pg_constraint
            WHERE conrelid='metricas_evaluacion'::regclass AND contype='u'
        """)
        print("unique:", cur.fetchall())
