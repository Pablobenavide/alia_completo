from datetime import date, timedelta
from typing import Optional, Set
from uuid import UUID
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db.postgres import get_db
from app.schemas.sla_config import SUGERENCIAS_LEY_1755, normalizar_ticket_type


def sumar_dias_habiles(
    fecha_inicio: date,
    dias_habiles: int,
    festivos: Optional[Set[date]] = None,
) -> date:
    """
    Calcula la fecha de vencimiento sumando únicamente días hábiles
    (lunes a viernes, sin incluir fines de semana ni festivos).
    """
    if dias_habiles <= 0:
        return fecha_inicio

    festivos_set = festivos or set()
    actual = fecha_inicio
    dias_contados = 0

    while dias_contados < dias_habiles:
        actual += timedelta(days=1)
        # 5: sábado, 6: domingo
        if actual.weekday() < 5 and actual not in festivos_set:
            dias_contados += 1

    return actual


def obtener_dias_festivos(db: Session, anio_inicio: int, anio_fin: int) -> Set[date]:
    """Obtiene los días festivos registrados en la base de datos."""
    try:
        query = text(
            """
            SELECT fecha
            FROM dias_festivos
            WHERE fecha >= :desde AND fecha <= :hasta
            """
        )
        rows = db.execute(
            query,
            {
                "desde": date(anio_inicio, 1, 1),
                "hasta": date(anio_fin, 12, 31),
            },
        ).fetchall()
        return {row[0] for row in rows}
    except Exception:
        return set()


def obtener_dias_limite_configurados(
    id_organizacion: UUID | str,
    ticket_type: str,
    db: Session,
) -> int:
    """
    Obtiene los días hábiles configurados para un tipo de ticket en la organización.
    Si no existe parametrización personalizada, recurre al término legal de la Ley 1755 de 2015.
    """
    norm_type = normalizar_ticket_type(ticket_type)
    tipo_info = SUGERENCIAS_LEY_1755.get(norm_type, {})
    default_dias = tipo_info.get("dias_sugeridos", 15)

    posibles_tipos = [norm_type]
    if "alias" in tipo_info:
        posibles_tipos.extend(tipo_info["alias"])

    try:
        query = text(
            """
            SELECT dias_limite
            FROM sla_config
            WHERE id_organizacion = :id_organizacion
              AND (ticket_type = ANY(:tipos))
            LIMIT 1
            """
        )
        row = db.execute(
            query,
            {
                "id_organizacion": str(id_organizacion),
                "tipos": posibles_tipos,
            },
        ).first()

        if row and row[0] and row[0] > 0:
            return int(row[0])
    except Exception:
        pass

    return default_dias


def calcular_fecha_limite_pqr(
    id_organizacion: UUID | str,
    ticket_type: str,
    fecha_radicacion: Optional[date] = None,
    db: Optional[Session] = None,
) -> date:
    """
    Calcula la fecha de vencimiento legal para una nueva PQR basándose en la configuración
    vigente de SLA de la organización y el calendario de días hábiles.
    """
    fecha_base = fecha_radicacion or date.today()

    if db is not None:
        dias = obtener_dias_limite_configurados(id_organizacion, ticket_type, db)
        festivos = obtener_dias_festivos(db, fecha_base.year, fecha_base.year + 1)
        return sumar_dias_habiles(fecha_base, dias, festivos)

    with get_db() as local_db:
        dias = obtener_dias_limite_configurados(id_organizacion, ticket_type, local_db)
        festivos = obtener_dias_festivos(local_db, fecha_base.year, fecha_base.year + 1)
        return sumar_dias_habiles(fecha_base, dias, festivos)
