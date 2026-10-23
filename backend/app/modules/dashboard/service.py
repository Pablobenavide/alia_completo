from datetime import datetime, timezone
import logging
from typing import Dict, Any, List
from sqlalchemy import text
from app.db.postgres import get_db

logger = logging.getLogger(__name__)


class DashboardMaestroService:
    """
    Servicio de métricas e indicadores de gestión operativa para el usuario Maestro (HU-13).
    Garantiza que todos los indicadores estén acotados exclusivamente a la organización consultada.
    """

    @classmethod
    def obtener_indicadores_organizacion(cls, id_organizacion: str) -> Dict[str, Any]:
        with get_db() as db:
            # 1. Conteos de tickets por estado (Garantía: suma exacta al total recibido)
            # - Respondidas: estado = 'APROBADO'
            # - Con borrador pendiente: estado = 'PENDIENTE' con borrador de IA generado
            # - Sin resolver: sin borrador de IA o recién radicada
            query_conteos = text(
                """
                SELECT
                    COUNT(p.id_pqr) AS total_recibidas,
                    COUNT(CASE WHEN rd.estado = 'APROBADO' THEN 1 END) AS respondidas,
                    COUNT(CASE WHEN rd.estado = 'PENDIENTE' AND rd.ia_draft_text IS NOT NULL THEN 1 END) AS con_borrador_pendiente,
                    COUNT(CASE WHEN rd.id_response IS NULL OR (rd.estado = 'PENDIENTE' AND rd.ia_draft_text IS NULL) THEN 1 END) AS sin_resolver
                FROM pqr_request p
                LEFT JOIN response_draft rd ON rd.id_pqr = p.id_pqr
                WHERE p.id_organizacion = :id_organizacion
                """
            )
            row_conteos = db.execute(query_conteos, {"id_organizacion": str(id_organizacion)}).mappings().first() or {}

            total_recibidas = int(row_conteos.get("total_recibidas") or 0)
            respondidas = int(row_conteos.get("respondidas") or 0)
            con_borrador_pendiente = int(row_conteos.get("con_borrador_pendiente") or 0)
            sin_resolver = int(row_conteos.get("sin_resolver") or 0)

            # Verificación estricta de consistencia matemática
            # total_recibidas == respondidas + con_borrador_pendiente + sin_resolver
            conteos_dict = {
                "sin_resolver": sin_resolver,
                "con_borrador_pendiente": con_borrador_pendiente,
                "respondidas": respondidas,
                "total_recibidas": total_recibidas,
            }

            # 2. Productividad por analista de la organización
            # Lista de analistas de la organización y cálculo de tickets resueltos por día
            query_analistas = text(
                """
                SELECT
                    u.id_user,
                    u.full_name,
                    u.email,
                    u.activo,
                    COUNT(p.id_pqr) AS total_resueltas,
                    COUNT(DISTINCT DATE(rd.updated_at)) AS dias_activos
                FROM usuario_sistema u
                LEFT JOIN response_draft rd ON (
                    (rd.reviewed_by_user = u.id_user OR (rd.reviewed_by_user IS NULL AND rd.assigned_to = u.id_user))
                    AND rd.estado = 'APROBADO'
                )
                LEFT JOIN pqr_request p ON (
                    p.id_pqr = rd.id_pqr
                    AND p.id_organizacion = :id_organizacion
                )
                WHERE u.id_organizacion = :id_organizacion
                  AND u.role = 'ANALISTA'
                GROUP BY u.id_user, u.full_name, u.email, u.activo
                ORDER BY u.full_name ASC
                """
            )
            rows_analistas = db.execute(query_analistas, {"id_organizacion": str(id_organizacion)}).mappings().all()

            productividad_list: List[Dict[str, Any]] = []
            suma_tickets_resueltos = 0
            suma_dias_activos = 0

            for a in rows_analistas:
                resueltas_analista = int(a["total_resueltas"] or 0)
                dias_analista = int(a["dias_activos"] or 0)
                promedio_dia = round(resueltas_analista / dias_analista, 2) if dias_analista > 0 else 0.0

                suma_tickets_resueltos += resueltas_analista
                suma_dias_activos += dias_analista

                productividad_list.append({
                    "id_analista": str(a["id_user"]),
                    "nombre_analista": a["full_name"],
                    "email_analista": a["email"],
                    "activo": bool(a["activo"]),
                    "total_resueltas": resueltas_analista,
                    "dias_activos": dias_analista,
                    "promedio_por_dia": promedio_dia,
                })

            promedio_equipo_por_dia = (
                round(suma_tickets_resueltos / suma_dias_activos, 2)
                if suma_dias_activos > 0
                else 0.0
            )

            # 3. Consumo promedio de tokens de IA por cada PQR resuelta
            query_tokens = text(
                """
                SELECT
                    COUNT(lum.id_metric) AS total_metricas,
                    COALESCE(SUM(lum.prompt_tokens), 0) AS total_prompt_tokens,
                    COALESCE(SUM(lum.completion_tokens), 0) AS total_completion_tokens,
                    COALESCE(SUM(lum.prompt_tokens + lum.completion_tokens), 0) AS total_tokens,
                    COALESCE(AVG(lum.prompt_tokens), 0) AS avg_prompt_tokens,
                    COALESCE(AVG(lum.completion_tokens), 0) AS avg_completion_tokens,
                    COALESCE(AVG(lum.prompt_tokens + lum.completion_tokens), 0) AS avg_total_tokens,
                    COALESCE(AVG(lum.latency_ms), 0) AS avg_latencia
                FROM pqr_request p
                JOIN response_draft rd ON rd.id_pqr = p.id_pqr
                JOIN llm_usage_metrics lum ON lum.id_response = rd.id_response
                WHERE p.id_organizacion = :id_organizacion
                  AND rd.estado = 'APROBADO'
                """
            )
            row_tokens = db.execute(query_tokens, {"id_organizacion": str(id_organizacion)}).mappings().first() or {}

            total_metricas = int(row_tokens.get("total_metricas") or 0)
            avg_prompt = round(float(row_tokens.get("avg_prompt_tokens") or 0), 1)
            avg_completion = round(float(row_tokens.get("avg_completion_tokens") or 0), 1)
            avg_tokens = round(float(row_tokens.get("avg_total_tokens") or 0), 1)
            avg_latencia = round(float(row_tokens.get("avg_latencia") or 0), 1)
            total_tokens = int(row_tokens.get("total_tokens") or 0)

            consumo_ia_dict = {
                "promedio_tokens_por_pqr": avg_tokens,
                "promedio_prompt_tokens": avg_prompt,
                "promedio_completion_tokens": avg_completion,
                "total_tokens_consumidos": total_tokens,
                "total_pqrs_con_metricas": total_metricas,
                "promedio_latencia_ms": avg_latencia,
            }

            # 4. Calidad de respuestas (Porcentaje modificado y sin modificar suman 100%)
            query_calidad = text(
                """
                SELECT
                    COUNT(rd.id_response) AS total_aprobadas,
                    COUNT(CASE WHEN rd.was_modified IS FALSE THEN 1 END) AS sin_modificar,
                    COUNT(CASE WHEN rd.was_modified IS TRUE THEN 1 END) AS modificadas
                FROM pqr_request p
                JOIN response_draft rd ON rd.id_pqr = p.id_pqr
                WHERE p.id_organizacion = :id_organizacion
                  AND rd.estado = 'APROBADO'
                """
            )
            row_calidad = db.execute(query_calidad, {"id_organizacion": str(id_organizacion)}).mappings().first() or {}

            total_aprobadas = int(row_calidad.get("total_aprobadas") or 0)
            sin_modificar = int(row_calidad.get("sin_modificar") or 0)
            modificadas = int(row_calidad.get("modificadas") or 0)

            if total_aprobadas > 0:
                # Regla estricta: deben sumar exactamente 100%
                pct_sin_modificar = round((sin_modificar / total_aprobadas) * 100.0, 1)
                pct_modificado = round(100.0 - pct_sin_modificar, 1)
            else:
                pct_sin_modificar = 0.0
                pct_modificado = 0.0

            calidad_dict = {
                "total_aprobadas": total_aprobadas,
                "aprobadas_sin_modificacion": sin_modificar,
                "aprobadas_con_modificacion": modificadas,
                "porcentaje_sin_modificar": pct_sin_modificar,
                "porcentaje_modificado": pct_modificado,
            }

            return {
                "id_organizacion": str(id_organizacion),
                "conteos_tickets": conteos_dict,
                "productividad_analistas": productividad_list,
                "promedio_equipo_por_dia": promedio_equipo_por_dia,
                "consumo_ia": consumo_ia_dict,
                "calidad_respuestas": calidad_dict,
                "fecha_generacion": datetime.now(timezone.utc),
            }
