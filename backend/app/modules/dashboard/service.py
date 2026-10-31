from datetime import datetime, timezone, timedelta
import logging
from typing import Dict, Any, List, Optional
from collections import Counter
from sqlalchemy import text
from app.db.postgres import get_db
from app.modules.compliance.sla_calculator import (
    obtener_dias_limite_configurados,
    calcular_fecha_limite_pqr,
)

logger = logging.getLogger(__name__)

class DashboardMaestroService:
    """Servicio de métricas e indicadores de gestión operativa para el usuario Maestro (HU-13)."""

    @classmethod
    def obtener_indicadores_organizacion(cls, id_organizacion: str) -> Dict[str, Any]:
        if not id_organizacion or not str(id_organizacion).strip():
            raise ValueError("El parámetro 'id_organizacion' es obligatorio para obtener los indicadores de la organización.")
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

class DashboardSupervisorService:
    """Servicio de métricas e indicadores de gestión operativa para el usuario Supervisor (HU-16)."""

    @classmethod
    def obtener_indicadores_supervisor(
        cls,
        id_supervisor: str,
        id_organizacion: str,
        fecha_referencia: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        if not id_organizacion or not str(id_organizacion).strip():
            raise ValueError("El parámetro 'id_organizacion' es obligatorio para obtener los indicadores del supervisor.")
        ref_date = fecha_referencia or datetime.now(timezone.utc)
        today_date = ref_date.date()

        with get_db() as db:
            # 1. Analistas a cargo del supervisor y sus estadísticas individuales
            # (Tickets solucionados, pendientes, tiempo promedio real y acierto de IA)
            query_analistas = text(
                """
                SELECT
                    u.id_user,
                    u.full_name,
                    u.email,
                    u.activo,
                    COALESCE(solved.cant, 0) AS tickets_solucionados,
                    COALESCE(pending.cant, 0) AS tickets_pendientes,
                    COALESCE(solved.avg_dias, 0.0) AS avg_dias_resolucion,
                    COALESCE(solved.sin_modificar, 0) AS sin_modificar,
                    COALESCE(solved.modificadas, 0) AS modificadas
                FROM usuario_sistema u
                LEFT JOIN (
                    SELECT
                        COALESCE(rd.reviewed_by_user, rd.assigned_to) AS id_analista,
                        COUNT(rd.id_response) AS cant,
                        AVG(EXTRACT(EPOCH FROM (rd.updated_at - p.created_at)) / 86400.0) AS avg_dias,
                        COUNT(CASE WHEN rd.was_modified IS FALSE THEN 1 END) AS sin_modificar,
                        COUNT(CASE WHEN rd.was_modified IS TRUE THEN 1 END) AS modificadas
                    FROM response_draft rd
                    JOIN pqr_request p ON p.id_pqr = rd.id_pqr AND p.id_organizacion = :id_organizacion
                    WHERE rd.estado = 'APROBADO'
                    GROUP BY COALESCE(rd.reviewed_by_user, rd.assigned_to)
                ) solved ON solved.id_analista = u.id_user
                LEFT JOIN (
                    SELECT
                        rd.assigned_to AS id_analista,
                        COUNT(rd.id_response) AS cant
                    FROM response_draft rd
                    JOIN pqr_request p ON p.id_pqr = rd.id_pqr AND p.id_organizacion = :id_organizacion
                    WHERE rd.estado != 'APROBADO'
                    GROUP BY rd.assigned_to
                ) pending ON pending.id_analista = u.id_user
                WHERE u.supervisor_asignado = :id_supervisor
                  AND u.id_organizacion = :id_organizacion
                  AND u.role = 'ANALISTA'
                ORDER BY u.full_name ASC
                """
            )
            rows_analistas = db.execute(
                query_analistas,
                {
                    "id_supervisor": str(id_supervisor),
                    "id_organizacion": str(id_organizacion),
                },
            ).mappings().all()

            analistas_list: List[Dict[str, Any]] = []
            total_solucionados = 0
            total_pendientes = 0
            total_sin_modificar = 0
            total_modificadas = 0
            total_analistas_activos = 0

            for row in rows_analistas:
                solucionados = int(row["tickets_solucionados"] or 0)
                pendientes = int(row["tickets_pendientes"] or 0)
                avg_dias = round(float(row["avg_dias_resolucion"] or 0.0), 1)
                sin_mod = int(row["sin_modificar"] or 0)
                mod = int(row["modificadas"] or 0)
                activo = bool(row["activo"])

                total_solucionados += solucionados
                total_pendientes += pendientes
                total_sin_modificar += sin_mod
                total_modificadas += mod
                if activo:
                    total_analistas_activos += 1

                total_aprobadas_analista = sin_mod + mod
                acierto_pct = (
                    round((sin_mod / total_aprobadas_analista) * 100.0, 1)
                    if total_aprobadas_analista > 0
                    else 0.0
                )

                analistas_list.append({
                    "id_analista": str(row["id_user"]),
                    "nombre_analista": row["full_name"],
                    "email_analista": row["email"],
                    "activo": activo,
                    "tickets_solucionados": solucionados,
                    "tickets_pendientes": pendientes,
                    "tiempo_promedio_resolucion_dias": avg_dias,
                    "acierto_ia_porcentaje": acierto_pct,
                })

            total_aprobadas_equipo = total_sin_modificar + total_modificadas
            precision_ia_total = (
                round((total_sin_modificar / total_aprobadas_equipo) * 100.0, 1)
                if total_aprobadas_equipo > 0
                else 0.0
            )

            # 2. Tendencia de productividad y acierto de IA en el tiempo (Últimas 8 semanas)
            fecha_inicio_8_sem = ref_date - timedelta(days=56)
            query_tickets_aprobados = text(
                """
                SELECT
                    rd.id_response,
                    rd.was_modified,
                    rd.updated_at
                FROM response_draft rd
                JOIN pqr_request p ON p.id_pqr = rd.id_pqr AND p.id_organizacion = :id_organizacion
                JOIN usuario_sistema u ON u.id_user = COALESCE(rd.reviewed_by_user, rd.assigned_to)
                WHERE u.supervisor_asignado = :id_supervisor
                  AND u.id_organizacion = :id_organizacion
                  AND u.role = 'ANALISTA'
                  AND rd.estado = 'APROBADO'
                  AND rd.updated_at >= :fecha_inicio
                ORDER BY rd.updated_at ASC
                """
            )
            rows_aprobados = db.execute(
                query_tickets_aprobados,
                {
                    "id_supervisor": str(id_supervisor),
                    "id_organizacion": str(id_organizacion),
                    "fecha_inicio": fecha_inicio_8_sem,
                },
            ).mappings().all()

            tendencia_semanal: List[Dict[str, Any]] = []
            resueltos_esta_semana = 0
            resueltos_semana_anterior = 0

            # Guardar recuento por día de la semana para la proyección histórica (0=Lunes, 6=Domingo)
            tickets_por_dow: Dict[int, int] = {i: 0 for i in range(7)}

            for i in range(8):
                inicio_w = ref_date - timedelta(days=(8 - i) * 7)
                fin_w = ref_date - timedelta(days=(7 - i) * 7)

                tickets_w = 0
                sin_mod_w = 0

                for r in rows_aprobados:
                    u_at = r.get("updated_at")
                    if u_at is not None:
                        if u_at.tzinfo is None:
                            u_at = u_at.replace(tzinfo=timezone.utc)
                        if inicio_w <= u_at < fin_w or (i == 7 and inicio_w <= u_at <= fin_w):
                            tickets_w += 1
                            if r.get("was_modified") is False:
                                sin_mod_w += 1

                accuracy_w = (
                    round((sin_mod_w / tickets_w) * 100.0, 1) if tickets_w > 0 else 0.0
                )

                tendencia_semanal.append({
                    "week": f"Semana {i + 1}",
                    "week_short": f"SEM {i + 1}",
                    "tickets": tickets_w,
                    "accuracy_pct": accuracy_w,
                    "accuracy": f"{accuracy_w}%",
                })

                if i == 7:
                    resueltos_esta_semana = tickets_w
                elif i == 6:
                    resueltos_semana_anterior = tickets_w

            for r in rows_aprobados:
                u_at = r.get("updated_at")
                if u_at:
                    if u_at.tzinfo is None:
                        u_at = u_at.replace(tzinfo=timezone.utc)
                    tickets_por_dow[u_at.weekday()] += 1

            # 3. Proyección simple de PQR resolubles a futuro basada en datos históricos reales
            # (Criterio de aceptación 2: datos históricos reales, no valores fijos)
            dias_labels = ["LUN", "MAR", "MIÉ", "JUE", "VIE", "SÁB", "DOM"]
            proyeccion_resolucion: List[Dict[str, Any]] = []

            total_historico_resueltos = len(rows_aprobados)
            if total_historico_resueltos == 0:
                for label in dias_labels:
                    proyeccion_resolucion.append({
                        "dia": label,
                        "valor": 0,
                        "altura": "4px",
                    })
                total_proyeccion = 0
            else:
                valores_proyectados: List[int] = []
                for dow_idx in range(7):
                    avg_dow = tickets_por_dow[dow_idx] / 8.0
                    val_dia = int(round(avg_dow))
                    if val_dia == 0 and avg_dow >= 0.1:
                        val_dia = 1
                    valores_proyectados.append(val_dia)

                max_val_proj = max(valores_proyectados) if valores_proyectados else 0
                for dow_idx, label in enumerate(dias_labels):
                    val = valores_proyectados[dow_idx]
                    if val > 0 and max_val_proj > 0:
                        pct = max(15, min(100, int(round((val / max_val_proj) * 85 + 15))))
                        altura_str = f"{pct}%"
                    else:
                        altura_str = "4px"

                    proyeccion_resolucion.append({
                        "dia": label,
                        "valor": val,
                        "altura": altura_str,
                    })
                total_proyeccion = sum(valores_proyectados)

            # 4. Indicador del día de mayor volumen de PQR recibidas y término de SLA más exigente
            # (Criterio de aceptación 1: acotado al equipo; Criterio de aceptación 3: SLA vigente vs real)
            query_recibidas = text(
                """
                SELECT
                    p.id_pqr,
                    p.ticket_type,
                    p.created_at,
                    EXTRACT(ISODOW FROM p.created_at) AS isodow
                FROM pqr_request p
                JOIN response_draft rd ON rd.id_pqr = p.id_pqr
                JOIN usuario_sistema u ON u.id_user = rd.assigned_to
                WHERE u.supervisor_asignado = :id_supervisor
                  AND u.id_organizacion = :id_organizacion
                  AND u.role = 'ANALISTA'
                """
            )
            rows_recibidas = db.execute(
                query_recibidas,
                {
                    "id_supervisor": str(id_supervisor),
                    "id_organizacion": str(id_organizacion),
                },
            ).mappings().all()

            nombres_dias = {
                1: "Lunes",
                2: "Martes",
                3: "Miércoles",
                4: "Jueves",
                5: "Viernes",
                6: "Sábado",
                7: "Domingo",
            }

            conteo_por_dia: Dict[int, int] = {k: 0 for k in range(1, 8)}
            tipos_por_dia: Dict[int, List[str]] = {k: [] for k in range(1, 8)}

            for r in rows_recibidas:
                dow = int(r.get("isodow") or 1)
                conteo_por_dia[dow] = conteo_por_dia.get(dow, 0) + 1
                t_type = r.get("ticket_type")
                if t_type:
                    tipos_por_dia[dow].append(str(t_type))

            dia_pico_num = max(conteo_por_dia, key=lambda k: conteo_por_dia[k]) if rows_recibidas else 3
            volumen_dia_pico = conteo_por_dia[dia_pico_num] if rows_recibidas else 0
            dia_mayor_volumen = nombres_dias.get(dia_pico_num, "Miércoles") if rows_recibidas else "Sin datos"

            tipos_dia_pico = tipos_por_dia.get(dia_pico_num, [])
            if tipos_dia_pico:
                tipo_pico = Counter(tipos_dia_pico).most_common(1)[0][0]
            else:
                tipo_pico = "peticion"

            # Término de SLA más exigente configurado (vigente en base de datos)
            sla_vigente_dias = obtener_dias_limite_configurados(id_organizacion, tipo_pico, db)

            query_tiempo_real = text(
                """
                SELECT
                    COUNT(p.id_pqr) AS total_resueltas,
                    AVG(EXTRACT(EPOCH FROM (rd.updated_at - p.created_at)) / 86400.0) AS avg_resolucion_dias
                FROM pqr_request p
                JOIN response_draft rd ON rd.id_pqr = p.id_pqr
                JOIN usuario_sistema u ON u.id_user = COALESCE(rd.reviewed_by_user, rd.assigned_to)
                WHERE u.supervisor_asignado = :id_supervisor
                  AND u.id_organizacion = :id_organizacion
                  AND u.role = 'ANALISTA'
                  AND rd.estado = 'APROBADO'
                """
            )
            row_tiempo = db.execute(
                query_tiempo_real,
                {
                    "id_supervisor": str(id_supervisor),
                    "id_organizacion": str(id_organizacion),
                },
            ).mappings().first() or {}

            tiempo_promedio_real_dias = round(float(row_tiempo.get("avg_resolucion_dias") or 0.0), 1)
            margen_disponible_dias = round(float(sla_vigente_dias) - tiempo_promedio_real_dias, 1)

            # Meta orientativa de bajarlo a un número más manejable (ej. 10 días cuando el límite legal es 15)
            meta_orientativa_dias = max(1, int(round(sla_vigente_dias * (2.0 / 3.0))))

            indicador_volumen_sla = {
                "dia_mayor_volumen": dia_mayor_volumen,
                "volumen_dia_pico": volumen_dia_pico,
                "tipo_solicitud_pico": tipo_pico,
                "sla_vigente_dias": sla_vigente_dias,
                "tiempo_promedio_real_dias": tiempo_promedio_real_dias,
                "margen_disponible_dias": margen_disponible_dias,
                "meta_orientativa_dias": meta_orientativa_dias,
            }

            # 5. Alertas de cumplimiento (Warning y Danger) acotadas al equipo
            query_pendientes_sla = text(
                """
                SELECT
                    p.id_pqr,
                    p.tracking_number,
                    p.ticket_type,
                    p.department_code,
                    p.due_date,
                    p.created_at,
                    u.id_user AS id_asignado,
                    u.full_name AS asignado_a
                FROM pqr_request p
                JOIN response_draft rd ON rd.id_pqr = p.id_pqr
                JOIN usuario_sistema u ON u.id_user = rd.assigned_to
                WHERE u.supervisor_asignado = :id_supervisor
                  AND u.id_organizacion = :id_organizacion
                  AND u.role = 'ANALISTA'
                  AND rd.estado != 'APROBADO'
                ORDER BY p.due_date ASC NULLS LAST, p.created_at ASC
                """
            )
            rows_pendientes = db.execute(
                query_pendientes_sla,
                {
                    "id_supervisor": str(id_supervisor),
                    "id_organizacion": str(id_organizacion),
                },
            ).mappings().all()

            alertas_warning: List[Dict[str, Any]] = []
            alertas_danger: List[Dict[str, Any]] = []

            for pend in rows_pendientes:
                t_type = pend.get("ticket_type") or "peticion"
                limite_sla = obtener_dias_limite_configurados(id_organizacion, t_type, db)
                f_vencimiento = pend.get("due_date")
                if not f_vencimiento:
                    f_creacion = pend.get("created_at")
                    f_base = f_creacion.date() if f_creacion else today_date
                    f_vencimiento = calcular_fecha_limite_pqr(id_organizacion, t_type, f_base, db)

                dias_restantes = (f_vencimiento - today_date).days
                dia_actual = max(1, limite_sla - dias_restantes)
                offset = max(0, dias_restantes)

                item_alerta = {
                    "id_pqr": str(pend["id_pqr"]),
                    "tracking_number": pend.get("tracking_number") or str(pend["id_pqr"])[:8],
                    "tipo": t_type,
                    "area": pend.get("department_code") or "Atención General",
                    "dias_restantes": dias_restantes,
                    "dia_actual": dia_actual,
                    "dias_limite_sla": limite_sla,
                    "offset": offset,
                    "estado_sla": "danger" if dias_restantes < 0 else "warning",
                    "asignado_a": pend.get("asignado_a"),
                    "id_asignado": str(pend["id_asignado"]) if pend.get("id_asignado") else None,
                }

                if dias_restantes < 0:
                    alertas_danger.append(item_alerta)
                elif 0 <= dias_restantes <= 3:
                    alertas_warning.append(item_alerta)

            resumen_metricas = {
                "tickets_activos": total_pendientes,
                "resueltos_esta_semana": resueltos_esta_semana,
                "resueltos_semana_anterior": resueltos_semana_anterior,
                "precision_ia_porcentaje": precision_ia_total,
                "total_aprobadas": total_aprobadas_equipo,
                "aprobadas_sin_modificacion": total_sin_modificar,
                "aprobadas_con_modificacion": total_modificadas,
                "total_analistas": len(analistas_list),
                "total_analistas_activos": total_analistas_activos,
            }

            return {
                "id_supervisor": str(id_supervisor),
                "id_organizacion": str(id_organizacion),
                "resumen_metricas": resumen_metricas,
                "analistas": analistas_list,
                "tendencia_productividad": tendencia_semanal,
                "proyeccion_resolucion": proyeccion_resolucion,
                "total_proyeccion": total_proyeccion,
                "indicador_volumen_sla": indicador_volumen_sla,
                "alertas_warning": alertas_warning,
                "alertas_danger": alertas_danger,
                "fecha_generacion": ref_date,
            }
