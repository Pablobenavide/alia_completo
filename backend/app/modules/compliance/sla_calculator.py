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
    """Calcula la fecha de vencimiento sumando únicamente días hábiles."""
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
    """Obtiene los días hábiles configurados para un tipo de ticket en la organización."""
    if not id_organizacion or not str(id_organizacion).strip():
        raise ValueError("El parámetro 'id_organizacion' es obligatorio para obtener los términos de SLA.")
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
        result = db.execute(
            query,
            {
                "id_organizacion": str(id_organizacion),
                "tipos": posibles_tipos,
            },
        )
        row = (
            result.first()
            if hasattr(result, "first")
            else (result[0] if result else None)
        )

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
    """Calcula la fecha de vencimiento legal para una nueva PQR basándose en la configuración."""
    if not id_organizacion or not str(id_organizacion).strip():
        raise ValueError("El parámetro 'id_organizacion' es obligatorio para calcular la fecha límite de la PQR.")
    fecha_base = fecha_radicacion or date.today()

    if db is not None:
        dias = obtener_dias_limite_configurados(id_organizacion, ticket_type, db)
        festivos = obtener_dias_festivos(db, fecha_base.year, fecha_base.year + 1)
        return sumar_dias_habiles(fecha_base, dias, festivos)

    with get_db() as local_db:
        dias = obtener_dias_limite_configurados(id_organizacion, ticket_type, local_db)
        festivos = obtener_dias_festivos(local_db, fecha_base.year, fecha_base.year + 1)
        return sumar_dias_habiles(fecha_base, dias, festivos)

def contar_dias_habiles_restantes(
    fecha_limite: Optional[date],
    fecha_referencia: Optional[date] = None,
    festivos: Optional[Set[date]] = None,
) -> int:
    """Calcula los días hábiles restantes desde fecha_referencia hasta fecha_limite."""
    if fecha_limite is None:
        return 999

    ref = fecha_referencia or date.today()
    if ref == fecha_limite:
        return 0

    festivos_set = festivos or set()

    if fecha_limite > ref:
        dias_habiles = 0
        actual = ref
        while actual < fecha_limite:
            actual += timedelta(days=1)
            if actual.weekday() < 5 and actual not in festivos_set:
                dias_habiles += 1
        return dias_habiles
    else:
        # PQR vencida: calcular días hábiles transcurridos de retraso
        dias_habiles = 0
        actual = fecha_limite
        while actual < ref:
            actual += timedelta(days=1)
            if actual.weekday() < 5 and actual not in festivos_set:
                dias_habiles += 1
        return -dias_habiles

def determinar_prioridad_por_dias_restantes(dias_restantes: int) -> str:
    """Traduce los días restantes para el vencimiento legal en nivel de prioridad:."""
    if dias_restantes <= 2:
        return "URGENT"
    elif dias_restantes <= 5:
        return "HIGH"
    elif dias_restantes <= 10:
        return "MEDIUM"
    else:
        return "LOW"

def calcular_prioridad_pqr(
    fecha_limite: Optional[date],
    fecha_referencia: Optional[date] = None,
    festivos: Optional[Set[date]] = None,
    db: Optional[Session] = None,
) -> str:
    """Determina el nivel de prioridad para una PQR a partir de su fecha límite legal y."""
    if fecha_limite is None:
        return "MEDIUM"

    ref = fecha_referencia or date.today()

    festivos_set = festivos
    if festivos_set is None and db is not None:
        festivos_set = obtener_dias_festivos(
            db, min(ref.year, fecha_limite.year), max(ref.year, fecha_limite.year) + 1
        )

    dias_restantes = contar_dias_habiles_restantes(
        fecha_limite=fecha_limite,
        fecha_referencia=ref,
        festivos=festivos_set,
    )
    return determinar_prioridad_por_dias_restantes(dias_restantes)

