from contextlib import contextmanager
from datetime import datetime, timezone
from uuid import UUID
import pytest
from fastapi import HTTPException

from app.api.v1.endpoints import auth, users
from app.core.config import settings
from app.core.email import EmailService
import hashlib

ID_MAESTRO = UUID("00000000-0000-0000-0000-000000000001")
ID_OTRO_MAESTRO = UUID("00000000-0000-0000-0000-000000000002")
ID_ORGANIZACION = UUID("00000000-0000-0000-0000-000000000010")
ID_OTRA_ORGANIZACION = UUID("00000000-0000-0000-0000-000000000020")
ID_SUPERVISOR_1 = UUID("00000000-0000-0000-0000-000000000101")
ID_SUPERVISOR_2 = UUID("00000000-0000-0000-0000-000000000102")
ID_ANALISTA_ASIGNADO = UUID("00000000-0000-0000-0000-000000000201")
ID_ANALISTA_NO_ASIGNADO = UUID("00000000-0000-0000-0000-000000000202")

class Resultado:
    def __init__(self, row=None, rows=None):
        self.row = row
        self.rows = rows or []

    def mappings(self):
        return self

    def first(self):
        return self.row

    def all(self):
        return self.rows

class FakeDB:
    def __init__(self, target_user=None, history_rows=None, token_row=None):
        self.target_user = target_user
        self.history_rows = history_rows or []
        self.token_row = token_row
        self.statements = []
        self.committed = False

    def execute(self, statement, params=None):
        sql = str(statement)
        self.statements.append((sql, params or {}))
        if "FROM usuario_sistema" in sql:
            return Resultado(row=self.target_user)
        if "FROM password_reset_history" in sql:
            return Resultado(rows=self.history_rows)
        if "FROM password_reset_token" in sql:
            return Resultado(row=self.token_row)
        return Resultado()

    def commit(self):
        self.committed = True

@contextmanager
def db_context(db):
    yield db

def usuario_context(user_id, role, org_id=ID_ORGANIZACION):
    return {
        "id_user": user_id,
        "role": role,
        "id_organizacion": org_id,
        "activo": True,
    }

def test_supervisor_restablece_contrasena_analista_asignado(monkeypatch):
    db = FakeDB(
        target_user={
            "id_user": ID_ANALISTA_ASIGNADO,
            "role": "ANALISTA",
            "activo": True,
            "supervisor_asignado": ID_SUPERVISOR_1,
            "id_organizacion": ID_ORGANIZACION,
        }
    )
    monkeypatch.setattr(users, "get_db", lambda: db_context(db))

    operador = usuario_context(ID_SUPERVISOR_1, "SUPERVISOR")
    res = users.restablecer_contrasena_usuario(
        ID_ANALISTA_ASIGNADO,
        users.RestablecerContrasenaUsuario(new_password="newsecret123"),
        operador,
    )

    assert res["id_usuario"] == str(ID_ANALISTA_ASIGNADO)
    assert db.committed is True
    # Verificamos update de usuario_sistema
    update_pwd = next(p for sql, p in db.statements if "UPDATE usuario_sistema" in sql)
    assert update_pwd["id_usuario"] == ID_ANALISTA_ASIGNADO
    # Verificamos revocacion de sesiones
    revoke_session = next(p for sql, p in db.statements if "UPDATE auth_session" in sql)
    assert revoke_session["id_usuario"] == ID_ANALISTA_ASIGNADO
    # Verificamos insercion en historial
    insert_hist = next(p for sql, p in db.statements if "INSERT INTO password_reset_history" in sql)
    assert insert_hist["id_usuario"] == ID_ANALISTA_ASIGNADO
    assert insert_hist["restablecido_por"] == ID_SUPERVISOR_1

def test_supervisor_no_puede_restablecer_analista_no_asignado(monkeypatch):
    db = FakeDB(
        target_user={
            "id_user": ID_ANALISTA_NO_ASIGNADO,
            "role": "ANALISTA",
            "activo": True,
            "supervisor_asignado": ID_SUPERVISOR_2,  # asignado a otro supervisor
            "id_organizacion": ID_ORGANIZACION,
        }
    )
    monkeypatch.setattr(users, "get_db", lambda: db_context(db))

    operador = usuario_context(ID_SUPERVISOR_1, "SUPERVISOR")
    with pytest.raises(HTTPException) as exc_info:
        users.restablecer_contrasena_usuario(
            ID_ANALISTA_NO_ASIGNADO,
            users.RestablecerContrasenaUsuario(new_password="newsecret123"),
            operador,
        )

    assert exc_info.value.status_code == 403
    assert "Solo puede restablecer la contraseña de los analistas que tiene asignados" in exc_info.value.detail

def test_supervisor_no_puede_restablecer_otro_supervisor_o_maestro(monkeypatch):
    # Intentar restablecer a otro supervisor
    db_otro_sup = FakeDB(
        target_user={
            "id_user": ID_SUPERVISOR_2,
            "role": "SUPERVISOR",
            "activo": True,
            "supervisor_asignado": None,
            "id_organizacion": ID_ORGANIZACION,
        }
    )
    monkeypatch.setattr(users, "get_db", lambda: db_context(db_otro_sup))

    operador = usuario_context(ID_SUPERVISOR_1, "SUPERVISOR")
    with pytest.raises(HTTPException) as exc_info:
        users.restablecer_contrasena_usuario(
            ID_SUPERVISOR_2,
            users.RestablecerContrasenaUsuario(new_password="newsecret123"),
            operador,
        )
    assert exc_info.value.status_code == 403
    assert "no puede restablecer la contraseña de otro supervisor o maestro" in exc_info.value.detail

    # Intentar restablecer a un maestro
    db_maestro = FakeDB(
        target_user={
            "id_user": ID_MAESTRO,
            "role": "MAESTRO",
            "activo": True,
            "supervisor_asignado": None,
            "id_organizacion": ID_ORGANIZACION,
        }
    )
    monkeypatch.setattr(users, "get_db", lambda: db_context(db_maestro))
    with pytest.raises(HTTPException) as exc_info_m:
        users.restablecer_contrasena_usuario(
            ID_MAESTRO,
            users.RestablecerContrasenaUsuario(new_password="newsecret123"),
            operador,
        )
    assert exc_info_m.value.status_code == 403

def test_maestro_puede_restablecer_supervisor_y_analista(monkeypatch):
    # Maestro restablece supervisor
    db_sup = FakeDB(
        target_user={
            "id_user": ID_SUPERVISOR_1,
            "role": "SUPERVISOR",
            "activo": True,
            "supervisor_asignado": None,
            "id_organizacion": ID_ORGANIZACION,
        }
    )
    monkeypatch.setattr(users, "get_db", lambda: db_context(db_sup))

    maestro_op = usuario_context(ID_MAESTRO, "MAESTRO")
    res_sup = users.restablecer_contrasena_usuario(
        ID_SUPERVISOR_1,
        users.RestablecerContrasenaUsuario(new_password="newsecret123"),
        maestro_op,
    )
    assert res_sup["id_usuario"] == str(ID_SUPERVISOR_1)
    insert_hist = next(p for sql, p in db_sup.statements if "INSERT INTO password_reset_history" in sql)
    assert insert_hist["id_usuario"] == ID_SUPERVISOR_1
    assert insert_hist["restablecido_por"] == ID_MAESTRO

    # Maestro restablece analista
    db_ana = FakeDB(
        target_user={
            "id_user": ID_ANALISTA_ASIGNADO,
            "role": "ANALISTA",
            "activo": True,
            "supervisor_asignado": ID_SUPERVISOR_1,
            "id_organizacion": ID_ORGANIZACION,
        }
    )
    monkeypatch.setattr(users, "get_db", lambda: db_context(db_ana))
    res_ana = users.restablecer_contrasena_usuario(
        ID_ANALISTA_ASIGNADO,
        users.RestablecerContrasenaUsuario(new_password="newsecret123"),
        maestro_op,
    )
    assert res_ana["id_usuario"] == str(ID_ANALISTA_ASIGNADO)

def test_maestro_no_puede_restablecer_otro_maestro(monkeypatch):
    db = FakeDB(
        target_user={
            "id_user": ID_OTRO_MAESTRO,
            "role": "MAESTRO",
            "activo": True,
            "supervisor_asignado": None,
            "id_organizacion": ID_ORGANIZACION,
        }
    )
    monkeypatch.setattr(users, "get_db", lambda: db_context(db))

    maestro_op = usuario_context(ID_MAESTRO, "MAESTRO")
    with pytest.raises(HTTPException) as exc_info:
        users.restablecer_contrasena_usuario(
            ID_OTRO_MAESTRO,
            users.RestablecerContrasenaUsuario(new_password="newsecret123"),
            maestro_op,
        )
    assert exc_info.value.status_code == 403
    assert "no puede restablecer la contraseña de otro maestro" in exc_info.value.detail

def test_analista_no_puede_restablecer_a_nadie():
    analista_op = usuario_context(ID_ANALISTA_ASIGNADO, "ANALISTA")
    with pytest.raises(HTTPException) as exc_info:
        users.restablecer_contrasena_usuario(
            ID_ANALISTA_NO_ASIGNADO,
            users.RestablecerContrasenaUsuario(new_password="newsecret123"),
            analista_op,
        )
    assert exc_info.value.status_code == 403
    assert "No tiene permisos" in exc_info.value.detail

def test_no_se_puede_restablecer_usuario_otra_organizacion_o_inexistente(monkeypatch):
    db = FakeDB(target_user=None)  # No encontrado en la misma org
    monkeypatch.setattr(users, "get_db", lambda: db_context(db))

    maestro_op = usuario_context(ID_MAESTRO, "MAESTRO")
    with pytest.raises(HTTPException) as exc_info:
        users.restablecer_contrasena_usuario(
            UUID("00000000-0000-0000-0000-999999999999"),
            users.RestablecerContrasenaUsuario(new_password="newsecret123"),
            maestro_op,
        )
    assert exc_info.value.status_code == 404

def test_no_se_puede_restablecer_usuario_inactivo(monkeypatch):
    db = FakeDB(
        target_user={
            "id_user": ID_ANALISTA_ASIGNADO,
            "role": "ANALISTA",
            "activo": False,
            "supervisor_asignado": ID_SUPERVISOR_1,
            "id_organizacion": ID_ORGANIZACION,
        }
    )
    monkeypatch.setattr(users, "get_db", lambda: db_context(db))

    maestro_op = usuario_context(ID_MAESTRO, "MAESTRO")
    with pytest.raises(HTTPException) as exc_info:
        users.restablecer_contrasena_usuario(
            ID_ANALISTA_ASIGNADO,
            users.RestablecerContrasenaUsuario(new_password="newsecret123"),
            maestro_op,
        )
    assert exc_info.value.status_code == 400
    assert "usuario inactivo" in exc_info.value.detail

def test_historial_password_permisos(monkeypatch):
    now = datetime.now(timezone.utc)
    mock_history = [
        {
            "id_historial": UUID("11111111-1111-1111-1111-111111111111"),
            "id_usuario": ID_ANALISTA_ASIGNADO,
            "restablecido_por": ID_SUPERVISOR_1,
            "nombre_restablecido_por": "Supervisor Uno",
            "rol_restablecido_por": "SUPERVISOR",
            "fecha_cambio": now,
        }
    ]
    db = FakeDB(
        target_user={
            "id_user": ID_ANALISTA_ASIGNADO,
            "role": "ANALISTA",
            "supervisor_asignado": ID_SUPERVISOR_1,
            "id_organizacion": ID_ORGANIZACION,
        },
        history_rows=mock_history,
    )
    monkeypatch.setattr(users, "get_db", lambda: db_context(db))

    # Supervisor asignado consulta historial
    sup_op = usuario_context(ID_SUPERVISOR_1, "SUPERVISOR")
    hist = users.historial_password_usuario(ID_ANALISTA_ASIGNADO, sup_op)
    assert len(hist) == 1
    assert hist[0]["nombre_restablecido_por"] == "Supervisor Uno"

    # Supervisor no asignado es rechazado
    sup_op2 = usuario_context(ID_SUPERVISOR_2, "SUPERVISOR")
    with pytest.raises(HTTPException) as exc_info:
        users.historial_password_usuario(ID_ANALISTA_ASIGNADO, sup_op2)
    assert exc_info.value.status_code == 403

    # Maestro sí puede consultar
    maestro_op = usuario_context(ID_MAESTRO, "MAESTRO")
    hist_m = users.historial_password_usuario(ID_ANALISTA_ASIGNADO, maestro_op)
    assert len(hist_m) == 1

def test_login_reset_solo_permite_maestro_y_registra_historial(monkeypatch):
    # Activar settings para login reset
    monkeypatch.setattr(settings, "password_reset_mvp_enabled", True)
    monkeypatch.setattr(settings, "password_reset_mvp_token", "token123")

    # 1. Caso intento con no-maestro o no existente -> 404
    db_none = FakeDB(target_user=None)
    monkeypatch.setattr(auth, "get_db", lambda: db_context(db_none))

    req = auth.RestablecerContrasenaRequest(
        email="analista@test.com",
        token="token123",
        new_password="newPassword88",
    )
    with pytest.raises(HTTPException) as exc_info:
        auth.restablecer_contrasena(req)
    assert exc_info.value.status_code == 404
    assert "No se encontró una cuenta maestra activa" in exc_info.value.detail

    # 2. Caso maestro -> 200 y registra en historial
    db_maestro = FakeDB(
        target_user={
            "id_user": ID_MAESTRO,
            "role": "MAESTRO",
            "activo": True,
        }
    )
    monkeypatch.setattr(auth, "get_db", lambda: db_context(db_maestro))

    req_maestro = auth.RestablecerContrasenaRequest(
        email="maestro@test.com",
        token="token123",
        new_password="newPassword88",
    )
    res = auth.restablecer_contrasena(req_maestro)
    assert "restablecida" in res["message"]
    assert db_maestro.committed is True
    insert_hist = next(p for sql, p in db_maestro.statements if "INSERT INTO password_reset_history" in sql)
    assert insert_hist["id_usuario"] == ID_MAESTRO
    assert insert_hist["restablecido_por"] == ID_MAESTRO


def test_supervisor_restablece_contrasena_con_id_user_string(monkeypatch):
    """Verifica que el supervisor pueda restablecer la clave incluso si su id_user viene como string."""
    db = FakeDB(
        target_user={
            "id_user": ID_ANALISTA_ASIGNADO,
            "role": "ANALISTA",
            "activo": True,
            "supervisor_asignado": ID_SUPERVISOR_1,
            "id_organizacion": ID_ORGANIZACION,
        }
    )
    monkeypatch.setattr(users, "get_db", lambda: db_context(db))

    operador = {
        "id_user": str(ID_SUPERVISOR_1),
        "role": "SUPERVISOR",
        "id_organizacion": ID_ORGANIZACION,
        "activo": True,
    }
    res = users.restablecer_contrasena_usuario(
        ID_ANALISTA_ASIGNADO,
        users.RestablecerContrasenaUsuario(new_password="newsecret123"),
        operador,
    )

    assert res["id_usuario"] == str(ID_ANALISTA_ASIGNADO)
    assert db.committed is True


def test_solicitar_token_restablecimiento_maestro_exitoso_envia_correo(monkeypatch):
    """Verifica que solicitar token para un maestro activo guarde el token en BD y envíe el correo."""
    EmailService.limpiar_historial()
    db = FakeDB(
        target_user={
            "id_user": ID_MAESTRO,
            "full_name": "Administrador Principal",
            "email": "maestro@empresa.com",
            "role": "MAESTRO",
            "activo": True,
        }
    )
    monkeypatch.setattr(auth, "get_db", lambda: db_context(db))

    req = auth.SolicitarTokenResetRequest(email="maestro@empresa.com")
    resp = auth.solicitar_token_restablecimiento(req)

    assert "código de verificación" in resp.message
    assert resp.email == "maestro@empresa.com"
    assert db.committed is True

    # Verificar que se invalidaron tokens previos
    update_prev = next(p for sql, p in db.statements if "UPDATE password_reset_token" in sql)
    assert update_prev["id_usuario"] == ID_MAESTRO

    # Verificar inserción del nuevo token en la BD
    insert_token = next(p for sql, p in db.statements if "INSERT INTO password_reset_token" in sql)
    assert insert_token["id_usuario"] == ID_MAESTRO
    assert insert_token["email"] == "maestro@empresa.com"
    token_generado = insert_token["token_plano"]
    assert len(token_generado) == 6
    assert token_generado.isdigit()
    assert insert_token["token_hash"] == hashlib.sha256(token_generado.encode("utf-8")).hexdigest()

    # Verificar envío del correo electrónico
    ultimo_correo = EmailService.obtener_ultimo_correo()
    assert ultimo_correo is not None
    assert ultimo_correo["destinatario"] == "maestro@empresa.com"
    assert ultimo_correo["nombre_usuario"] == "Administrador Principal"
    assert ultimo_correo["token"] == token_generado
    assert "Código para restablecer su contraseña" in ultimo_correo["asunto"]
    assert token_generado in ultimo_correo["html"]
    assert token_generado in ultimo_correo["texto"]


def test_solicitar_token_restablecimiento_usuario_no_existente_o_inactivo(monkeypatch):
    """Verifica que si no existe cuenta maestra activa se retorne HTTP 404."""
    db = FakeDB(target_user=None)
    monkeypatch.setattr(auth, "get_db", lambda: db_context(db))

    req = auth.SolicitarTokenResetRequest(email="desconocido@empresa.com")
    with pytest.raises(HTTPException) as exc_info:
        auth.solicitar_token_restablecimiento(req)

    assert exc_info.value.status_code == 404
    assert "No se encontró una cuenta maestra activa" in exc_info.value.detail


def test_verificar_token_restablecimiento_dinamico_e_invalido(monkeypatch):
    """Verifica validación de tokens dinámicos en base de datos."""
    db_valido = FakeDB(
        token_row={
            "id_token": UUID("33333333-3333-3333-3333-333333333333"),
            "id_usuario": ID_MAESTRO,
            "expira_en": datetime.now(timezone.utc),
            "utilizado": False,
        }
    )
    monkeypatch.setattr(auth, "get_db", lambda: db_context(db_valido))

    req_valido = auth.VerificarTokenResetRequest(
        email="maestro@empresa.com",
        token="654321",
    )
    res_valido = auth.verificar_token_restablecimiento(req_valido)
    assert res_valido.valido is True

    # Caso token no encontrado o expirado en BD
    db_invalido = FakeDB(token_row=None)
    monkeypatch.setattr(auth, "get_db", lambda: db_context(db_invalido))
    with pytest.raises(HTTPException) as exc_info:
        auth.verificar_token_restablecimiento(req_valido)
    assert exc_info.value.status_code == 400
    assert "no es válido o ha expirado" in exc_info.value.detail


def test_restablecer_contrasena_con_token_dinamico_correo(monkeypatch):
    """Verifica el restablecimiento exitoso usando un token dinámico de correo y su consumo."""
    id_token = UUID("44444444-4444-4444-4444-444444444444")
    db = FakeDB(
        target_user={
            "id_user": ID_MAESTRO,
            "role": "MAESTRO",
            "activo": True,
        },
        token_row={
            "id_token": id_token,
            "id_usuario": ID_MAESTRO,
            "expira_en": datetime.now(timezone.utc),
            "utilizado": False,
        },
    )
    monkeypatch.setattr(auth, "get_db", lambda: db_context(db))

    req = auth.RestablecerContrasenaRequest(
        email="maestro@empresa.com",
        token="789012",
        new_password="NuevaClaveMaestro2026*",
    )
    res = auth.restablecer_contrasena(req)
    assert "restablecida" in res["message"]
    assert db.committed is True

    # Verificar que el token fue marcado como utilizado
    update_token = next(p for sql, p in db.statements if "UPDATE password_reset_token" in sql)
    assert update_token["id_token"] == id_token

    # Verificar actualización de contraseña y revocación de sesión
    update_user = next(p for sql, p in db.statements if "UPDATE usuario_sistema" in sql)
    assert update_user["id_user"] == ID_MAESTRO
    update_session = next(p for sql, p in db.statements if "UPDATE auth_session" in sql)
    assert update_session["id_user"] == ID_MAESTRO
