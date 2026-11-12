"""Tests de endurecimiento de autenticación unificada y CORS en ALIA."""

from datetime import datetime, timezone
from uuid import uuid4

import pytest
from fastapi import HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials

from app.api.v1.endpoints import auth as auth_endpoints
from app.core.config import settings
from app.modules.intake.schemas import PQRCreateRequest
from app.modules.security import dependencies
from app.modules.security.auth_service import (
    crear_token,
    hash_password,
    normalizar_rol,
    rol_para_pqrs,
)


class _ScalarResult:
    def __init__(self, row=None, scalar_val=None, rowcount: int = 1):
        self._row = row
        self._scalar = scalar_val
        self.rowcount = rowcount

    def mappings(self):
        return self

    def first(self):
        return self._row

    def scalar(self):
        return self._scalar


class _FakeAuthDB:
    def __init__(self, handler):
        self.handler = handler
        self.statements: list[tuple[str, dict]] = []
        self.committed = False
        self.rolled_back = False

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def execute(self, statement, params=None):
        sql = str(statement)
        bound = dict(params or {})
        self.statements.append((sql, bound))
        return self.handler(sql, bound)

    def commit(self):
        self.committed = True

    def rollback(self):
        self.rolled_back = True


def test_role_normalization_and_cross_claims():
    assert normalizar_rol("MASTER") == "MAESTRO"
    assert normalizar_rol("maestro") == "MAESTRO"
    assert rol_para_pqrs("MAESTRO") == "MASTER"
    assert rol_para_pqrs("SUPERVISOR") == "SUPERVISOR"


def test_pqrs_access_token_accepted_by_alia_dependencies(monkeypatch):
    user_id = str(uuid4())
    org_id = "550e8400-e29b-41d4-a716-446655440000"
    # Simula un access JWT emitido por PQRS (sin 'sid', role='MASTER')
    token, _, _ = crear_token(user_id, "MASTER", org_id, "")
    from jose import jwt as jose_jwt

    claims = jose_jwt.decode(
        token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm]
    )
    claims.pop("sid", None)
    pqrs_style_token = jose_jwt.encode(
        claims, settings.jwt_secret_key, algorithm=settings.jwt_algorithm
    )

    def handler(sql, params):
        return _ScalarResult(
            row={
                "id_user": user_id,
                "role": "MAESTRO",
                "id_organizacion": org_id,
                "activo": True,
                "session_found": False,
                "session_invalid": False,
                "token_revoked": False,
            }
        )

    db = _FakeAuthDB(handler)
    monkeypatch.setattr(dependencies, "get_db", lambda: db)

    user = dependencies.obtener_usuario_actual(
        HTTPAuthorizationCredentials(scheme="Bearer", credentials=pqrs_style_token)
    )
    assert user["role"] == "MAESTRO"
    dependencies.exigir_rol(user, "MASTER")
    dependencies.exigir_rol(user, "MAESTRO")


def test_refresh_token_rejected_and_revoked_jti_blocked(monkeypatch):
    user_id = str(uuid4())
    org_id = "550e8400-e29b-41d4-a716-446655440000"
    session_id = str(uuid4())

    refresh_tok, _, _ = crear_token(
        user_id, "MAESTRO", org_id, session_id, token_type="refresh"
    )
    access_tok, _, _ = crear_token(
        user_id, "MAESTRO", org_id, session_id, token_type="access"
    )

    db_ok = _FakeAuthDB(
        lambda sql, p: _ScalarResult(
            row={
                "id_user": user_id,
                "role": "MAESTRO",
                "id_organizacion": org_id,
                "activo": True,
                "session_found": True,
                "session_invalid": False,
                "token_revoked": True,
            }
        )
    )
    monkeypatch.setattr(dependencies, "get_db", lambda: db_ok)

    with pytest.raises(HTTPException) as err_refresh:
        dependencies.obtener_usuario_actual(
            HTTPAuthorizationCredentials(scheme="Bearer", credentials=refresh_tok)
        )
    assert err_refresh.value.status_code == 401

    with pytest.raises(HTTPException) as err_revoked:
        dependencies.obtener_usuario_actual(
            HTTPAuthorizationCredentials(scheme="Bearer", credentials=access_tok)
        )
    assert err_revoked.value.status_code == 401


def test_refresh_reuse_revokes_active_session(monkeypatch):
    user_id = str(uuid4())
    org_id = "550e8400-e29b-41d4-a716-446655440000"
    session_id = str(uuid4())
    stale_refresh, _, _ = crear_token(
        user_id, "MAESTRO", org_id, session_id, token_type="refresh"
    )

    def handler(sql, params):
        if "FROM usuario_sistema" in sql:
            return _ScalarResult(row=None)
        return _ScalarResult(rowcount=1)

    db = _FakeAuthDB(handler)
    monkeypatch.setattr(auth_endpoints, "get_db", lambda: db)

    with pytest.raises(HTTPException) as err:
        auth_endpoints.renovar_sesion(
            auth_endpoints.RefreshRequest(refresh_token=stale_refresh)
        )
    assert err.value.status_code == 401
    assert any("UPDATE auth_session" in sql and "revoked_at = now()" in sql for sql, _ in db.statements)
    assert db.committed is True


def test_logout_blacklists_access_jti(monkeypatch):
    user_id = str(uuid4())
    org_id = "550e8400-e29b-41d4-a716-446655440000"
    session_id = str(uuid4())
    access_tok, access_jti, _ = crear_token(
        user_id, "MAESTRO", org_id, session_id, token_type="access"
    )
    user_obj = auth_endpoints.UsuarioActual(
        id_user=user_id,
        full_name="Master Demo",
        email="master@alia.local",
        role="MAESTRO",
        id_organizacion=org_id,
        nombre_organizacion="Organización Demo",
        permisos=[],
        funciones=[],
    )

    db = _FakeAuthDB(lambda sql, p: _ScalarResult(rowcount=1))
    monkeypatch.setattr(auth_endpoints, "get_db", lambda: db)

    result = auth_endpoints.logout(
        user_obj,
        HTTPAuthorizationCredentials(scheme="Bearer", credentials=access_tok),
    )
    assert result["message"] == "Sesión cerrada"
    assert any(
        "INSERT INTO revoked_access_tokens" in sql and params.get("jti") == access_jti
        for sql, params in db.statements
    )
    assert db.committed is True


def test_login_rate_limit_blocks_after_five_failures(monkeypatch):
    def handler(sql, params):
        if "COUNT(*)" in sql:
            return _ScalarResult(scalar_val=5)
        return _ScalarResult(row=None)

    db = _FakeAuthDB(handler)
    monkeypatch.setattr(auth_endpoints, "get_db", lambda: db)

    with pytest.raises(HTTPException) as err:
        auth_endpoints.login(
            auth_endpoints.LoginRequest(username="master", password="wrong")
        )
    assert err.value.status_code == 429


def test_login_supports_username_and_returns_unified_fields(monkeypatch):
    user_id = str(uuid4())
    org_id = "550e8400-e29b-41d4-a716-446655440000"
    pw_hash = hash_password("SecurePass123!")

    def handler(sql, params):
        if "COUNT(*)" in sql:
            return _ScalarResult(scalar_val=0)
        if "FROM usuario_sistema AS u" in sql:
            assert params.get("derived_email") == "master@alia.local"
            return _ScalarResult(
                row={
                    "id_user": user_id,
                    "full_name": "Master Demo",
                    "email": "master@alia.local",
                    "password_hash": pw_hash,
                    "role": "MAESTRO",
                    "id_organizacion": org_id,
                    "nombre_organizacion": "Organización Demo",
                }
            )
        return _ScalarResult(rowcount=1)

    db = _FakeAuthDB(handler)
    monkeypatch.setattr(auth_endpoints, "get_db", lambda: db)

    res = auth_endpoints.login(
        auth_endpoints.LoginRequest(username="master", password="SecurePass123!")
    )
    assert res.role.value == "MAESTRO"
    assert res.user_id == user_id
    assert res.organization_id == org_id


def test_pqr_create_request_accepts_organization_id_alias():
    req = PQRCreateRequest(
        organization_id="550e8400-e29b-41d4-a716-446655440000",
        ticket_type="COMPLAINT",
        priority="HIGH",
        department_code="ATENCION_USUARIO",
        text="El cliente solicita revisión de su facturación.",
        client_name="Cliente Demo",
        client_email="cliente@ejemplo.com",
    )
    assert req.id_organizacion == "550e8400-e29b-41d4-a716-446655440000"


def test_cors_origins_explicit_no_wildcard():
    from app.main import app as alia_app

    assert "*" not in settings.cors_origins_list
    cors_mw = [m for m in alia_app.user_middleware if m.cls is CORSMiddleware]
    assert len(cors_mw) == 1
    assert "*" not in cors_mw[0].kwargs["allow_origins"]
    assert "http://127.0.0.1:5173" in cors_mw[0].kwargs["allow_origins"]
    assert cors_mw[0].kwargs.get("allow_origin_regex") is None

