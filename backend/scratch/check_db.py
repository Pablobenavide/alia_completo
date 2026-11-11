import psycopg

conn = psycopg.connect('postgresql://pqr_admin:pqr_dev_password@127.0.0.1:5433/pqr_asistente')
cur = conn.cursor()

cur.execute("""
    SELECT tracking_number, priority, due_date, created_at
    FROM pqr_request
    WHERE tracking_number IN ('TEST-INTAKE-77324C06', 'PQRS-D8BC58AA');
""")
for r in cur.fetchall():
    print(r)

conn.close()
