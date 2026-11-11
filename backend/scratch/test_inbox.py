import psycopg
import json

conn = psycopg.connect('postgresql://pqr_admin:pqr_dev_password@127.0.0.1:5433/pqr_asistente')
cur = conn.cursor()

cur.execute("""
    SELECT rd.id_response, rd.id_pqr, rd.assigned_to, rd.estado, p.tracking_number,
           p.client_name, p.client_email, p.sanitized_text, p.original_text,
           u.full_name, u.role
    FROM response_draft rd
    JOIN pqr_request p ON p.id_pqr = rd.id_pqr
    LEFT JOIN usuario_sistema u ON u.id_user = rd.assigned_to
    WHERE rd.estado = 'PENDIENTE';
""")
rows = cur.fetchall()
print(f"Pending drafts: {len(rows)}")
for r in rows:
    print("Tracking:", r[4])
    print("  Assigned to:", r[9], f"({r[2]})")
    print("  client_name:", r[5])
    print("  client_email:", r[6])
    print("  sanitized_text[:60]:", repr((r[7] or '')[:60]))
    print("  original_text[:60]:", repr((r[8] or '')[:60]))

conn.close()
