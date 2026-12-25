# -*- coding: utf-8 -*-
from apps.db import conexion_bd

with conexion_bd() as c:
    with c.cursor() as cur:
        cur.execute("SELECT current_user, current_database()")
        print(cur.fetchone())
