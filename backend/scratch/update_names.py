import psycopg

conn = psycopg.connect('postgresql://pqr_admin:pqr_dev_password@127.0.0.1:5433/pqr_asistente')
cur = conn.cursor()

cur.execute("""
    UPDATE pqr_request p
    SET client_name = COALESCE(p.client_name, eo.payload->'variables_sistema'->>'nombre_solicitante'),
        client_email = COALESCE(p.client_email, eo.payload->'variables_sistema'->>'correo_solicitante')
    FROM event_outbox eo
    WHERE (eo.payload->>'tracking_number' = p.tracking_number OR eo.aggregate_id = p.id_pqr)
      AND eo.payload->'variables_sistema'->>'nombre_solicitante' IS NOT NULL;
""")
print(f"Updated {cur.rowcount} pqr_request rows from event_outbox.")
conn.commit()

cur.execute("""
    SELECT tracking_number, client_name, client_email, SUBSTRING(sanitized_text, 1, 50)
    FROM pqr_request
    WHERE tracking_number IN ('PQRS-D8BC58AA', 'TEST-INTAKE-77324C06', 'PET-TEST-TRANSAC-B4545E6D');
""")
for r in cur.fetchall():
    print(r)

conn.close()
