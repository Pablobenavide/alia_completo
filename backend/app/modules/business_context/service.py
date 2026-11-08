import logging
import re
from typing import Any, Optional

from sqlalchemy import text

from app.db.external import get_external_db
from app.modules.compliance.pii_detector import anonimizar_texto

logger = logging.getLogger(__name__)

_QUERY_CONTEXT = text(
    """
    WITH matched_by_cedula AS (
        SELECT customer_reference
        FROM external_system.customer_profile
        WHERE id_organizacion = CAST(:id_organizacion AS uuid)
          AND CAST(:cedula AS text) IS NOT NULL
          AND (
              cedula = CAST(:cedula AS text)
              OR customer_reference = CAST(:cedula AS text)
              OR customer_reference = 'CC-' || CAST(:cedula AS text)
          )
    ),
    matched_by_email AS (
        SELECT customer_reference
        FROM external_system.customer_profile
        WHERE id_organizacion = CAST(:id_organizacion AS uuid)
          AND CAST(:email AS text) IS NOT NULL
          AND LOWER(email) = LOWER(CAST(:email AS text))
          AND NOT EXISTS (SELECT 1 FROM matched_by_cedula)
    ),
    matched_by_ref AS (
        SELECT customer_reference
        FROM external_system.customer_profile
        WHERE id_organizacion = CAST(:id_organizacion AS uuid)
          AND CAST(:external_reference AS text) IS NOT NULL
          AND (
              customer_reference = CAST(:external_reference AS text)
              OR customer_reference = 'CC-' || CAST(:external_reference AS text)
              OR cedula = CAST(:external_reference AS text)
          )
          AND NOT EXISTS (SELECT 1 FROM matched_by_cedula)
          AND NOT EXISTS (SELECT 1 FROM matched_by_email)
    ),
    matched_by_tracking AS (
        SELECT customer_reference
        FROM external_system.service_case
        WHERE id_organizacion = CAST(:id_organizacion AS uuid)
          AND CAST(:tracking_number AS text) IS NOT NULL
          AND tracking_number = CAST(:tracking_number AS text)
          AND NOT EXISTS (SELECT 1 FROM matched_by_cedula)
          AND NOT EXISTS (SELECT 1 FROM matched_by_email)
          AND NOT EXISTS (SELECT 1 FROM matched_by_ref)
    ),
    active_customers AS (
        SELECT customer_reference FROM matched_by_cedula
        UNION ALL
        SELECT customer_reference FROM matched_by_email
        UNION ALL
        SELECT customer_reference FROM matched_by_ref
        UNION ALL
        SELECT customer_reference FROM matched_by_tracking
    )
    SELECT 'Cliente' AS source,
           concat_ws(' | ',
               'Nombre: ' || display_name,
               'Cédula: ' || coalesce(cedula, 'N/A'),
               'Correo: ' || coalesce(email, 'N/A'),
               'Teléfono: ' || coalesce(phone, 'N/A'),
               'Ciudad: ' || coalesce(city, 'N/A'),
               CASE WHEN address IS NOT NULL THEN 'Dirección: ' || address END
           ) AS content,
           1000 AS relevance_score,
           created_at AS sort_at
    FROM external_system.customer_profile
    WHERE id_organizacion = CAST(:id_organizacion AS uuid)
      AND customer_reference IN (SELECT customer_reference FROM active_customers)
    UNION ALL
    SELECT 'Compra' AS source,
           concat_ws(' | ',
               'Factura: ' || invoice_number,
               'Producto: ' || product_name,
               'Fecha de compra: ' || purchase_date::text,
               'Valor: $' || to_char(amount, 'FM999,999,999.00') || ' ' || currency,
               'Medio de pago: ' || payment_method,
               'Estado pago: ' || status,
               'Estado de entrega: ' || coalesce(delivery_status, 'N/A'),
               CASE WHEN channel IS NOT NULL THEN 'Canal: ' || channel END
           ) AS content,
           (
               100 +
               CASE WHEN CAST(:factura_busqueda AS text) IS NOT NULL AND invoice_number ILIKE '%' || CAST(:factura_busqueda AS text) || '%' THEN 500 ELSE 0 END +
               CASE WHEN CAST(:termino_producto AS text) IS NOT NULL AND product_name ILIKE '%' || CAST(:termino_producto AS text) || '%' THEN 300 ELSE 0 END +
               CASE WHEN :reclama_compra = TRUE THEN 100 ELSE 0 END
           ) AS relevance_score,
           purchase_date::timestamptz AS sort_at
    FROM external_system.purchase
    WHERE id_organizacion = CAST(:id_organizacion AS uuid)
      AND (
          customer_reference IN (SELECT customer_reference FROM active_customers)
          OR (
              NOT EXISTS (SELECT 1 FROM active_customers)
              AND (
                  (CAST(:factura_busqueda AS text) IS NOT NULL AND invoice_number ILIKE '%' || CAST(:factura_busqueda AS text) || '%')
                  OR (CAST(:termino_producto AS text) IS NOT NULL AND product_name ILIKE '%' || CAST(:termino_producto AS text) || '%')
              )
          )
      )
    UNION ALL
    SELECT 'Cuenta' AS source,
           concat_ws(' | ',
               'Número de cuenta: ' || account_reference,
               'Tipo: ' || account_type,
               'Estado: ' || status,
               CASE WHEN balance IS NOT NULL
                    THEN 'Saldo: $' || to_char(balance, 'FM999,999,999.00') || ' ' || currency
               END,
               CASE WHEN opened_at IS NOT NULL
                    THEN 'Fecha de apertura: ' || opened_at::text
               END
           ) AS content,
           (
               CASE WHEN :reclama_cuenta = TRUE THEN 250 ELSE 50 END
           ) AS relevance_score,
           opened_at::timestamptz AS sort_at
    FROM external_system.account
    WHERE id_organizacion = CAST(:id_organizacion AS uuid)
      AND customer_reference IN (SELECT customer_reference FROM active_customers)
    UNION ALL
    SELECT 'Caso operativo' AS source,
           concat_ws(' | ',
               'Referencia caso: ' || external_case_reference,
               'Radicado: ' || tracking_number,
               'Estado: ' || status,
               'Detalle: ' || left(summary, 500)
           ) AS content,
           (
               CASE WHEN CAST(:tracking_number AS text) IS NOT NULL AND tracking_number = CAST(:tracking_number AS text) THEN 400
                    WHEN :reclama_caso = TRUE THEN 200
                    ELSE 40
               END
           ) AS relevance_score,
           updated_at AS sort_at
    FROM external_system.service_case
    WHERE id_organizacion = CAST(:id_organizacion AS uuid)
      AND (
          customer_reference IN (SELECT customer_reference FROM active_customers)
          OR (CAST(:tracking_number AS text) IS NOT NULL AND tracking_number = CAST(:tracking_number AS text))
      )
    ORDER BY relevance_score DESC, sort_at DESC NULLS LAST
    LIMIT 10
    """
)


class ContextoEmpresarialService:
    """Consulta y optimización de datos empresariales externos (ERP, CRM, Facturación)."""

    @classmethod
    def _extraer_metadatos_pqr(
        cls,
        texto_pqr: Optional[str],
        external_reference: Optional[str],
        cedula_in: Optional[str],
        email_in: Optional[str],
    ) -> dict[str, Any]:
        cedula: Optional[str] = None
        if cedula_in and str(cedula_in).strip():
            cedula = re.sub(r"[^\d]", "", str(cedula_in).strip())
        elif external_reference and str(external_reference).strip():
            ref = str(external_reference).strip()
            if ref.upper().startswith("CC-"):
                cedula = ref[3:].strip()
            elif ref.isdigit() and len(ref) >= 6:
                cedula = ref

        email: Optional[str] = None
        if email_in and str(email_in).strip():
            email = str(email_in).strip().lower()

        factura: Optional[str] = None
        termino_producto: Optional[str] = None
        reclama_compra = False
        reclama_cuenta = False
        reclama_caso = False

        if texto_pqr:
            texto = str(texto_pqr)
            texto_lower = texto.lower()

            # Extraer cédula de texto si no venía en parámetros
            if not cedula:
                m_ced = re.search(
                    r"(?:c\.?c\.?|c[ée]dula|identificaci[óo]n|documento|nit|ti)\s*[:#.]?\s*([0-9]{6,12})",
                    texto,
                    re.IGNORECASE,
                )
                if m_ced:
                    cedula = m_ced.group(1)
                else:
                    m_num = re.findall(r"\b([1-9][0-9]{6,9})\b", texto)
                    if m_num:
                        cedula = m_num[0]

            # Extraer email de texto si no venía en parámetros
            if not email:
                m_mail = re.search(
                    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
                    texto,
                )
                if m_mail:
                    email = m_mail.group(0).lower()

            # Extraer número de factura mencionado
            m_fac = re.search(r"\b(?:FAC[-_]?[0-9]{4}[-_]?[0-9]{3,8}|FAC[0-9]+)\b", texto, re.IGNORECASE)
            if m_fac:
                factura = m_fac.group(0).upper()
            else:
                m_fac_num = re.search(
                    r"factura\s*(?:n[°ºo\.]|n[uú]mero)?\s*[:#]?\s*([A-Za-z0-9\-_]+)",
                    texto,
                    re.IGNORECASE,
                )
                if m_fac_num:
                    factura = m_fac_num.group(1).upper()

            # Detección de producto reclamado
            catalogo_terminos = [
                "nevera", "refrigerador", "lavadora", "secadora", "portatil", "portátil",
                "computador", "laptop", "microondas", "horno", "televisor", "smart tv", "tv",
                "celular", "telefono", "teléfono", "estufa", "tablet", "aspiradora"
            ]
            for termino in catalogo_terminos:
                if termino in texto_lower:
                    termino_producto = termino
                    break

            # Clasificación de temas de reclamación
            palabras_compra = [
                "factura", "compra", "pedido", "producto", "pago", "cobro", "precio", "valor",
                "garantía", "garantia", "dañado", "defecto", "falla", "averiado", "entrega",
                "entregado", "despacho", "envio", "envío", "retraso", "reembolso", "devolucion",
                "devolución", "medio de pago", "tarjeta"
            ]
            if any(p in texto_lower for p in palabras_compra) or factura or termino_producto:
                reclama_compra = True

            palabras_cuenta = [
                "cuenta", "saldo", "ahorros", "corriente", "extracto", "sobregiro", "bloqueada",
                "bloqueo", "interes", "interés", "banco"
            ]
            if any(p in texto_lower for p in palabras_cuenta):
                reclama_cuenta = True

            palabras_caso = [
                "caso", "radicado", "anterior", "reincidente", "ya habia", "ya había", "soporte",
                "asesor", "llamada"
            ]
            if any(p in texto_lower for p in palabras_caso):
                reclama_caso = True

        return {
            "cedula": cedula,
            "email": email,
            "factura": factura,
            "termino_producto": termino_producto,
            "reclama_compra": reclama_compra,
            "reclama_cuenta": reclama_cuenta,
            "reclama_caso": reclama_caso,
        }

    @classmethod
    def buscar_contexto(
        cls,
        id_organizacion: str,
        tracking_number: str = "",
        external_reference: Optional[str] = None,
        cedula: Optional[str] = None,
        email: Optional[str] = None,
        texto_pqr: Optional[str] = None,
    ) -> list[dict[str, Any]]:
        if not id_organizacion or not str(id_organizacion).strip():
            raise ValueError("El parámetro 'id_organizacion' es obligatorio para consultar contexto empresarial.")

        meta = cls._extraer_metadatos_pqr(
            texto_pqr=texto_pqr,
            external_reference=external_reference,
            cedula_in=cedula,
            email_in=email,
        )

        params = {
            "id_organizacion": id_organizacion,
            "tracking_number": tracking_number or None,
            "external_reference": external_reference,
            "cedula": meta["cedula"],
            "email": meta["email"],
            "factura_busqueda": meta["factura"],
            "termino_producto": meta["termino_producto"],
            "reclama_compra": meta["reclama_compra"],
            "reclama_cuenta": meta["reclama_cuenta"],
            "reclama_caso": meta["reclama_caso"],
        }

        with get_external_db() as db:
            rows = db.execute(_QUERY_CONTEXT, params).mappings().all()

        context = [
            {
                "text": anonimizar_texto(row["content"]),
                "source": row["source"],
                "sort_at": row.get("sort_at"),
            }
            for row in rows
        ]

        logger.info(
            "Contexto empresarial recuperado optimizado: org=%s, radicado=%s, cedula=%s, email=%s, registros=%s",
            id_organizacion,
            tracking_number,
            meta["cedula"],
            meta["email"],
            len(context),
        )
        return context
