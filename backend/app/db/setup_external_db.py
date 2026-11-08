"""Script para inicializar y poblar la base de datos externa de la empresa (pqr_empresa_externa).

Simula datos extraídos de los sistemas de la empresa (ERP, CRM, Facturación):
- Números de cuenta y saldos
- Nombres, correos y teléfonos de contacto
- Compras con números de factura, fechas, valores, medios de pago y estado de entrega
- Casos de servicio / CRM asociados a radicados PQR
"""

import logging
import os
import sys
from datetime import date, datetime, timezone
from pathlib import Path

# Agregar directorio backend al path
directorio_backend = Path(__file__).resolve().parent.parent.parent
if str(directorio_backend) not in sys.path:
    sys.path.insert(0, str(directorio_backend))

from sqlalchemy import create_engine, text
from app.core.config import settings

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("setup_external_db")


def asegurar_base_de_datos_postgres(url_completa: str):
    """Crea la base de datos física en PostgreSQL si no existe aún."""
    import psycopg2
    from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

    # Parsear los datos de conexión desde la URL
    # Formato: postgresql://user:password@host:port/dbname
    from urllib.parse import urlparse
    parsed = urlparse(url_completa)
    db_a_crear = parsed.path.lstrip("/")
    
    logger.info("Verificando existencia de la base de datos '%s' en PostgreSQL...", db_a_crear)
    try:
        conn = psycopg2.connect(
            host=parsed.hostname or "127.0.0.1",
            port=parsed.port or 5433,
            user=parsed.username or "pqr_admin",
            password=parsed.password or "pqr_dev_password",
            dbname="postgres",
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM pg_database WHERE datname = %s;", (db_a_crear,))
            if not cur.fetchone():
                cur.execute(f'CREATE DATABASE "{db_a_crear}";')
                logger.info("Base de datos '%s' creada exitosamente en PostgreSQL.", db_a_crear)
            else:
                logger.info("La base de datos '%s' ya existe.", db_a_crear)
        conn.close()
    except Exception as e:
        logger.warning("No se pudo verificar/crear la BD en PostgreSQL directamente: %s", e)


def aplicar_esquema(engine):
    """Ejecuta el archivo DDL external_schema.sql en la base de datos externa."""
    schema_file = Path(__file__).resolve().parent / "external_schema.sql"
    if not schema_file.exists():
        raise FileNotFoundError(f"No se encontró el archivo de esquema en {schema_file}")

    with open(schema_file, "r", encoding="utf-8") as f:
        sql = f.read()

    with engine.begin() as conn:
        conn.execute(text(sql))
    logger.info("Esquema 'external_system' y tablas creadas exitosamente.")


def poblar_datos_simulados(engine, id_organizacion: str = "00b19583-2fae-4cd8-a2a1-0f16f7cef104"):
    """Inserta datos de prueba realistas simulando la información de la empresa."""
    clientes = [
        {
            "id_organizacion": id_organizacion,
            "customer_reference": "CC-1020304050",
            "cedula": "1020304050",
            "display_name": "Carlos Eduardo Restrepo Gómez",
            "email": "carlos.restrepo@gmail.com",
            "phone": "+57 311 456 7890",
            "address": "Carrera 43A # 18 Sur - 45, El Poblado",
            "city": "Medellín",
        },
        {
            "id_organizacion": id_organizacion,
            "customer_reference": "CC-1035987123",
            "cedula": "1035987123",
            "display_name": "Mariana Silva Duarte",
            "email": "mariana.silva@outlook.com",
            "phone": "+57 300 892 1144",
            "address": "Calle 116 # 15-28, Usaquén",
            "city": "Bogotá",
        },
        {
            "id_organizacion": id_organizacion,
            "customer_reference": "CC-1017849201",
            "cedula": "1017849201",
            "display_name": "Andrés Felipe Morales",
            "email": "andres.morales@empresa.com",
            "phone": "+57 315 784 9901",
            "address": "Avenida Pasoancho # 66-10",
            "city": "Cali",
        },
        {
            "id_organizacion": id_organizacion,
            "customer_reference": "CC-1088234190",
            "cedula": "1088234190",
            "display_name": "Laura Camila Valencia",
            "email": "laura.valencia@yahoo.es",
            "phone": "+57 320 634 1829",
            "address": "Calle 45 # 22-80, Cabecera",
            "city": "Bucaramanga",
        },
    ]

    cuentas = [
        {
            "id_organizacion": id_organizacion,
            "account_reference": "CTA-AHO-45892019",
            "customer_reference": "CC-1020304050",
            "account_type": "CUENTA_AHORROS",
            "status": "ACTIVA",
            "balance": 3450000.00,
            "currency": "COP",
            "opened_at": date(2023, 5, 12),
        },
        {
            "id_organizacion": id_organizacion,
            "account_reference": "TC-ORO-88419201",
            "customer_reference": "CC-1020304050",
            "account_type": "TARJETA_CREDITO_ORO",
            "status": "ACTIVA",
            "balance": 1820000.00,
            "currency": "COP",
            "opened_at": date(2024, 2, 20),
        },
        {
            "id_organizacion": id_organizacion,
            "account_reference": "CTA-CTE-99120412",
            "customer_reference": "CC-1035987123",
            "account_type": "CUENTA_CORRIENTE",
            "status": "ACTIVA",
            "balance": 1200000.00,
            "currency": "COP",
            "opened_at": date(2022, 11, 5),
        },
        {
            "id_organizacion": id_organizacion,
            "account_reference": "CTA-AHO-11029384",
            "customer_reference": "CC-1017849201",
            "account_type": "CUENTA_AHORROS",
            "status": "BLOQUEADA_PREVENTIVA",
            "balance": 520000.00,
            "currency": "COP",
            "opened_at": date(2024, 6, 18),
        },
        {
            "id_organizacion": id_organizacion,
            "account_reference": "CTA-AHO-77291034",
            "customer_reference": "CC-1088234190",
            "account_type": "CUENTA_AHORROS",
            "status": "ACTIVA",
            "balance": 4800000.00,
            "currency": "COP",
            "opened_at": date(2023, 9, 30),
        },
    ]

    compras = [
        {
            "id_organizacion": id_organizacion,
            "purchase_reference": "ORD-2026-90412",
            "invoice_number": "FAC-2026-003891",
            "customer_reference": "CC-1020304050",
            "account_reference": "TC-ORO-88419201",
            "product_name": "Nevera No Frost 400L Inverter Titanio",
            "status": "PAGADO",
            "purchase_date": date(2026, 10, 10),
            "amount": 2450000.00,
            "currency": "COP",
            "payment_method": "TARJETA_CREDITO_VISA",
            "payment_details": "Aprobación #98231 - 6 cuotas mensuales",
            "delivery_status": "ENTREGADO",
            "delivery_address": "Carrera 43A # 18 Sur - 45, El Poblado, Medellín",
            "channel": "ONLINE",
        },
        {
            "id_organizacion": id_organizacion,
            "purchase_reference": "ORD-2026-91823",
            "invoice_number": "FAC-2026-004512",
            "customer_reference": "CC-1020304050",
            "account_reference": "CTA-AHO-45892019",
            "product_name": "Smart TV 55 Pulgadas 4K UHD Cristal",
            "status": "PAGADO",
            "purchase_date": date(2026, 10, 28),
            "amount": 1890000.00,
            "currency": "COP",
            "payment_method": "TARJETA_CREDITO_VISA",
            "payment_details": "Aprobación #891230 - 6 cuotas mensuales",
            "delivery_status": "ENTREGADO",
            "delivery_address": "Carrera 43A # 18 Sur - 45, El Poblado, Medellín",
            "channel": "ONLINE",
        },
        {
            "id_organizacion": id_organizacion,
            "purchase_reference": "ORD-2026-88710",
            "invoice_number": "FAC-2026-003102",
            "customer_reference": "CC-1035987123",
            "account_reference": "CTA-CTE-99120412",
            "product_name": "Portátil Ultra Delgado 16GB RAM 512GB SSD",
            "status": "PAGADO",
            "purchase_date": date(2026, 9, 15),
            "amount": 3200000.00,
            "currency": "COP",
            "payment_method": "TARJETA_DEBITO_MASTERCARD",
            "payment_details": "Autorización #441203 en terminal físico",
            "delivery_status": "ENTREGADO",
            "delivery_address": "Calle 116 # 15-28, Usaquén, Bogotá",
            "channel": "TIENDA_FISICA",
        },
        {
            "id_organizacion": id_organizacion,
            "purchase_reference": "ORD-2026-92001",
            "invoice_number": "FAC-2026-004901",
            "customer_reference": "CC-1017849201",
            "account_reference": None,
            "product_name": "Horno Microondas Inverter 32L Silver",
            "status": "RECLAMADO",
            "purchase_date": date(2026, 11, 1),
            "amount": 450000.00,
            "currency": "COP",
            "payment_method": "EFECTIVO_PUNTO_BALOTO",
            "payment_details": "Convenio 110293 Referencia 92001 Baloto",
            "delivery_status": "RETRASADO",
            "delivery_address": "Avenida Pasoancho # 66-10, Cali",
            "channel": "APP_MOVIL",
        },
        {
            "id_organizacion": id_organizacion,
            "purchase_reference": "ORD-2026-91045",
            "invoice_number": "FAC-2026-004118",
            "customer_reference": "CC-1088234190",
            "account_reference": "CTA-AHO-77291034",
            "product_name": "Smart TV 55 Pulgadas 4K UHD Cristal",
            "status": "PAGADO",
            "purchase_date": date(2026, 10, 22),
            "amount": 1650000.00,
            "currency": "COP",
            "payment_method": "PSE_TRANSFERENCIA_DAVIVIENDA",
            "payment_details": "CUS: 77291034 - Débito en línea",
            "delivery_status": "ENTREGADO",
            "delivery_address": "Calle 45 # 22-80, Cabecera, Bucaramanga",
            "channel": "ONLINE",
        },
    ]

    casos_crm = [
        {
            "id_organizacion": id_organizacion,
            "external_case_reference": "CASO-CRM-99412",
            "tracking_number": "PET-20261014-ABC123",
            "customer_reference": "CC-1020304050",
            "summary": "Cliente solicita asistencia por pantalla estrellada tras entrega de Smart TV 55 Pulgadas (Factura FAC-2026-004512).",
            "status": "EN_GESTION",
        },
        {
            "id_organizacion": id_organizacion,
            "external_case_reference": "CASO-CRM-99881",
            "tracking_number": "REC-20261102-XYZ789",
            "customer_reference": "CC-1017849201",
            "summary": "Reclamación por retraso logístico en despacho de Horno Microondas (Factura FAC-2026-004901).",
            "status": "ABIERTO",
        },
    ]

    sql_cliente = text(
        """
        INSERT INTO external_system.customer_profile
            (id_organizacion, customer_reference, cedula, display_name, email, phone, address, city)
        VALUES
            (CAST(:id_organizacion AS uuid), :customer_reference, :cedula, :display_name, :email, :phone, :address, :city)
        ON CONFLICT (id_organizacion, customer_reference) DO UPDATE
            SET cedula = EXCLUDED.cedula,
                display_name = EXCLUDED.display_name,
                email = EXCLUDED.email,
                phone = EXCLUDED.phone,
                address = EXCLUDED.address,
                city = EXCLUDED.city;
        """
    )

    sql_cuenta = text(
        """
        INSERT INTO external_system.account
            (id_organizacion, account_reference, customer_reference, account_type, status, balance, currency, opened_at)
        VALUES
            (CAST(:id_organizacion AS uuid), :account_reference, :customer_reference, :account_type, :status, :balance, :currency, :opened_at)
        ON CONFLICT (id_organizacion, account_reference) DO UPDATE
            SET status = EXCLUDED.status,
                balance = EXCLUDED.balance;
        """
    )

    sql_compra = text(
        """
        INSERT INTO external_system.purchase
            (id_organizacion, purchase_reference, invoice_number, customer_reference, account_reference,
             product_name, status, purchase_date, amount, currency, payment_method, payment_details,
             delivery_status, delivery_address, channel)
        VALUES
            (CAST(:id_organizacion AS uuid), :purchase_reference, :invoice_number, :customer_reference, :account_reference,
             :product_name, :status, :purchase_date, :amount, :currency, :payment_method, :payment_details,
             :delivery_status, :delivery_address, :channel)
        ON CONFLICT (id_organizacion, purchase_reference) DO UPDATE
            SET invoice_number = EXCLUDED.invoice_number,
                status = EXCLUDED.status,
                payment_method = EXCLUDED.payment_method,
                delivery_status = EXCLUDED.delivery_status;
        """
    )

    sql_caso = text(
        """
        INSERT INTO external_system.service_case
            (id_organizacion, external_case_reference, tracking_number, customer_reference, summary, status)
        VALUES
            (CAST(:id_organizacion AS uuid), :external_case_reference, :tracking_number, :customer_reference, :summary, :status)
        ON CONFLICT (id_organizacion, external_case_reference) DO UPDATE
            SET summary = EXCLUDED.summary,
                status = EXCLUDED.status;
        """
    )

    with engine.begin() as conn:
        for c in clientes:
            conn.execute(sql_cliente, c)
        for a in cuentas:
            conn.execute(sql_cuenta, a)
        for p in compras:
            conn.execute(sql_compra, p)
        for sc in casos_crm:
            conn.execute(sql_caso, sc)

    logger.info("Datos simulados insertados exitosamente:")
    logger.info("- %d Clientes con nombre, correo, teléfono y dirección", len(clientes))
    logger.info("- %d Cuentas con número de cuenta, tipo, estado y saldo", len(cuentas))
    logger.info("- %d Compras con número de factura, fecha, valor, medios de pago y entrega", len(compras))
    logger.info("- %d Casos de servicio CRM vinculados a radicados", len(casos_crm))


def inicializar_base_datos_externa():
    """Función principal de ejecución."""
    url = settings.external_data_url
    logger.info("Conectando a base de datos externa: %s", url)

    if url.startswith("postgresql"):
        asegurar_base_de_datos_postgres(url)

    engine = create_engine(url)
    aplicar_esquema(engine)
    poblar_datos_simulados(engine)
    logger.info("Inicialización y carga de datos completada con éxito.")


if __name__ == "__main__":
    inicializar_base_datos_externa()
