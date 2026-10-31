import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from fastapi import HTTPException, status
from sqlalchemy import text

from app.db.postgres import get_db
from app.modules.security.auth_service import hash_password, crear_token
from app.modules.security.dependencies import exigir_misma_organizacion
from app.schemas.sla_config import SUGERENCIAS_LEY_1755

logger = logging.getLogger(__name__)

class OrganizacionService:
    """Servicio de gestión de organizaciones y alta de usuarios maestros (HU-18)."""

    @classmethod
    def dar_alta_maestro(
        cls,
        nombre_organizacion: str,
        segmento_industria: Optional[str],
        full_name: str,
        email: str,
        password: str,
    ) -> Dict[str, Any]:
        """Da de alta a un nuevo usuario maestro creando simultáneamente su organización."""
        nombre_org = (nombre_organizacion or "").strip()
        segmento = (segmento_industria or "").strip() or None
        nombre_usuario = (full_name or "").strip()
        correo = (email or "").strip().lower()

        if len(nombre_org) < 2:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="El nombre de la organización debe tener al menos 2 caracteres.",
            )
        if not nombre_usuario:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="El nombre completo del usuario maestro es obligatorio.",
            )
        if "@" not in correo or len(correo) < 5:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Ingrese un correo electrónico válido.",
            )
        if len(password) < 8:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="La contraseña debe tener al menos 8 caracteres.",
            )

        with get_db() as db:
            # 1. Verificar si el correo ya existe
            existente = db.execute(
                text("SELECT id_user FROM usuario_sistema WHERE lower(email) = lower(:email)"),
                {"email": correo},
            ).mappings().first()

            if existente:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Ya existe un usuario con ese correo electrónico.",
                )

            id_org = uuid.uuid4()
            id_user = uuid.uuid4()
            ahora = datetime.now(timezone.utc)
            hashed_pwd = hash_password(password)

            # Transacción atómica: Organización + Usuario Maestro + Configuración SLA inicial
            with db.begin():
                # 2. Insertar Organización
                db.execute(
                    text(
                        """
                        INSERT INTO organizacion (
                            id_organizacion, nombre_organizacion, segmento_industria,
                            estado_vinculo_formulario, fecha_creacion
                        )
                        VALUES (
                            :id_org, :nombre_org, :segmento, 'PENDIENTE', :ahora
                        )
                        """
                    ),
                    {
                        "id_org": id_org,
                        "nombre_org": nombre_org,
                        "segmento": segmento,
                        "ahora": ahora,
                    },
                )

                # 3. Insertar Usuario Maestro
                db.execute(
                    text(
                        """
                        INSERT INTO usuario_sistema (
                            id_user, full_name, email, password_hash,
                            role, id_organizacion, activo, fecha_creacion
                        )
                        VALUES (
                            :id_user, :full_name, :email, :password_hash,
                            'MAESTRO', :id_org, TRUE, :ahora
                        )
                        """
                    ),
                    {
                        "id_user": id_user,
                        "full_name": nombre_usuario,
                        "email": correo,
                        "password_hash": hashed_pwd,
                        "id_org": id_org,
                        "ahora": ahora,
                    },
                )

                # 4. Sembrar configuraciones de SLA independientes para esta organización
                # (Permite que cada organización modifique sus SLAs sin afectar a las demás)
                for ticket_key, info in SUGERENCIAS_LEY_1755.items():
                    dias = info.get("dias_sugeridos", 15)
                    # Normalizar a mayúsculas si es alias o usar clave canónica
                    db.execute(
                        text(
                            """
                            INSERT INTO sla_config (
                                id_config, id_organizacion, ticket_type, dias_limite,
                                actualizado_por, updated_at
                            )
                            VALUES (
                                :id_config, :id_org, :ticket_type, :dias_limite,
                                :id_user, :ahora
                            )
                            """
                        ),
                        {
                            "id_config": uuid.uuid4(),
                            "id_org": id_org,
                            "ticket_type": ticket_key,
                            "dias_limite": dias,
                            "id_user": id_user,
                            "ahora": ahora,
                        },
                    )

            # 5. Generar sesión y tokens de autenticación inmediatos
            session_id = str(uuid.uuid4())
            refresh_jti = str(uuid.uuid4())
            access_token, _, access_exp = crear_token(
                str(id_user), "MAESTRO", str(id_org), session_id
            )
            refresh_token, _, refresh_exp = crear_token(
                str(id_user), "MAESTRO", str(id_org), session_id,
                token_type="refresh", refresh_jti=refresh_jti
            )

            try:
                db.execute(
                    text(
                        """
                        INSERT INTO auth_session (id_session, id_user, refresh_jti, expires_at)
                        VALUES (:id_session, :id_user, :refresh_jti, :expires_at)
                        """
                    ),
                    {
                        "id_session": session_id,
                        "id_user": id_user,
                        "refresh_jti": refresh_jti,
                        "expires_at": datetime.fromtimestamp(
                            refresh_exp.timestamp(), tz=timezone.utc
                        ),
                    },
                )
                db.execute(
                    text(
                        """
                        INSERT INTO auth_history (id_user, id_organizacion, action, id_session)
                        VALUES (:id_user, :id_org, 'REGISTER_MAESTRO', :id_session)
                        """
                    ),
                    {
                        "id_user": id_user,
                        "id_org": id_org,
                        "id_session": session_id,
                    },
                )
                db.commit()
            except Exception as e:
                logger.warning(f"No se pudo registrar la sesión de auth al dar de alta maestro: {e}")

            logger.info(
                f"[OrganizacionService] Nueva organización creada: '{nombre_org}' "
                f"(ID: {id_org}, Segmento: {segmento}) con Maestro: {correo}"
            )

            return {
                "status": "success",
                "message": "Organización y usuario maestro creados exitosamente.",
                "organizacion": {
                    "id_organizacion": str(id_org),
                    "nombre_organizacion": nombre_org,
                    "segmento_industria": segmento,
                    "estado_vinculo_formulario": "PENDIENTE",
                    "fecha_creacion": ahora.isoformat(),
                },
                "usuario": {
                    "id_user": str(id_user),
                    "full_name": nombre_usuario,
                    "email": correo,
                    "role": "MAESTRO",
                    "id_organizacion": str(id_org),
                    "activo": True,
                },
                "tokens": {
                    "access_token": access_token,
                    "refresh_token": refresh_token,
                    "token_type": "bearer",
                },
            }

    @classmethod
    def obtener_organizacion(cls, id_organizacion: str, usuario: dict) -> Dict[str, Any]:
        """Retorna los detalles de la organización."""
        if not id_organizacion or not str(id_organizacion).strip():
            raise ValueError(
                "El parámetro 'id_organizacion' es obligatorio para garantizar "
                "el aislamiento de datos entre organizaciones."
            )

        exigir_misma_organizacion(id_organizacion, usuario)

        with get_db() as db:
            org = db.execute(
                text(
                    """
                    SELECT id_organizacion, nombre_organizacion, segmento_industria,
                           id_formulario, estado_vinculo_formulario,
                           entidades_regulatorias, entidad_regulatoria, fecha_creacion
                    FROM organizacion
                    WHERE id_organizacion = :id_org
                    """
                ),
                {"id_org": str(usuario["id_organizacion"])},
            ).mappings().first()

            if not org:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Organización no encontrada.",
                )

            entidades = org.get("entidades_regulatorias")
            if isinstance(entidades, list):
                entidades_list = [str(e) for e in entidades if e]
            elif isinstance(entidades, str):
                import json
                try:
                    parsed = json.loads(entidades)
                    entidades_list = [str(e) for e in parsed if e] if isinstance(parsed, list) else [entidades]
                except Exception:
                    entidades_list = [entidades] if entidades else []
            else:
                entidades_list = []

            entidad_reg = org.get("entidad_regulatoria") or (entidades_list[0] if entidades_list else None)

            return {
                "id_organizacion": str(org["id_organizacion"]),
                "nombre_organizacion": org["nombre_organizacion"],
                "segmento_industria": org["segmento_industria"],
                "id_formulario": org["id_formulario"],
                "estado_vinculo_formulario": org["estado_vinculo_formulario"],
                "entidades_regulatorias": entidades_list,
                "entidad_regulatoria": entidad_reg,
                "fecha_creacion": (
                    org["fecha_creacion"].isoformat()
                    if org["fecha_creacion"]
                    else None
                ),
            }

    @classmethod
    def obtener_marco_regulatorio(cls, id_organizacion: str, usuario: dict) -> Dict[str, Any]:
        """Retorna el marco regulatorio y entidades de vigilancia configuradas para la organización."""
        org = cls.obtener_organizacion(id_organizacion, usuario)
        return {
            "status": "success",
            "message": "Marco regulatorio obtenido exitosamente.",
            "entidades": org.get("entidades_regulatorias", []),
            "entidades_regulatorias": org.get("entidades_regulatorias", []),
            "entidad_regulatoria": org.get("entidad_regulatoria"),
        }

    @classmethod
    def actualizar_marco_regulatorio(
        cls,
        id_organizacion: str,
        entidades: list,
        entidad_regulatoria: Optional[str],
        usuario: dict,
    ) -> Dict[str, Any]:
        """Actualiza las entidades de vigilancia y el marco regulatorio de la organización."""
        if not id_organizacion or not str(id_organizacion).strip():
            raise ValueError("El parámetro 'id_organizacion' es obligatorio.")

        exigir_misma_organizacion(id_organizacion, usuario)

        # Filtrar entidades válidas eliminando duplicados vacíos
        entidades_limpias = [
            str(e).strip() for e in (entidades or []) if e and str(e).strip()
        ]
        entidad_principal = (entidad_regulatoria or "").strip() or (
            entidades_limpias[0] if entidades_limpias else None
        )

        import json
        with get_db() as db:
            db.execute(
                text(
                    """
                    UPDATE organizacion
                    SET entidades_regulatorias = :entidades::jsonb,
                        entidad_regulatoria = :entidad_regulatoria
                    WHERE id_organizacion = :id_org
                    """
                ),
                {
                    "entidades": json.dumps(entidades_limpias),
                    "entidad_regulatoria": entidad_principal,
                    "id_org": str(usuario["id_organizacion"]),
                },
            )
            db.commit()

        logger.info(
            f"[OrganizacionService] Marco regulatorio actualizado para org {id_organizacion}: "
            f"{entidades_limpias} (Principal: {entidad_principal})"
        )

        return {
            "status": "success",
            "message": "Marco regulatorio y entidades de vigilancia actualizados correctamente.",
            "entidades": entidades_limpias,
            "entidades_regulatorias": entidades_limpias,
            "entidad_regulatoria": entidad_principal,
        }
