# -*- coding: utf-8 -*-
from apps.db import conexion_bd

with conexion_bd() as c:
    with c.cursor() as cur:
        cur.execute("SELECT id_usuario FROM usuarios WHERE nombre_visible = %s", ("QA Verificacion",))
        ids = [r[0] for r in cur.fetchall()]
        print("ids QA:", ids)
        if ids:
            cur.execute("DELETE FROM sesiones_usuario WHERE id_usuario = ANY(%s)", (ids,))
            print("sesiones borradas:", cur.rowcount)
            cur.execute("DELETE FROM juicios_relevancia WHERE id_usuario = ANY(%s)", (ids,))
            cur.execute("DELETE FROM consultas WHERE id_usuario = ANY(%s)", (ids,))
            cur.execute("DELETE FROM usuarios WHERE id_usuario = ANY(%s)", (ids,))
            print("usuario borrado:", cur.rowcount)
