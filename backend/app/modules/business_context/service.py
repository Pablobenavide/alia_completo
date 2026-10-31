import logging
from typing import Any

from sqlalchemy import text

from app.db.external import get_external_db
from app.modules.compliance.pii_detector import anonimizar_texto

logger = logging.getLogger(__name__)

_QUERY_CONTEXT = text(
    """
    WITH matched_customers AS (
        SELECT customer_reference
        FROM external_system.service_case
        WHERE id_organizacion = CAST(:id_organizacion AS uuid)
          AND tracking_number = :tracking_number
        UNION
        SELECT CAST(:external_reference AS text)
        WHERE CAST(:external_reference AS text) IS NOT NULL
    )
    SELECT 'Caso operativo' AS source,
           concat_ws(' | ',
               'Referencia: ' || external_case_reference,
               'Estado: ' || status,
               'Detalle: ' || left(summary, 1500)
           ) AS content,
           updated_at AS sort_at
    FROM external_system.service_case
    WHERE id_organizacion = CAST(:id_organizacion AS uuid)
      AND tracking_number = :tracking_number
    UNION ALL
    SELECT 'Cuenta' AS source,
           concat_ws(' | ',
               'Tipo: ' || account_type,
               'Estado: ' || status,
               CASE WHEN balance IS NOT NULL
                    THEN 'Saldo: ' || balance::text || ' ' || coalesce(currency, '')
               END,
               CASE WHEN opened_at IS NOT NULL
                    THEN 'Fecha de apertura: ' || opened_at::text
               END
           ) AS content,
           opened_at::timestamptz AS sort_at
    FROM external_system.account
    WHERE id_organizacion = CAST(:id_organizacion AS uuid)
      AND customer_reference IN (SELECT customer_reference FROM matched_customers)
    UNION ALL
    SELECT 'Compra' AS source,
           concat_ws(' | ',
               'Producto: ' || product_name,
               'Estado: ' || status,
               CASE WHEN purchase_date IS NOT NULL
                    THEN 'Fecha: ' || purchase_date::text
               END,
               CASE WHEN amount IS NOT NULL
                    THEN 'Valor: ' || amount::text || ' ' || coalesce(currency, '')
               END,
               CASE WHEN delivery_status IS NOT NULL
                    THEN 'Entrega: ' || delivery_status
               END
           ) AS content,
           purchase_date::timestamptz AS sort_at
    FROM external_system.purchase
    WHERE id_organizacion = CAST(:id_organizacion AS uuid)
      AND customer_reference IN (SELECT customer_reference FROM matched_customers)
    ORDER BY sort_at DESC NULLS LAST
    LIMIT 10
    """
)

class ContextoEmpresarialService:
    """Consulta datos de la base SQL simulada, limitados a la organización."""

    @staticmethod
    def buscar_contexto(
        id_organizacion: str,
        tracking_number: str,
        external_reference: str | None = None,
    ) -> list[dict[str, Any]]:
        if not id_organizacion or not str(id_organizacion).strip():
            raise ValueError("El parámetro 'id_organizacion' es obligatorio para consultar contexto empresarial.")
        with get_external_db() as db:
            rows = db.execute(
                _QUERY_CONTEXT,
                {
                    "id_organizacion": id_organizacion,
                    "tracking_number": tracking_number,
                    "external_reference": external_reference,
                },
            ).mappings().all()

        context = [
            {
                "text": anonimizar_texto(row["content"]),
                "source": row["source"],
                "sort_at": row["sort_at"],
            }
            for row in rows
        ]
        logger.info(
            "Contexto empresarial recuperado: org=%s, radicado=%s, registros=%s",
            id_organizacion,
            tracking_number,
            len(context),
        )
        return context
