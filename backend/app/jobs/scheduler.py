import asyncio
import logging
from datetime import date, datetime, timezone
from typing import Optional
from sqlalchemy import text
from app.db.postgres import get_db
from app.modules.compliance.sla_calculator import (
    contar_dias_habiles_restantes,
    determinar_prioridad_por_dias_restantes,
    obtener_dias_festivos,
    calcular_fecha_limite_pqr,
)

logger = logging.getLogger(__name__)

def recalcular_prioridades_pendientes(
    db = None,
    id_organizacion: Optional[str] = None,
    fecha_referencia: Optional[date] = None,
) -> int:
    """Recalcula la prioridad de todas las PQRs pendientes basándose en los días restantes."""
    ref_date = fecha_referencia or date.today()

    def _ejecutar_con_session(session) -> int:
        filtros = """
            WHERE (rd.id_response IS NULL OR rd.estado != 'APROBADO')
        """
        params = {}
        if id_organizacion:
            filtros += " AND p.id_organizacion = :id_organizacion"
            params["id_organizacion"] = str(id_organizacion)

        query = text(
            f"""
            SELECT p.id_pqr, p.id_organizacion, p.ticket_type, p.priority,
                   p.due_date, p.created_at
            FROM pqr_request p
            LEFT JOIN response_draft rd ON rd.id_pqr = p.id_pqr
            {filtros}
            """
        )

        rows = session.execute(query, params).mappings().all()
        if not rows:
            return 0

        # Obtener festivos para los años relevantes
        festivos = obtener_dias_festivos(session, ref_date.year - 1, ref_date.year + 2)

        actualizados = 0
        ahora = datetime.now(timezone.utc)

        for row in rows:
            fecha_limite = row["due_date"]
            if not fecha_limite:
                created_dt = row["created_at"]
                fecha_rad = created_dt.date() if isinstance(created_dt, datetime) else date.today()
                fecha_limite = calcular_fecha_limite_pqr(
                    id_organizacion=row["id_organizacion"],
                    ticket_type=row["ticket_type"],
                    fecha_radicacion=fecha_rad,
                    db=session,
                )

            dias_restantes = contar_dias_habiles_restantes(
                fecha_limite=fecha_limite,
                fecha_referencia=ref_date,
                festivos=festivos,
            )
            nueva_prioridad = determinar_prioridad_por_dias_restantes(dias_restantes)
            prioridad_actual = row["priority"]

            if nueva_prioridad != prioridad_actual:
                session.execute(
                    text(
                        """
                        UPDATE pqr_request
                        SET priority = :nueva_prioridad,
                            updated_at = :now
                        WHERE id_pqr = :id_pqr
                        """
                    ),
                    {
                        "nueva_prioridad": nueva_prioridad,
                        "now": ahora,
                        "id_pqr": row["id_pqr"],
                    },
                )

                # Registrar auditoría de recálculo de prioridad
                session.execute(
                    text(
                        """
                        INSERT INTO audit_log (id_pqr, action, performed_by, timestamp_event)
                        VALUES (:id_pqr, 'PRIORITY_RECALCULATED', 'SISTEMA_SLA', :now)
                        """
                    ),
                    {
                        "id_pqr": row["id_pqr"],
                        "now": ahora,
                    },
                )
                actualizados += 1

        if actualizados > 0 and hasattr(session, "commit"):
            try:
                session.commit()
            except Exception:
                pass

        return actualizados

    if db is not None:
        return _ejecutar_con_session(db)

    with get_db() as local_db:
        return _ejecutar_con_session(local_db)

async def run_priority_recalculation_scheduler(
    stop_event: asyncio.Event,
    interval_seconds: int = 300,
):
    """Tarea en segundo plano que corre periódicamente mientras el servicio esté activo."""
    logger.info(
        f"[Scheduler] Iniciando recálculo periódico de prioridad según vencimiento (intervalo: {interval_seconds}s)"
    )
    while not stop_event.is_set():
        try:
            actualizados = recalcular_prioridades_pendientes()
            if actualizados > 0:
                logger.info(
                    f"[Scheduler] Prioridades actualizadas automáticamente: {actualizados} PQR(s) modificadas."
                )
        except Exception as e:
            logger.error(f"[Scheduler] Error en recálculo periódico de prioridades: {e}", exc_info=True)

        try:
            await asyncio.wait_for(stop_event.wait(), timeout=interval_seconds)
        except asyncio.TimeoutError:
            pass
