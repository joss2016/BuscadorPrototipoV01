# -*- coding: utf-8 -*-
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from apps.db import conexion_bd

sql = open(r"database\08_metricas_por_evaluador.sql", encoding="utf-8").read()

with conexion_bd() as c:
    with c.cursor() as cur:
        cur.execute(sql)
        try:
            print("verificacion:", cur.fetchall())
        except Exception as e:
            print("sin filas:", e)
print("migracion aplicada")
