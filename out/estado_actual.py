# -*- coding: utf-8 -*-
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from apps.db import conexion_bd

with conexion_bd() as c:
    with c.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM documentos")
        print("documentos:", cur.fetchone()[0])
        cur.execute("SELECT COUNT(*) FROM consultas")
        print("consultas:", cur.fetchone()[0])
        cur.execute("""
            SELECT COUNT(*) FROM consultas c
            WHERE EXISTS (SELECT 1 FROM juicios_relevancia j WHERE j.id_consulta = c.id_consulta)
        """)
        print("consultas con juicios:", cur.fetchone()[0])
        cur.execute("SELECT COUNT(DISTINCT id_consulta) FROM metricas_evaluacion")
        print("consultas con metricas:", cur.fetchone()[0])
        cur.execute("SELECT COUNT(*) FROM usuarios")
        print("usuarios:", cur.fetchone()[0])
        cur.execute("SELECT COUNT(*) FROM documentos WHERE texto_busqueda_combinado IS NOT NULL AND texto_busqueda_combinado <> ''")
        print("documentos con texto indexado:", cur.fetchone()[0])
