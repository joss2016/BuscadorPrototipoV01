# -*- coding: utf-8 -*-
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from apps.db import conexion_bd

with conexion_bd() as c:
    with c.cursor() as cur:
        cur.execute("""
            SELECT id_consulta, COUNT(DISTINCT id_usuario) AS evaluadores, COUNT(*) AS juicios
            FROM juicios_relevancia GROUP BY id_consulta HAVING COUNT(DISTINCT id_usuario) > 1
        """)
        print("consultas con multiples evaluadores:", cur.fetchall())
        cur.execute("SELECT COUNT(*) FROM metricas_evaluacion")
        print("filas metricas:", cur.fetchone())
        cur.execute("""
            SELECT m.id_consulta, COUNT(*) AS metodos
            FROM metricas_evaluacion m GROUP BY m.id_consulta
        """)
        print("por consulta:", cur.fetchall())
        # validar estructura de unique
        cur.execute("""
            SELECT conname FROM pg_constraint WHERE conrelid = 'metricas_evaluacion'::regclass
        """)
        print("constraints:", [r[0] for r in cur.fetchall()])
