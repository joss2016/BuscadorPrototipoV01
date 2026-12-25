# -*- coding: utf-8 -*-
"""
Configuracion comun de las pruebas (pytest).

Agrega la raiz del proyecto al PYTHONPATH para que las pruebas puedan
importar los modulos de apps.* sin instalar el proyecto.
"""

import sys
from pathlib import Path

RUTA_PROYECTO = Path(__file__).resolve().parents[1]

if str(RUTA_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RUTA_PROYECTO))
