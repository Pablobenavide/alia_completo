"""Script de utilidad para aplicar automáticamente todas las migraciones SQL pendientes."""

import glob
import logging
import os
import sys

directorio_base = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if directorio_base not in sys.path:
    sys.path.insert(0, directorio_base)

from sqlalchemy import text
from app.db.postgres import get_db

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("migraciones")

def aplicar_migraciones():
    ruta_migraciones = os.path.join(os.path.dirname(__file__), "migrations", "*.sql")
    archivos = sorted(glob.glob(ruta_migraciones))

    logger.info(f"Se encontraron {len(archivos)} archivos de migración.")

    with get_db() as db:
        for archivo in archivos:
            nombre = os.path.basename(archivo)
            with open(archivo, "r", encoding="utf-8") as f:
                sql = f.read()

            try:
                db.execute(text(sql))
                db.commit()
                logger.info(f"[OK] Migración aplicada: {nombre}")
            except Exception as e:
                db.rollback()
                err_msg = str(e)
                # Si el error es simplemente que la tabla o índice ya existe, se informa y continúa
                if "already exists" in err_msg or "ya existe" in err_msg:
                    logger.info(f"[INFO] Elemento ya existente en {nombre}, omitiendo.")
                else:
                    logger.warning(f"[ALERTA] Error al aplicar {nombre}: {err_msg[:200]}")

if __name__ == "__main__":
    directorio_base = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    if directorio_base not in sys.path:
        sys.path.insert(0, directorio_base)
    aplicar_migraciones()
