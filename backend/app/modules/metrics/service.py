from datetime import datetime, timezone
import logging
import uuid
from typing import Dict, Any, List, Optional
from sqlalchemy import text
from app.db.postgres import get_db

logger = logging.getLogger(__name__)

class MetricasService:
    """
    Servicio de registro y agregación de métricas de uso del LLM (HU-27).
    Garantiza aislamiento multi-tenant estricto por organización y unicidad
    de métricas por borrador (a lo sumo un registro por borrador).
    """

    @classmethod
    def registrar_metrica_uso(
        cls,
        id_response: str,
        prompt_tokens: int,
        completion_tokens: int,
        latency_ms: int,
        ai_model_version: Optional[str] = "unknown",
        id_organizacion: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Registra las métricas de tokens y latencia tras una invocación exitosa al LLM.
        Valida que el borrador exista y que tenga a lo sumo un registro de métricas asociado.
        """
        if not id_response or not str(id_response).strip():
            raise ValueError("El parámetro 'id_response' es obligatorio.")
        
        prompt_tokens = max(0, int(prompt_tokens))
        completion_tokens = max(0, int(completion_tokens))
        latency_ms = max(0, int(latency_ms))
        ai_model_version = str(ai_model_version or "unknown").strip()

        with get_db() as db:
            # 1. Validar que el borrador exista y obtener su PQR y organización
            query_draft = text(
                """
                SELECT rd.id_response, rd.id_pqr, p.id_organizacion
                FROM response_draft rd
                JOIN pqr_request p ON p.id_pqr = rd.id_pqr
                WHERE rd.id_response = :id_response
                """
            )
            draft_row = db.execute(query_draft, {"id_response": str(id_response)}).mappings().first()
            if not draft_row:
                raise ValueError(f"El borrador de respuesta con ID '{id_response}' no existe.")

            org_del_borrador = str(draft_row["id_organizacion"])
            id_pqr = str(draft_row["id_pqr"])

            # Si se especificó organización del llamante, garantizar pertenencia
            if id_organizacion and str(id_organizacion).strip().lower() != org_del_borrador.lower():
                raise PermissionError(
                    f"El borrador no pertenece a la organización solicitante."
                )

            # 2. Tarea 3: Validar que cada borrador tenga a lo sumo un registro de métricas asociado
            query_check = text(
                """
                SELECT id_metric, prompt_tokens, completion_tokens, latency_ms, ai_model_version
                FROM llm_usage_metrics
                WHERE id_response = :id_response
                """
            )
            metric_existente = db.execute(query_check, {"id_response": str(id_response)}).mappings().first()
            if metric_existente:
                raise ValueError(
                    f"El borrador '{id_response}' ya tiene un registro de métricas asociado. "
                    f"Cada borrador puede tener a lo sumo un registro de métricas."
                )

            # 3. Insertar métricas en base de datos
            id_metric = str(uuid.uuid4())
            query_insert = text(
                """
                INSERT INTO llm_usage_metrics (
                    id_metric, id_response, prompt_tokens,
                    completion_tokens, latency_ms, ai_model_version
                )
                VALUES (
                    :id_metric, :id_response, :prompt_tokens,
                    :completion_tokens, :latency_ms, :ai_model_version
                )
                """
            )
            db.execute(
                query_insert,
                {
                    "id_metric": id_metric,
                    "id_response": str(id_response),
                    "prompt_tokens": prompt_tokens,
                    "completion_tokens": completion_tokens,
                    "latency_ms": latency_ms,
                    "ai_model_version": ai_model_version,
                },
            )

            # 4. Registrar auditoría inmutable
            try:
                db.execute(
                    text(
                        """
                        INSERT INTO audit_log (id_pqr, id_response, action, performed_by, timestamp_event)
                        VALUES (:id_pqr, :id_response, 'LLM_GENERATED', 'SISTEMA_IA', now())
                        """
                    ),
                    {"id_pqr": id_pqr, "id_response": str(id_response)},
                )
            except Exception as audit_err:
                logger.warning(f"No se pudo registrar audit_log para métrica {id_metric}: {audit_err}")

            db.commit()

        total_tokens = prompt_tokens + completion_tokens
        logger.info(
            f"[MetricasService] Métrica {id_metric} registrada para borrador {id_response}: "
            f"prompt={prompt_tokens}, completion={completion_tokens}, total={total_tokens}, latencia={latency_ms}ms"
        )

        return {
            "id_metric": id_metric,
            "id_response": str(id_response),
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": total_tokens,
            "latency_ms": latency_ms,
            "ai_model_version": ai_model_version,
        }

    @classmethod
    def obtener_metricas_agregadas_organizacion(
        cls,
        id_organizacion: str,
        solo_aprobados: bool = False,
    ) -> Dict[str, Any]:
        """
        Retorna las métricas agregadas de uso del LLM acotadas exclusivamente a una organización.
        Criterio de aceptación 2: El endpoint nunca mezcla datos de más de una organización.
        Alimenta el panel de indicadores (HU-13) y permite controlar el costo operativo.
        """
        if not id_organizacion or not str(id_organizacion).strip():
            raise ValueError("El parámetro 'id_organizacion' es obligatorio para la consulta agregada.")

        id_org_str = str(id_organizacion).strip()

        filtro_estado = "AND rd.estado = 'APROBADO'" if solo_aprobados else ""

        with get_db() as db:
            # 1. Consulta agregada principal aislada estrictamente por organización
            query_agregada = text(
                f"""
                SELECT
                    COUNT(lum.id_metric) AS total_invocaciones,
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
                  {filtro_estado}
                """
            )
            row_agregada = db.execute(
                query_agregada,
                {"id_organizacion": id_org_str},
            ).mappings().first() or {}

            total_invocaciones = int(row_agregada.get("total_invocaciones") or 0)
            total_prompt = int(row_agregada.get("total_prompt_tokens") or 0)
            total_completion = int(row_agregada.get("total_completion_tokens") or 0)
            total_tokens = int(row_agregada.get("total_tokens") or 0)
            avg_prompt = round(float(row_agregada.get("avg_prompt_tokens") or 0), 1)
            avg_completion = round(float(row_agregada.get("avg_completion_tokens") or 0), 1)
            avg_tokens = round(float(row_agregada.get("avg_total_tokens") or 0), 1)
            avg_latencia = round(float(row_agregada.get("avg_latencia") or 0), 1)

            # 2. Desglose por versión o modelo de IA
            query_modelos = text(
                f"""
                SELECT
                    COALESCE(lum.ai_model_version, 'unknown') AS modelo,
                    COUNT(lum.id_metric) AS invocaciones,
                    COALESCE(SUM(lum.prompt_tokens), 0) AS prompt_tokens,
                    COALESCE(SUM(lum.completion_tokens), 0) AS completion_tokens,
                    COALESCE(SUM(lum.prompt_tokens + lum.completion_tokens), 0) AS total_tokens,
                    COALESCE(AVG(lum.latency_ms), 0) AS avg_latencia
                FROM pqr_request p
                JOIN response_draft rd ON rd.id_pqr = p.id_pqr
                JOIN llm_usage_metrics lum ON lum.id_response = rd.id_response
                WHERE p.id_organizacion = :id_organizacion
                  {filtro_estado}
                GROUP BY lum.ai_model_version
                ORDER BY total_tokens DESC
                """
            )
            rows_modelos = db.execute(
                query_modelos,
                {"id_organizacion": id_org_str},
            ).mappings().all()

            desglose_por_modelo: List[Dict[str, Any]] = []
            for rm in rows_modelos:
                desglose_por_modelo.append({
                    "modelo": str(rm["modelo"]),
                    "invocaciones": int(rm["invocaciones"] or 0),
                    "prompt_tokens": int(rm["prompt_tokens"] or 0),
                    "completion_tokens": int(rm["completion_tokens"] or 0),
                    "total_tokens": int(rm["total_tokens"] or 0),
                    "promedio_latencia_ms": round(float(rm["avg_latencia"] or 0), 1),
                })

            # 3. Estimación de costo operativo en USD
            # Tarifas estándar de referencia: $0.0015 / 1k prompt tokens, $0.006 / 1k completion tokens
            costo_usd = round(
                (total_prompt * 0.0015 + total_completion * 0.006) / 1000.0,
                4,
            )

            # 4. Estructura compatible con el panel de indicadores (HU-13)
            consumo_ia_dict = {
                "promedio_tokens_por_pqr": avg_tokens,
                "promedio_prompt_tokens": avg_prompt,
                "promedio_completion_tokens": avg_completion,
                "total_tokens_consumidos": total_tokens,
                "total_pqrs_con_metricas": total_invocaciones,
                "promedio_latencia_ms": avg_latencia,
            }

            return {
                "id_organizacion": id_org_str,
                "total_invocaciones": total_invocaciones,
                "total_prompt_tokens": total_prompt,
                "total_completion_tokens": total_completion,
                "total_tokens": total_tokens,
                "promedio_prompt_tokens": avg_prompt,
                "promedio_completion_tokens": avg_completion,
                "promedio_tokens_por_invocacion": avg_tokens,
                "promedio_latencia_ms": avg_latencia,
                "costo_estimado_usd": costo_usd,
                "desglose_por_modelo": desglose_por_modelo,
                "consumo_ia": consumo_ia_dict,
                "fecha_consulta": datetime.now(timezone.utc),
            }

    @classmethod
    def obtener_metrica_por_borrador(
        cls,
        id_response: str,
        id_organizacion: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """Recupera la métrica asociada a un borrador específico respetando el aislamiento organizacional."""
        if not id_response:
            return None

        with get_db() as db:
            query = text(
                """
                SELECT
                    lum.id_metric, lum.id_response, lum.prompt_tokens,
                    lum.completion_tokens, lum.latency_ms, lum.ai_model_version,
                    p.id_organizacion
                FROM llm_usage_metrics lum
                JOIN response_draft rd ON rd.id_response = lum.id_response
                JOIN pqr_request p ON p.id_pqr = rd.id_pqr
                WHERE lum.id_response = :id_response
                """
            )
            row = db.execute(query, {"id_response": str(id_response)}).mappings().first()
            if not row:
                return None

            if id_organizacion and str(row["id_organizacion"]).lower() != str(id_organizacion).lower():
                return None

            prompt = int(row["prompt_tokens"])
            completion = int(row["completion_tokens"])
            return {
                "id_metric": str(row["id_metric"]),
                "id_response": str(row["id_response"]),
                "prompt_tokens": prompt,
                "completion_tokens": completion,
                "total_tokens": prompt + completion,
                "latency_ms": int(row["latency_ms"]),
                "ai_model_version": row["ai_model_version"],
            }

    @classmethod
    def validar_unicidad_metricas_por_borrador(
        cls,
        id_organizacion: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Tarea 3: Valida que cada borrador tenga a lo sumo un registro de métricas asociado en la base de datos.
        """
        with get_db() as db:
            params = {}
            filtro_org = ""
            if id_organizacion:
                filtro_org = "WHERE p.id_organizacion = :id_organizacion"
                params["id_organizacion"] = str(id_organizacion)

            # Contar borradores que tengan más de 1 métrica
            query_duplicados = text(
                f"""
                SELECT
                    lum.id_response,
                    COUNT(lum.id_metric) AS total_metricas
                FROM llm_usage_metrics lum
                JOIN response_draft rd ON rd.id_response = lum.id_response
                JOIN pqr_request p ON p.id_pqr = rd.id_pqr
                {filtro_org}
                GROUP BY lum.id_response
                HAVING COUNT(lum.id_metric) > 1
                """
            )
            duplicados = db.execute(query_duplicados, params).mappings().all()

            query_total = text(
                f"""
                SELECT COUNT(DISTINCT lum.id_response) AS total_borradores
                FROM llm_usage_metrics lum
                JOIN response_draft rd ON rd.id_response = lum.id_response
                JOIN pqr_request p ON p.id_pqr = rd.id_pqr
                {filtro_org}
                """
            )
            row_total = db.execute(query_total, params).mappings().first() or {}
            total_borradores = int(row_total.get("total_borradores") or 0)

            inconsistencias = [
                f"Borrador {d['id_response']} tiene {d['total_metricas']} métricas asociadas."
                for d in duplicados
            ]

            return {
                "valido": len(duplicados) == 0,
                "total_borradores_con_metricas": total_borradores,
                "borradores_con_multiples_metricas": len(duplicados),
                "detalle_inconsistencias": inconsistencias,
            }
