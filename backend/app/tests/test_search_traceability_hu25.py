from contextlib import contextmanager
from datetime import datetime, timezone, date
from uuid import UUID

import pytest
from fastapi import HTTPException

from app.api.v1.endpoints import search
from app.db.postgres import set_db_override
from app.modules.search.schemas import (
    TicketBusquedaResponse,
    TicketHistorialResponse,
    ListaTicketsBusquedaResponse,
)
from app.modules.search.service import BusquedaTicketService

# UUIDs fijos de prueba
ID_ORGANIZACION = UUID("10000000-0000-0000-0000-000000000001")
ID_OTRA_ORGANIZACION = UUID("10000000-0000-0000-0000-000000000099")

ID_MAESTRO = UUID("20000000-0000-0000-0000-000000000001")
ID_SUPERVISOR_1 = UUID("30000000-0000-0000-0000-000000000001")
ID_SUPERVISOR_2 = UUID("30000000-0000-0000-0000-000000000002")

ID_ANALISTA_1 = UUID("40000000-0000-0000-0000-000000000001")  # Supervisado por SUPERVISOR_1
ID_ANALISTA_2 = UUID("40000000-0000-0000-0000-000000000002")  # Supervisado por SUPERVISOR_2

ID_PQR_1 = UUID("50000000-0000-0000-0000-000000000001")  # Asignada a ANALISTA_1
ID_PQR_2 = UUID("50000000-0000-0000-0000-000000000002")  # Asignada a ANALISTA_2
ID_PQR_OTRA_ORG = UUID("50000000-0000-0000-0000-000000000099")

class ResultadoDB:
    def __init__(self, row=None, rows=None):
        self._row = row
        self._rows = rows if rows is not None else ([row] if row else [])

    def mappings(self):
        return self

    def first(self):
        return self._row

    def all(self):
        return self._rows

class FakeDBSearch:
    def __init__(self, tickets_db, eventos_db=None):
        self.tickets_db = tickets_db
        self.eventos_db = eventos_db or {}

    def execute(self, statement, params=None):
        sql = str(statement)
        params = params or {}

        # 1. Consulta principal de ticket por tracking
        if "FROM pqr_request p" in sql and "WHERE p.id_organizacion = :id_organizacion" in sql and "ORDER BY" not in sql:
            t_num = params.get("tracking_number")
            t_raw = params.get("tracking_number_raw")
            org_id = str(params.get("id_organizacion"))

            for key, row in self.tickets_db.items():
                k_num, k_org = key
                if str(k_org) == org_id and (
                    k_num.upper() == str(t_num).upper()
                    or str(row["id_pqr"]) == str(t_raw)
                ):
                    return ResultadoDB(row=row)
            return ResultadoDB(row=None)

        # 2. Historial de eventos / auditoría
        if "FROM audit_log a" in sql and "UNION ALL" in sql:
            pqr_id = str(params.get("id_pqr"))
            eventos = self.eventos_db.get(pqr_id, [])
            return ResultadoDB(rows=eventos)

        # 3. Verificación de historial de equipo del supervisor
        if "WHERE a.supervisor_asignado = :id_supervisor" in sql:
            return ResultadoDB(row=None)

        # 4. Verificación de historial propio del analista
        if "WHERE act.id_actor = :id_usuario" in sql:
            return ResultadoDB(row=None)

        # 5. Listado de tickets
        if "FROM pqr_request p" in sql and "ORDER BY" in sql:
            org_id = str(params.get("id_organizacion"))
            id_sup = params.get("id_supervisor")
            id_usr = params.get("id_usuario")

            filtrados = []
            for (_, k_org), row in self.tickets_db.items():
                if str(k_org) != org_id:
                    continue
                if id_usr and str(row.get("assigned_to")) != str(id_usr) and str(row.get("reviewed_by_user")) != str(id_usr):
                    continue
                if id_sup and str(row.get("id_supervisor_analista")) != str(id_sup) and str(row.get("id_supervisor_revisor")) != str(id_sup):
                    continue
                filtrados.append(row)
            return ResultadoDB(rows=filtrados)

        return ResultadoDB(row=None)

def build_fixture_data():
    ticket_1 = {
        "id_pqr": ID_PQR_1,
        "id_organizacion": ID_ORGANIZACION,
        "tracking_number": "PET-2026-001",
        "ticket_type": "PETITION",
        "priority": "HIGH",
        "department_code": "ATENCION_CLIENTE",
        "due_date": date(2026, 11, 15),
        "sanitized_text": "Solicitud de información sobre cobro",
        "original_text": "Mi cédula es 10203040 y exijo información de cobro",
        "created_at": datetime(2026, 10, 20, 10, 0, tzinfo=timezone.utc),
        "updated_at": datetime(2026, 10, 21, 12, 0, tzinfo=timezone.utc),
        "id_response": UUID("60000000-0000-0000-0000-000000000001"),
        "ia_draft_text": "Borrador generado por IA.",
        "edited_text": "Respuesta editada por analista 1.",
        "final_approved_text": "Respuesta final aprobada por analista 1.",
        "was_modified": True,
        "estado_borrador": "APROBADO",
        "assigned_to": ID_ANALISTA_1,
        "reviewed_by_user": ID_ANALISTA_1,
        "analista_asignado": "Carlos Analista",
        "email_analista_asignado": "carlos@test.com",
        "id_supervisor_analista": ID_SUPERVISOR_1,
        "nombre_supervisor": "Laura Supervisora 1",
        "respondido_por": "Carlos Analista",
        "id_supervisor_revisor": ID_SUPERVISOR_1,
    }

    ticket_2 = {
        "id_pqr": ID_PQR_2,
        "id_organizacion": ID_ORGANIZACION,
        "tracking_number": "QUE-2026-002",
        "ticket_type": "COMPLAINT",
        "priority": "MEDIUM",
        "department_code": "FACTURACION",
        "due_date": date(2026, 11, 20),
        "sanitized_text": "Queja sobre demora en facturación",
        "original_text": "Queja sin anonimizar",
        "created_at": datetime(2026, 10, 22, 9, 0, tzinfo=timezone.utc),
        "updated_at": datetime(2026, 10, 22, 9, 30, tzinfo=timezone.utc),
        "id_response": UUID("60000000-0000-0000-0000-000000000002"),
        "ia_draft_text": "Borrador de queja por IA.",
        "edited_text": None,
        "final_approved_text": None,
        "was_modified": False,
        "estado_borrador": "PENDIENTE",
        "assigned_to": ID_ANALISTA_2,
        "reviewed_by_user": None,
        "analista_asignado": "Maria Analista",
        "email_analista_asignado": "maria@test.com",
        "id_supervisor_analista": ID_SUPERVISOR_2,
        "nombre_supervisor": "Pedro Supervisor 2",
        "respondido_por": None,
        "id_supervisor_revisor": None,
    }

    ticket_otra_org = {
        "id_pqr": ID_PQR_OTRA_ORG,
        "id_organizacion": ID_OTRA_ORGANIZACION,
        "tracking_number": "REC-2026-999",
        "ticket_type": "CLAIM",
        "priority": "URGENT",
        "department_code": "GARANTIAS",
        "due_date": date(2026, 11, 5),
        "sanitized_text": "Reclamo en otra organización",
        "original_text": "Reclamo original otra org",
        "created_at": datetime(2026, 10, 15, 8, 0, tzinfo=timezone.utc),
        "updated_at": None,
        "id_response": None,
        "ia_draft_text": None,
        "edited_text": None,
        "final_approved_text": None,
        "was_modified": False,
        "estado_borrador": None,
        "assigned_to": None,
        "reviewed_by_user": None,
        "analista_asignado": None,
        "email_analista_asignado": None,
        "id_supervisor_analista": None,
        "nombre_supervisor": None,
        "respondido_por": None,
        "id_supervisor_revisor": None,
    }

    eventos_pqr1 = [
        {
            "tipo": "EVENTO",
            "accion": "RECEIVED",
            "usuario": "SISTEMA",
            "fecha": datetime(2026, 10, 20, 10, 0, tzinfo=timezone.utc),
            "texto": None,
        },
        {
            "tipo": "EVENTO",
            "accion": "PII_FILTERED",
            "usuario": "MODULO_CUMPLIMIENTO",
            "fecha": datetime(2026, 10, 20, 10, 1, tzinfo=timezone.utc),
            "texto": None,
        },
        {
            "tipo": "EVENTO",
            "accion": "LLM_GENERATED",
            "usuario": "AGENTE_IA",
            "fecha": datetime(2026, 10, 20, 10, 2, tzinfo=timezone.utc),
            "texto": None,
        },
        {
            "tipo": "EVENTO",
            "accion": "ASSIGNED",
            "usuario": "SISTEMA",
            "fecha": datetime(2026, 10, 20, 10, 3, tzinfo=timezone.utc),
            "texto": None,
        },
        {
            "tipo": "REVISION",
            "accion": "EDIT",
            "usuario": "Carlos Analista",
            "fecha": datetime(2026, 10, 21, 11, 0, tzinfo=timezone.utc),
            "texto": "Respuesta editada por analista 1.",
        },
        {
            "tipo": "REVISION",
            "accion": "APPROVED",
            "usuario": "Carlos Analista",
            "fecha": datetime(2026, 10, 21, 12, 0, tzinfo=timezone.utc),
            "texto": "Respuesta final aprobada por analista 1.",
        },
    ]

    eventos_pqr2 = [
        {
            "tipo": "EVENTO",
            "accion": "RECEIVED",
            "usuario": "SISTEMA",
            "fecha": datetime(2026, 10, 22, 9, 0, tzinfo=timezone.utc),
            "texto": None,
        },
        {
            "tipo": "EVENTO",
            "accion": "ASSIGNED",
            "usuario": "SISTEMA",
            "fecha": datetime(2026, 10, 22, 9, 5, tzinfo=timezone.utc),
            "texto": None,
        },
    ]

    tickets = {
        ("PET-2026-001", str(ID_ORGANIZACION)): ticket_1,
        ("QUE-2026-002", str(ID_ORGANIZACION)): ticket_2,
        ("REC-2026-999", str(ID_OTRA_ORGANIZACION)): ticket_otra_org,
    }

    eventos = {
        str(ID_PQR_1): eventos_pqr1,
        str(ID_PQR_2): eventos_pqr2,
    }

    return tickets, eventos

@contextmanager
def db_context(fake_db):
    yield fake_db

@pytest.fixture(autouse=True)
def setup_fake_db():
    tickets, eventos = build_fixture_data()
    fake_db = FakeDBSearch(tickets, eventos)
    set_db_override(lambda: db_context(fake_db))
    yield fake_db
    set_db_override(None)

def usuario_maestro():
    return {
        "id_user": ID_MAESTRO,
        "id_organizacion": ID_ORGANIZACION,
        "role": "MAESTRO",
        "activo": True,
    }

def usuario_supervisor_1():
    return {
        "id_user": ID_SUPERVISOR_1,
        "id_organizacion": ID_ORGANIZACION,
        "role": "SUPERVISOR",
        "activo": True,
    }

def usuario_supervisor_2():
    return {
        "id_user": ID_SUPERVISOR_2,
        "id_organizacion": ID_ORGANIZACION,
        "role": "SUPERVISOR",
        "activo": True,
    }

def usuario_analista_1():
    return {
        "id_user": ID_ANALISTA_1,
        "id_organizacion": ID_ORGANIZACION,
        "role": "ANALISTA",
        "activo": True,
    }

def usuario_analista_2():
    return {
        "id_user": ID_ANALISTA_2,
        "id_organizacion": ID_ORGANIZACION,
        "role": "ANALISTA",
        "activo": True,
    }

# =========================================================================
# 1. CRITERIO DE ACEPTACIÓN: Rol MAESTRO ve siempre la trazabilidad completa
#    de cualquier ticket de su organización
# =========================================================================
def test_maestro_ve_trazabilidad_completa_cualquier_ticket_organizacion(setup_fake_db):
    res1 = BusquedaTicketService.buscar_por_tracking(
        tracking_number="PET-2026-001",
        usuario=usuario_maestro(),
    )
    assert res1.tracking_number == "PET-2026-001"
    assert res1.tiene_trazabilidad_completa is True
    assert res1.historial is not None
    assert len(res1.historial) == 6
    assert res1.estado == "APROBADO"
    assert res1.texto_respuesta == "Respuesta final aprobada por analista 1."
    assert res1.analista_asignado == "Carlos Analista"

    res2 = BusquedaTicketService.buscar_por_tracking(
        tracking_number="QUE-2026-002",
        usuario=usuario_maestro(),
    )
    assert res2.tracking_number == "QUE-2026-002"
    assert res2.tiene_trazabilidad_completa is True
    assert res2.historial is not None
    assert len(res2.historial) == 2
    assert res2.analista_asignado == "Maria Analista"

# =========================================================================
# 2. CRITERIO DE ACEPTACIÓN: Un supervisor NUNCA ve la trazabilidad
#    de un ticket que no pertenece a su equipo
# =========================================================================
def test_supervisor_ve_trazabilidad_de_su_equipo(setup_fake_db):
    res = BusquedaTicketService.buscar_por_tracking(
        tracking_number="PET-2026-001",
        usuario=usuario_supervisor_1(),
    )
    assert res.tracking_number == "PET-2026-001"
    assert res.tiene_trazabilidad_completa is True
    assert res.historial is not None
    assert len(res.historial) == 6

def test_supervisor_nunca_ve_ticket_ajeno_a_su_equipo(setup_fake_db):
    with pytest.raises(HTTPException) as exc_info:
        BusquedaTicketService.buscar_por_tracking(
            tracking_number="QUE-2026-002",
            usuario=usuario_supervisor_1(),
        )

    assert exc_info.value.status_code == 404
    assert "no encontrado o fuera de su alcance" in exc_info.value.detail

def test_supervisor_nunca_ve_historial_completo_de_ticket_ajeno(setup_fake_db):
    with pytest.raises(HTTPException) as exc_info:
        BusquedaTicketService.consultar_historial_completo(
            tracking_number="QUE-2026-002",
            usuario=usuario_supervisor_1(),
        )

    assert exc_info.value.status_code == 404

# =========================================================================
# 3. REQUISITO: Alcance del ANALISTA (solo ve estado y respuesta de lo propio,
#    sin línea de tiempo completa)
# =========================================================================
def test_analista_ve_estado_y_respuesta_de_ticket_propio(setup_fake_db):
    res = BusquedaTicketService.buscar_por_tracking(
        tracking_number="PET-2026-001",
        usuario=usuario_analista_1(),
    )
    assert res.tracking_number == "PET-2026-001"
    assert res.estado == "APROBADO"
    assert res.texto_respuesta == "Respuesta final aprobada por analista 1."
    assert res.tiene_trazabilidad_completa is False
    assert res.historial is None

def test_analista_no_puede_consultar_ticket_de_otro_analista(setup_fake_db):
    with pytest.raises(HTTPException) as exc_info:
        BusquedaTicketService.buscar_por_tracking(
            tracking_number="QUE-2026-002",
            usuario=usuario_analista_1(),
        )

    assert exc_info.value.status_code == 404
    assert "no encontrado o fuera de su alcance" in exc_info.value.detail

def test_analista_recibe_403_al_solicitar_historial_completo(setup_fake_db):
    with pytest.raises(HTTPException) as exc_info:
        BusquedaTicketService.consultar_historial_completo(
            tracking_number="PET-2026-001",
            usuario=usuario_analista_1(),
        )

    assert exc_info.value.status_code == 403
    assert "no tiene permiso para consultar la línea de tiempo completa" in exc_info.value.detail

# =========================================================================
# 4. SEGURIDAD: Aislamiento multi-tenancy e inexistencia
# =========================================================================
def test_ticket_inexistente_retorna_404(setup_fake_db):
    with pytest.raises(HTTPException) as exc_info:
        BusquedaTicketService.buscar_por_tracking(
            tracking_number="INEXISTENTE-999",
            usuario=usuario_maestro(),
        )

    assert exc_info.value.status_code == 404

def test_ticket_de_otra_organizacion_retorna_404_para_cualquier_rol(setup_fake_db):
    with pytest.raises(HTTPException) as exc_info:
        BusquedaTicketService.buscar_por_tracking(
            tracking_number="REC-2026-999",
            usuario=usuario_maestro(),
        )

    assert exc_info.value.status_code == 404

def test_busqueda_con_radicado_vacio_retorna_400(setup_fake_db):
    with pytest.raises(HTTPException) as exc_info:
        BusquedaTicketService.buscar_por_tracking(
            tracking_number="   ",
            usuario=usuario_maestro(),
        )

    assert exc_info.value.status_code == 400
    assert "no puede estar vacío" in exc_info.value.detail

# =========================================================================
# 5. INTEGRACIÓN DIRECTA DE ENDPOINTS FASTAPI
# =========================================================================
def test_endpoint_buscar_ticket_por_radicado_maestro(setup_fake_db):
    res = search.buscar_ticket_por_radicado(
        tracking_number="PET-2026-001",
        usuario=usuario_maestro(),
    )
    assert res.tracking_number == "PET-2026-001"
    assert res.tiene_trazabilidad_completa is True
    assert len(res.historial) == 6

def test_endpoint_buscar_ticket_ruta_search(setup_fake_db):
    res = search.buscar_ticket_ruta_search(
        tracking_number="PET-2026-001",
        usuario=usuario_maestro(),
    )
    assert res.tracking_number == "PET-2026-001"

def test_endpoint_buscar_ticket_query_param(setup_fake_db):
    res = search.buscar_ticket_query_param(
        tracking_number="PET-2026-001",
        usuario=usuario_maestro(),
    )
    assert res.tracking_number == "PET-2026-001"

def test_endpoint_consultar_historial_supervisor_equipo(setup_fake_db):
    res = search.consultar_historial_por_ticket(
        tracking_number="PET-2026-001",
        usuario=usuario_supervisor_1(),
    )
    assert res.status == "success"
    assert res.tiene_trazabilidad_completa is True
    assert res.total == 6

def test_endpoint_consultar_historial_supervisor_fuera_de_equipo_404(setup_fake_db):
    with pytest.raises(HTTPException) as exc:
        search.consultar_historial_por_ticket(
            tracking_number="QUE-2026-002",
            usuario=usuario_supervisor_1(),
        )
    assert exc.value.status_code == 404

def test_endpoint_consultar_historial_analista_403(setup_fake_db):
    with pytest.raises(HTTPException) as exc:
        search.consultar_historial_por_ticket(
            tracking_number="PET-2026-001",
            usuario=usuario_analista_1(),
        )
    assert exc.value.status_code == 403

def test_endpoint_listar_tickets_filtrado_por_rol(setup_fake_db):
    # Maestro ve los 2 tickets de su organización
    resp_m = search.listar_o_buscar_tickets(
        tracking_number=None,
        limit=100,
        offset=0,
        usuario=usuario_maestro(),
    )
    assert resp_m.total == 2

    # Supervisor 1 ve solo 1 ticket (el de su equipo)
    resp_s1 = search.listar_o_buscar_tickets(
        tracking_number=None,
        limit=100,
        offset=0,
        usuario=usuario_supervisor_1(),
    )
    assert resp_s1.total == 1
    assert resp_s1.tickets[0].tracking_number == "PET-2026-001"

    # Analista 1 ve solo 1 ticket (el suyo asignado)
    resp_a1 = search.listar_o_buscar_tickets(
        tracking_number=None,
        limit=100,
        offset=0,
        usuario=usuario_analista_1(),
    )
    assert resp_a1.total == 1
    assert resp_a1.tickets[0].tracking_number == "PET-2026-001"
