import uuid
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch, call
import pytest
from sqlalchemy import text

from app.modules.assignment.service import AsignacionService
from app.modules.intake.service import RecepcionService
from app.modules.persistence.service import PersistenciaService


def test_obtener_siguiente_analista_valida_id_organizacion():
    """Multi-tenancy: id_organizacion no puede ser None ni vacío."""
    with pytest.raises(ValueError, match="id_organizacion"):
        AsignacionService.obtener_siguiente_analista(id_organizacion=None)

    with pytest.raises(ValueError, match="id_organizacion"):
        AsignacionService.obtener_siguiente_analista(id_organizacion="")

    with pytest.raises(ValueError, match="id_organizacion"):
        AsignacionService.obtener_siguiente_analista(id_organizacion="   ")


def test_obtener_siguiente_analista_rotacion_equitativa():
    """
    Verifica que la consulta SQL ordene por:
    1. Menor cantidad de casos pendientes (distribución equitativa)
    2. Analista que hace más tiempo no recibe asignación (rotación continua)
    3. Excluya analistas inactivos y limite estrictamente a la organización
    """
    mock_db = MagicMock()
    mock_result = MagicMock()
    mock_analista = {
        "id_user": str(uuid.uuid4()),
        "full_name": "Analista Turno",
        "email": "analista@empresa.com",
        "pendientes": 0,
        "ultima_asignacion": None,
    }
    mock_result.mappings.return_value.first.return_value = mock_analista
    mock_db.execute.return_value = mock_result

    id_org = str(uuid.uuid4())
    resultado = AsignacionService.obtener_siguiente_analista(id_organizacion=id_org, db=mock_db)

    assert resultado is not None
    assert resultado["id_user"] == mock_analista["id_user"]
    assert resultado["full_name"] == "Analista Turno"

    # Verificar parámetros de la consulta SQL ejecutada
    mock_db.execute.assert_called_once()
    sql_text = str(mock_db.execute.call_args[0][0])
    params = mock_db.execute.call_args[0][1]

    assert params["id_organizacion"] == id_org
    assert "u.id_organizacion = :id_organizacion" in sql_text
    assert "u.role = 'ANALISTA'" in sql_text
    assert "u.activo = TRUE" in sql_text
    assert "pendientes ASC" in sql_text
    assert "ultima_asignacion ASC NULLS FIRST" in sql_text


def test_obtener_siguiente_analista_sin_analistas_activos():
    """Si no hay analistas activos en la organización, retorna None sin fallar."""
    mock_db = MagicMock()
    mock_result = MagicMock()
    mock_result.mappings.return_value.first.return_value = None
    mock_db.execute.return_value = mock_result

    resultado = AsignacionService.obtener_siguiente_analista(
        id_organizacion=str(uuid.uuid4()), db=mock_db
    )
    assert resultado is None


def test_asignar_siguiente_pqr_pendiente_valida_parametros():
    """Valida que id_analista e id_organizacion sean obligatorios."""
    with pytest.raises(ValueError, match="id_analista"):
        AsignacionService.asignar_siguiente_pqr_pendiente_a_analista(
            id_analista=None, id_organizacion="org-1"
        )

    with pytest.raises(ValueError, match="id_organizacion"):
        AsignacionService.asignar_siguiente_pqr_pendiente_a_analista(
            id_analista="user-1", id_organizacion=""
        )


def test_asignar_siguiente_pqr_excluye_analista_inactivo_o_de_otra_org():
    """Un analista inactivo o que pertenezca a otra organización no puede ser autoasignado."""
    mock_db = MagicMock()
    # Mock donde la validación del analista activo devuelve None
    mock_result_val = MagicMock()
    mock_result_val.mappings.return_value.first.return_value = None
    mock_db.execute.return_value = mock_result_val

    resultado = AsignacionService.asignar_siguiente_pqr_pendiente_a_analista(
        id_analista=str(uuid.uuid4()),
        id_organizacion=str(uuid.uuid4()),
        db=mock_db,
    )
    assert resultado is None
    # No debe intentar buscar borradores ni ejecutar UPDATE
    assert mock_db.execute.call_count == 1


def test_asignar_siguiente_pqr_pendiente_asigna_caso_desasignado():
    """
    Cuando un analista activo solicita la siguiente PQR y hay borradores desasignados:
    1. Selecciona el siguiente borrador con FOR UPDATE SKIP LOCKED
    2. Actualiza response_draft.assigned_to con el id del analista
    3. Registra en audit_log la acción ASSIGNED indicando el analista y timestamp
    """
    id_analista = str(uuid.uuid4())
    id_org = str(uuid.uuid4())
    id_response = str(uuid.uuid4())
    id_pqr = str(uuid.uuid4())
    tracking = "PET-20261030-001"

    mock_db = MagicMock()

    # 1. Validación analista activo
    res_analista = MagicMock()
    res_analista.mappings.return_value.first.return_value = {
        "id_user": id_analista,
        "full_name": "Carlos Gomez",
        "email": "carlos@empresa.com",
    }

    # 2. Búsqueda de borrador desasignado
    res_borrador = MagicMock()
    res_borrador.mappings.return_value.first.return_value = {
        "id_response": id_response,
        "id_pqr": id_pqr,
        "tracking_number": tracking,
    }

    # 3. UPDATE y 4. INSERT audit_log
    res_update = MagicMock()
    res_audit = MagicMock()

    mock_db.execute.side_effect = [res_analista, res_borrador, res_update, res_audit]

    resultado = AsignacionService.asignar_siguiente_pqr_pendiente_a_analista(
        id_analista=id_analista,
        id_organizacion=id_org,
        db=mock_db,
    )

    assert resultado is not None
    assert resultado["id_response"] == id_response
    assert resultado["id_pqr"] == id_pqr
    assert resultado["tracking_number"] == tracking
    assert resultado["assigned_to"] == id_analista

    assert mock_db.execute.call_count == 4

    # Verificar UPDATE de asignación
    update_call = mock_db.execute.call_args_list[2]
    update_sql = str(update_call[0][0])
    update_params = update_call[0][1]
    assert "UPDATE response_draft" in update_sql
    assert update_params["id_response"] == id_response
    assert (update_params.get("id_analista") or update_params.get("id_user")) == id_analista

    # Verificar INSERT en audit_log
    audit_call = mock_db.execute.call_args_list[3]
    audit_sql = str(audit_call[0][0])
    audit_params = audit_call[0][1]
    assert "INSERT INTO audit_log" in audit_sql
    assert audit_params["id_pqr"] == id_pqr
    assert audit_params["id_response"] == id_response
    assert audit_params["performed_by"] == id_analista


def test_asignar_siguiente_pqr_rebalanceo_cuando_analista_tiene_cero_pendientes():
    """
    Si no hay casos desasignados pero el analista tiene 0 pendientes y otro analista
    de la misma org tiene sobrecarga (>1 casos sin editar), rebalancea el caso más antiguo.
    """
    id_analista = str(uuid.uuid4())
    id_org = str(uuid.uuid4())
    id_response = str(uuid.uuid4())
    id_pqr = str(uuid.uuid4())

    mock_db = MagicMock()

    # 1. Validación analista activo
    res_analista = MagicMock()
    res_analista.mappings.return_value.first.return_value = {
        "id_user": id_analista,
        "full_name": "Laura Analista",
    }

    # 2. Búsqueda de borrador desasignado -> Ninguno
    res_desasignado = MagicMock()
    res_desasignado.mappings.return_value.first.return_value = None

    # 3. Consulta de pendientes actuales -> 0
    res_pendientes = MagicMock()
    res_pendientes.mappings.return_value.first.return_value = {"pendientes": 0}

    # 4. Búsqueda de rebalanceo -> Encuentra caso de analista sobrecargado
    res_rebalanceo = MagicMock()
    res_rebalanceo.mappings.return_value.first.return_value = {
        "id_response": id_response,
        "id_pqr": id_pqr,
        "tracking_number": "QUE-20261030-999",
    }

    # 5. UPDATE
    res_update = MagicMock()
    # 6. INSERT audit_log
    res_audit = MagicMock()

    mock_db.execute.side_effect = [
        res_analista,
        res_desasignado,
        res_pendientes,
        res_rebalanceo,
        res_update,
        res_audit,
    ]

    resultado = AsignacionService.asignar_siguiente_pqr_pendiente_a_analista(
        id_analista=id_analista,
        id_organizacion=id_org,
        db=mock_db,
    )

    assert resultado is not None
    assert resultado["id_response"] == id_response
    assert resultado["assigned_to"] == id_analista
    assert mock_db.execute.call_count == 6


def test_aprobar_respuesta_dispara_autoasignacion_de_siguiente_pqr():
    """
    Criterio de aceptación 3:
    Un analista que aprueba una PQR recibe automáticamente la siguiente, sin intervención manual.
    """
    id_user = str(uuid.uuid4())
    id_org = str(uuid.uuid4())
    id_response = str(uuid.uuid4())
    id_pqr = str(uuid.uuid4())

    id_siguiente_response = str(uuid.uuid4())
    id_siguiente_pqr = str(uuid.uuid4())

    session = MagicMock()

    # _obtener_respuesta_para_revision
    row_draft = {
        "id_response": id_response,
        "id_pqr": id_pqr,
        "estado": "PENDIENTE",
        "assigned_to": id_user,
        "ia_draft_text": "Texto inicial de IA",
        "edited_text": "Texto revisado y editado",
        "final_approved_text": None,
        "id_organizacion": id_org,
    }
    res_draft = MagicMock()
    res_draft.mappings.return_value.first.return_value = row_draft

    session.execute.return_value = res_draft

    database = MagicMock()
    database.__enter__.return_value = session

    siguiente_mock = {
        "id_response": id_siguiente_response,
        "id_pqr": id_siguiente_pqr,
        "tracking_number": "PET-20261030-AUTONEXT",
        "assigned_to": id_user,
    }

    usuario = {
        "id_user": id_user,
        "id_organizacion": id_org,
        "role": "ANALISTA",
    }

    with patch("app.modules.intake.service.get_db", return_value=database), \
         patch("app.modules.intake.service.get_event_bus") as mock_bus, \
         patch("app.modules.assignment.service.AsignacionService.asignar_siguiente_pqr_pendiente_a_analista", return_value=siguiente_mock) as mock_autoasig:

        respuesta = RecepcionService.aprobar_respuesta(
            id_response=id_response,
            texto="Texto revisado y editado",
            usuario=usuario,
        )

    assert respuesta is not None
    assert respuesta.estado == "APROBADO"
    assert respuesta.reviewed_by_user == id_user
    assert respuesta.siguiente_pqr == siguiente_mock
    assert mock_autoasig.called
    kwargs = mock_autoasig.call_args[1]
    assert kwargs["id_organizacion"] == id_org
    assert (kwargs.get("id_analista") or kwargs.get("id_user")) == id_user
    assert kwargs["db"] == session


def test_guardar_borrador_registra_analista_en_audit_log():
    """
    Tarea 5: Registrar en el historial a quién quedó asignado cada borrador y cuándo.
    Verifica que en audit_log performed_by sea el UUID del analista asignado.
    """
    id_pqr = str(uuid.uuid4())
    id_analista = str(uuid.uuid4())

    session = MagicMock()
    res_none = MagicMock()
    res_none.mappings.return_value.first.return_value = None
    res_verified = MagicMock()
    res_verified.mappings.return_value.first.return_value = {"id_response": "resp-1", "ia_draft_text": "Borrador generado por IA"}
    session.execute.side_effect = lambda query, params=None: (
        res_none if "WHERE id_pqr" in str(query) else res_verified
    )
    database = MagicMock()
    database.__enter__.return_value = session

    with patch("app.modules.persistence.service.get_db", return_value=database):
        id_resp = PersistenciaService.guardar_borrador_y_metricas(
            id_pqr=id_pqr,
            ia_draft_text="Borrador generado por IA",
            assigned_to_user_id=id_analista,
            prompt_tokens=100,
            completion_tokens=50,
            latency_ms=200,
            ai_model_version="gpt-4",
        )

    assert id_resp is not None
    # Verificar que entre las llamadas a execute, la de 'ASSIGNED' tenga performed_by = id_analista
    llamadas = session.execute.call_args_list
    audit_assigned_call = None
    for call_args in llamadas:
        sql = str(call_args[0][0])
        params = call_args[0][1] if len(call_args[0]) > 1 else {}
        if "INSERT INTO audit_log" in sql and "'ASSIGNED'" in sql:
            audit_assigned_call = params
            break

    assert audit_assigned_call is not None
    assert audit_assigned_call["performed_by"] == id_analista
    assert audit_assigned_call["id_pqr"] == id_pqr


def test_criterio_1_ningun_borrador_visible_para_mas_de_un_analista():
    """
    Criterio de Aceptación 1:
    Ningún borrador queda visible para más de un analista a la vez.
    Si un analista consulta un borrador que está asignado a otro, la consulta retorna None.
    """
    id_analista_asignado = str(uuid.uuid4())
    id_analista_intruso = str(uuid.uuid4())
    id_org = str(uuid.uuid4())
    id_response = str(uuid.uuid4())

    session = MagicMock()
    # Mock de borrador asignado a id_analista_asignado
    session.execute.return_value.mappings.return_value.first.return_value = {
        "id_response": id_response,
        "id_pqr": str(uuid.uuid4()),
        "tracking_number": "PET-20261030-SEC01",
        "ticket_type": "PETITION",
        "priority": "HIGH",
        "department_code": "GENERAL",
        "due_date": None,
        "created_at": datetime.now(timezone.utc),
        "sanitized_text": "Texto",
        "ia_draft_text": "Borrador confidencial",
        "edited_text": None,
        "final_approved_text": None,
        "estado": "PENDIENTE",
        "was_modified": False,
        "assigned_to": id_analista_asignado,
        "reviewed_by_user": None,
        "asignado_a": "Analista Autorizado",
        "respondido_por": None,
    }

    database = MagicMock()
    database.__enter__.return_value = session

    with patch("app.modules.intake.service.get_db", return_value=database):
        # 1. El analista intruso NO debe poder ver el borrador
        detalle_intruso = RecepcionService.consultar_detalle_borrador(
            id_response=id_response,
            usuario={
                "id_user": id_analista_intruso,
                "id_organizacion": id_org,
                "role": "ANALISTA",
            },
        )
        assert detalle_intruso is None

        # 2. El analista asignado SÍ puede ver su borrador
        detalle_autorizado = RecepcionService.consultar_detalle_borrador(
            id_response=id_response,
            usuario={
                "id_user": id_analista_asignado,
                "id_organizacion": id_org,
                "role": "ANALISTA",
            },
        )
        assert detalle_autorizado is not None
        assert detalle_autorizado["assigned_to"] == id_analista_asignado


def test_criterio_2_rotacion_nunca_cruza_analistas_de_distintas_organizaciones():
    """
    Criterio de Aceptación 2:
    La rotación nunca cruza analistas de distintas organizaciones.
    """
    id_org_a = str(uuid.uuid4())
    id_org_b = str(uuid.uuid4())
    id_analista_org_b = str(uuid.uuid4())

    mock_db = MagicMock()
    # Si intentamos autoasignar un analista de Org B en un flujo de Org A, la validación falla
    res_validacion = MagicMock()
    res_validacion.mappings.return_value.first.return_value = None  # No pertenece a Org A
    mock_db.execute.return_value = res_validacion

    resultado = AsignacionService.asignar_siguiente_pqr_a_analista(
        id_organizacion=id_org_a,
        id_analista=id_analista_org_b,
        db=mock_db,
    )

    assert resultado is None
    # Verifica que la consulta SQL verificó estrictamente id_organizacion = :id_organizacion
    query_sql = str(mock_db.execute.call_args[0][0])
    params = mock_db.execute.call_args[0][1]
    assert "u.id_organizacion = :id_organizacion" in query_sql or "id_organizacion = :id_organizacion" in query_sql
    assert params["id_organizacion"] == id_org_a
    assert params["id_user"] == id_analista_org_b

