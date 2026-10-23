import logging
from datetime import datetime, timezone
from typing import Dict, List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db.postgres import get_db
from app.models.sla_config import SLAConfig, SLAConfigHistory
from app.modules.seguridad.dependencies import (
    exigir_rol,
    obtener_usuario_actual,
)
from app.schemas.sla_config import (
    SUGERENCIAS_LEY_1755,
    SLAHistoryItem,
    SLAParamItem,
    SLAUpdateRequest,
    normalizar_ticket_type,
)

router = APIRouter(prefix="/configuracion-sla", tags=["Configuración SLA y Términos Legales"])
logger = logging.getLogger(__name__)


@router.get("", response_model=Dict[str, object])
def obtener_configuracion_sla(
    usuario: dict = Depends(obtener_usuario_actual),
):
    """
    Obtiene la parametrización de términos de respuesta por tipo de PQR
    para la organización del usuario maestro autenticado, junto con las sugerencias
    legales establecidas en la Ley 1755 de 2015.
    """
    exigir_rol(usuario, "MAESTRO")
    org_id = str(usuario["id_organizacion"])

    with get_db() as db:
        # Consultar configuraciones existentes de la organización
        query = text(
            """
            SELECT s.ticket_type, s.dias_limite, s.updated_at, u.full_name as actualizado_por_nombre
            FROM sla_config s
            LEFT JOIN usuario_sistema u ON s.actualizado_por = u.id_user
            WHERE s.id_organizacion = :id_organizacion
            """
        )
        rows = db.execute(query, {"id_organizacion": org_id}).mappings().all()

        config_map = {row["ticket_type"]: row for row in rows}

        items: List[dict] = []
        valores: Dict[str, int] = {}

        for key, info in SUGERENCIAS_LEY_1755.items():
            # Buscar si existe configuración con la clave canónica o con alguno de sus alias
            cfg = config_map.get(key)
            if not cfg and "alias" in info:
                for alias in info["alias"]:
                    if alias in config_map:
                        cfg = config_map[alias]
                        break

            dias_configurados = int(cfg["dias_limite"]) if cfg else int(info["dias_sugeridos"])
            valores[key] = dias_configurados

            items.append({
                "ticket_type": key,
                "label": info["label"],
                "dias_limite": dias_configurados,
                "dias_sugeridos_ley": info["dias_sugeridos"],
                "articulo_ley": info["articulo"],
                "descripcion_ley": info["descripcion"],
                "updated_at": cfg["updated_at"] if cfg else None,
                "actualizado_por": cfg["actualizado_por_nombre"] if cfg else None,
            })

        return {
            "id_organizacion": org_id,
            "items": items,
            "valores": valores,
        }


@router.put("", response_model=Dict[str, object])
def guardar_configuracion_sla(
    solicitud: SLAUpdateRequest,
    usuario: dict = Depends(obtener_usuario_actual),
):
    """
    Modifica los términos de respuesta por tipo de PQR para la organización.
    Valida que los valores sean enteros positivos y registra cada cambio en el historial.
    Solo el rol MAESTRO puede realizar esta operación.
    """
    exigir_rol(usuario, "MAESTRO")
    org_id = UUID(str(usuario["id_organizacion"]))
    user_id = UUID(str(usuario["id_user"]))
    ahora = datetime.now(timezone.utc)

    # Validar que no haya valores no positivos
    for param in solicitud.parametros:
        if param.dias_limite is None or param.dias_limite <= 0:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"El valor para '{param.ticket_type}' debe ser un número entero positivo de días hábiles.",
            )

    cambios_realizados = []

    with get_db() as db:
        # Obtener valores actuales para calcular diferencias y auditar
        query_actual = text(
            """
            SELECT id_config, ticket_type, dias_limite
            FROM sla_config
            WHERE id_organizacion = :id_organizacion
            """
        )
        actuales = {
            row["ticket_type"]: row
            for row in db.execute(query_actual, {"id_organizacion": str(org_id)}).mappings().all()
        }

        for param in solicitud.parametros:
            tipo_norm = normalizar_ticket_type(param.ticket_type)
            dias_nuevos = int(param.dias_limite)

            # Buscar si ya existía registro con tipo_norm o con el ticket_type recibido
            existente = actuales.get(tipo_norm) or actuales.get(param.ticket_type)

            dias_anterior = None
            if existente:
                dias_anterior = int(existente["dias_limite"])
                if dias_anterior != dias_nuevos:
                    # Actualizar registro existente
                    update_stmt = text(
                        """
                        UPDATE sla_config
                        SET dias_limite = :dias_limite,
                            actualizado_por = :actualizado_por,
                            updated_at = :now
                        WHERE id_config = :id_config
                        """
                    )
                    db.execute(
                        update_stmt,
                        {
                            "id_config": existente["id_config"],
                            "dias_limite": dias_nuevos,
                            "actualizado_por": str(user_id),
                            "now": ahora,
                        },
                    )
                    # Registrar en historial
                    hist_stmt = text(
                        """
                        INSERT INTO sla_config_history (
                            id_organizacion, ticket_type, dias_anterior, dias_nuevo, modificado_por, created_at
                        )
                        VALUES (:id_organizacion, :ticket_type, :dias_anterior, :dias_nuevo, :modificado_por, :now)
                        """
                    )
                    db.execute(
                        hist_stmt,
                        {
                            "id_organizacion": str(org_id),
                            "ticket_type": tipo_norm,
                            "dias_anterior": dias_anterior,
                            "dias_nuevo": dias_nuevos,
                            "modificado_por": str(user_id),
                            "now": ahora,
                        },
                    )
                    cambios_realizados.append({
                        "ticket_type": tipo_norm,
                        "dias_anterior": dias_anterior,
                        "dias_nuevo": dias_nuevos,
                    })
            else:
                # Insertar nueva parametrización
                insert_stmt = text(
                    """
                    INSERT INTO sla_config (
                        id_organizacion, ticket_type, dias_limite, actualizado_por, updated_at
                    )
                    VALUES (:id_organizacion, :ticket_type, :dias_limite, :actualizado_por, :now)
                    """
                )
                db.execute(
                    insert_stmt,
                    {
                        "id_organizacion": str(org_id),
                        "ticket_type": tipo_norm,
                        "dias_limite": dias_nuevos,
                        "actualizado_por": str(user_id),
                        "now": ahora,
                    },
                )
                # Registrar en historial
                hist_stmt = text(
                    """
                    INSERT INTO sla_config_history (
                        id_organizacion, ticket_type, dias_anterior, dias_nuevo, modificado_por, created_at
                    )
                    VALUES (:id_organizacion, :ticket_type, :dias_anterior, :dias_nuevo, :modificado_por, :now)
                    """
                )
                db.execute(
                    hist_stmt,
                    {
                        "id_organizacion": str(org_id),
                        "ticket_type": tipo_norm,
                        "dias_anterior": None,
                        "dias_nuevo": dias_nuevos,
                        "modificado_por": str(user_id),
                        "now": ahora,
                    },
                )
                cambios_realizados.append({
                    "ticket_type": tipo_norm,
                    "dias_anterior": None,
                    "dias_nuevo": dias_nuevos,
                })

        db.commit()

    logger.info(
        f"[SLA Config] Organización {org_id} actualizada por usuario {user_id}. Cambios: {cambios_realizados}"
    )

    return {
        "status": "success",
        "message": "Parámetros de SLA actualizados correctamente.",
        "cambios_registrados": len(cambios_realizados),
    }


@router.get("/historial", response_model=List[SLAHistoryItem])
def obtener_historial_sla(
    usuario: dict = Depends(obtener_usuario_actual),
):
    """
    Retorna el historial cronológico de cambios de configuración de términos de SLA
    para la organización del maestro autenticado.
    """
    exigir_rol(usuario, "MAESTRO")
    org_id = str(usuario["id_organizacion"])

    with get_db() as db:
        query = text(
            """
            SELECT h.id_historial, h.id_organizacion, h.ticket_type,
                   h.dias_anterior, h.dias_nuevo, h.modificado_por, h.created_at,
                   u.full_name as modificado_por_nombre, u.email as modificado_por_email
            FROM sla_config_history h
            LEFT JOIN usuario_sistema u ON h.modificado_por = u.id_user
            WHERE h.id_organizacion = :id_organizacion
            ORDER BY h.created_at DESC
            LIMIT 100
            """
        )
        rows = db.execute(query, {"id_organizacion": org_id}).mappings().all()

        resultado = []
        for r in rows:
            tipo_norm = normalizar_ticket_type(r["ticket_type"])
            label = SUGERENCIAS_LEY_1755.get(tipo_norm, {}).get("label", r["ticket_type"])
            resultado.append(
                SLAHistoryItem(
                    id_historial=r["id_historial"],
                    id_organizacion=r["id_organizacion"],
                    ticket_type=r["ticket_type"],
                    label=label,
                    dias_anterior=r["dias_anterior"],
                    dias_nuevo=r["dias_nuevo"],
                    modificado_por=r["modificado_por"],
                    modificado_por_nombre=r["modificado_por_nombre"],
                    modificado_por_email=r["modificado_por_email"],
                    created_at=r["created_at"],
                )
            )

        return resultado
