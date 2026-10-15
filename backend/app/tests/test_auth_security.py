from datetime import datetime, timedelta, timezone

import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from jose import jwt

from app.api.v1.endpoints import auth
from app.api.v1.endpoints.auth import (
    RestablecerContrasenaRequest,
    UsuarioActual,
    get_current_user,
    validar_organizacion,
)
from app.core.config import settings
from app.modules.seguridad.auth_service import (
    crear_token,
    hash_password,
    verificar_password,
    verificar_token,
)
from app.modules.seguridad.permissions import MATRIZ_PERMISOS, tiene_permiso
from app.modules.seguridad.roles import Rol


def test_password_is_hashed_and_verifiable():
    password = "una-clave-larga-y-segura"
    password_hash = hash_password(password)

    assert password_hash != password
    assert verificar_password(password, password_hash)
    assert not verificar_password("otra-clave", password_hash)


def test_access_and_refresh_tokens_include_role_and_organization(monkeypatch):
    monkeypatch.setattr(settings, "jwt_secret_key", "test-secret")
    monkeypatch.setattr(settings, "jwt_algorithm", "HS256")
    monkeypatch.setattr(settings, "jwt_expiration_minutes", 5)
    monkeypatch.setattr(settings, "jwt_refresh_expiration_hours", 8)

    token, _, _ = crear_token("user-id", "ANALISTA", "org-id", "session-id")
    claims = verificar_token(token)

    assert claims["sub"] == "user-id"
    assert claims["role"] == "ANALISTA"
    assert claims["id_organizacion"] == "org-id"
    assert claims["typ"] == "access"
    assert claims["sid"] == "session-id"


def test_expired_token_is_rejected_before_endpoint_access(monkeypatch):
    secret = "test-secret"
    monkeypatch.setattr(settings, "jwt_secret_key", secret)
    monkeypatch.setattr(settings, "jwt_algorithm", "HS256")
    token = jwt.encode(
        {
            "sub": "user-id",
            "role": "ANALISTA",
            "id_organizacion": "org-id",
            "sid": "session-id",
            "jti": "token-id",
            "typ": "access",
            "exp": datetime.now(timezone.utc) - timedelta(seconds=1),
        },
        secret,
        algorithm="HS256",
    )

    with pytest.raises(HTTPException) as error:
        get_current_user(
            HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)
        )

    assert error.value.status_code == 401


def test_permissions_match_role_responsibilities():
    assert "plantillas:gestionar" in MATRIZ_PERMISOS[Rol.MAESTRO]
    assert "seguridad:restablecer_analistas" in MATRIZ_PERMISOS[Rol.SUPERVISOR]
    assert "pqrs:aprobar" in MATRIZ_PERMISOS[Rol.ANALISTA]
    assert not tiene_permiso("SUPERVISOR", "plantillas:gestionar")


def test_organization_scope_is_enforced():
    usuario = UsuarioActual(
        id_user="user-id",
        full_name="Usuario",
        email="usuario@example.test",
        role=Rol.MAESTRO,
        id_organizacion="org-own",
        permisos=[],
        funciones=[],
    )

    validar_organizacion(usuario, "org-own")
    with pytest.raises(HTTPException) as error:
        validar_organizacion(usuario, "org-other")

    assert error.value.status_code == 403


def test_password_reset_mvp_is_disabled_by_default(monkeypatch):
    monkeypatch.setattr(settings, "password_reset_mvp_enabled", False)

    with pytest.raises(HTTPException) as error:
        auth.restablecer_contrasena(
            RestablecerContrasenaRequest(
                email="maestro@example.test",
                token="123 456",
                new_password="nueva-clave-segura",
            )
        )

    assert error.value.status_code == 503


def test_password_reset_updates_master_and_revokes_sessions(monkeypatch):
    from contextlib import contextmanager

    master_id = "00000000-0000-0000-0000-000000000001"

    class Result:
        def mappings(self):
            return self

        def first(self):
            return {"id_user": master_id}

    class Database:
        def __init__(self):
            self.statements = []
            self.committed = False

        def execute(self, statement, params):
            self.statements.append((str(statement), params))
            return Result()

        def commit(self):
            self.committed = True

    database = Database()

    @contextmanager
    def db_context():
        yield database

    monkeypatch.setattr(settings, "password_reset_mvp_enabled", True)
    monkeypatch.setattr(settings, "password_reset_mvp_token", "123 456")
    monkeypatch.setattr(auth, "get_db", db_context)

    response = auth.restablecer_contrasena(
        RestablecerContrasenaRequest(
            email="maestro@example.test",
            token="123 456",
            new_password="nueva-clave-segura",
        )
    )

    assert response["message"]
    assert database.committed
    password_update = next(
        params for sql, params in database.statements if "UPDATE usuario_sistema" in sql
    )
    assert password_update["id_user"] == master_id
    assert verificar_password("nueva-clave-segura", password_update["password_hash"])
    assert any("UPDATE auth_session" in sql for sql, _ in database.statements)


def test_password_reset_rejects_invalid_mvp_token(monkeypatch):
    monkeypatch.setattr(settings, "password_reset_mvp_enabled", True)
    monkeypatch.setattr(settings, "password_reset_mvp_token", "123 456")

    with pytest.raises(HTTPException) as error:
        auth.restablecer_contrasena(
            RestablecerContrasenaRequest(
                email="maestro@example.test",
                token="incorrecto",
                new_password="nueva-clave-segura",
            )
        )

    assert error.value.status_code == 400
