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
    """Servicio de gestión de organizaciones y alta de usuarios maestros (HU-18 / HU-20)."""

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
            api_key = f"org_key_{uuid.uuid4().hex}"

            # Transacción atómica: Organización + Usuario Maestro + Configuración SLA inicial
            with db.begin():
                # 2. Insertar Organización con API Key propia (HU-20)
                db.execute(
                    text(
                        """
                        INSERT INTO organizacion (
                            id_organizacion, nombre_organizacion, segmento_industria,
                            estado_vinculo_formulario, api_key, fecha_creacion
                        )
                        VALUES (
                            :id_org, :nombre_org, :segmento, 'PENDIENTE', :api_key, :ahora
                        )
                        """
                    ),
                    {
                        "id_org": id_org,
                        "nombre_org": nombre_org,
                        "segmento": segmento,
                        "api_key": api_key,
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
                for ticket_key, info in SUGERENCIAS_LEY_1755.items():
                    dias = info.get("dias_sugeridos", 15)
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
                    "api_key": api_key,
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
                           entidades_regulatorias, entidad_regulatoria, api_key,
                           envio_automatico_email, fecha_creacion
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
                "api_key": org.get("api_key"),
                "envio_automatico_email": bool(
                    org.get("envio_automatico_email")
                    if org.get("envio_automatico_email") is not None
                    else True
                ),
                "fecha_creacion": (
                    org["fecha_creacion"].isoformat()
                    if org["fecha_creacion"]
                    else None
                ),
            }

    @classmethod
    def resolver_organizacion_por_api_key(cls, api_key: str) -> Optional[Dict[str, Any]]:
        """Busca y valida una organización mediante su clave de acceso propia (HU-20 Tarea 2)."""
        if not api_key or not str(api_key).strip():
            return None

        clave = str(api_key).strip()
        with get_db() as db:
            org = db.execute(
                text(
                    """
                    SELECT id_organizacion, nombre_organizacion, segmento_industria,
                           id_formulario, estado_vinculo_formulario,
                           entidades_regulatorias, entidad_regulatoria, api_key, fecha_creacion
                    FROM organizacion
                    WHERE api_key = :api_key
                    """
                ),
                {"api_key": clave},
            ).mappings().first()

            if not org:
                return None

            return dict(org)

    @classmethod
    def obtener_api_key(cls, id_organizacion: str, usuario: dict) -> Dict[str, Any]:
        """Retorna la clave de acceso propia de la organización (requiere pertenecer a la org)."""
        if not id_organizacion or not str(id_organizacion).strip():
            raise ValueError("El parámetro 'id_organizacion' es obligatorio.")
        exigir_misma_organizacion(id_organizacion, usuario)
        with get_db() as db:
            org = db.execute(
                text(
                    """
                    SELECT id_organizacion, api_key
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

            api_key = org.get("api_key")
            if not api_key:
                api_key = f"org_key_{uuid.uuid4().hex}"
                db.execute(
                    text("UPDATE organizacion SET api_key = :api_key WHERE id_organizacion = :id_org"),
                    {"api_key": api_key, "id_org": str(usuario["id_organizacion"])},
                )
                db.commit()

            return {
                "status": "success",
                "message": "Clave de acceso obtenida exitosamente.",
                "api_key": api_key,
                "id_organizacion": str(org["id_organizacion"]),
            }

    @classmethod
    def regenerar_api_key(cls, id_organizacion: str, usuario: dict) -> Dict[str, Any]:
        """Regenera la clave de acceso propia de la organización (requiere rol MAESTRO)."""
        if not id_organizacion or not str(id_organizacion).strip():
            raise ValueError("El parámetro 'id_organizacion' es obligatorio.")
        exigir_misma_organizacion(id_organizacion, usuario)
        nueva_clave = f"org_key_{uuid.uuid4().hex}"
        with get_db() as db:
            db.execute(
                text(
                    """
                    UPDATE organizacion
                    SET api_key = :api_key
                    WHERE id_organizacion = :id_org
                    """
                ),
                {"api_key": nueva_clave, "id_org": str(usuario["id_organizacion"])},
            )
            db.commit()
        logger.info(f"[OrganizacionService] Clave de acceso API regenerada para org {id_organizacion}")
        return {
            "status": "success",
            "message": "Clave de acceso regenerada exitosamente.",
            "api_key": nueva_clave,
            "id_organizacion": str(usuario["id_organizacion"]),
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

    @classmethod
    def obtener_areas(cls, id_organizacion: str, usuario: Dict[str, Any]) -> list[Dict[str, Any]]:
        if not id_organizacion or not str(id_organizacion).strip():
            raise ValueError("El parámetro 'id_organizacion' es obligatorio.")
        exigir_misma_organizacion(id_organizacion, usuario)

        with get_db() as db:
            org_row = db.execute(
                text(
                    """
                    SELECT areas_inicializadas
                    FROM organizacion
                    WHERE id_organizacion = CAST(:id_org AS uuid)
                    """
                ),
                {"id_org": str(id_organizacion)},
            ).mappings().first()

            filas = db.execute(
                text(
                    """
                    SELECT id_area, id_organizacion, codigo, nombre, descripcion, activo, fecha_creacion
                    FROM organizacion_area
                    WHERE id_organizacion = CAST(:id_org AS uuid)
                    ORDER BY fecha_creacion ASC
                    """
                ),
                {"id_org": str(id_organizacion)},
            ).mappings().all()

            ya_inicializado = bool(org_row and org_row.get("areas_inicializadas"))

            if not filas and not ya_inicializado:
                # Sembrar áreas base por defecto para la organización únicamente la primera vez
                areas_base = [
                    ("GENERAL", "Atención General", "Área general para orientación y radicación inicial"),
                    ("ATENCION_CLIENTE", "Servicio al Cliente", "Gestión y seguimiento de requerimientos ciudadanos"),
                    ("FACTURACION", "Facturación y Cobranza", "Trámites de facturas, pagos y estados de cuenta"),
                    ("GARANTIAS", "Garantías y Calidad", "Reclamaciones técnicas y garantías de productos"),
                    ("OPERACIONES", "Operaciones y Logística", "Trazabilidad de envíos, logística y despacho"),
                ]
                for cod, nom, desc in areas_base:
                    db.execute(
                        text(
                            """
                            INSERT INTO organizacion_area (id_organizacion, codigo, nombre, descripcion, activo)
                            VALUES (CAST(:id_org AS uuid), :codigo, :nombre, :descripcion, TRUE)
                            ON CONFLICT (id_organizacion, codigo) DO NOTHING
                            """
                        ),
                        {"id_org": str(id_organizacion), "codigo": cod, "nombre": nom, "descripcion": desc},
                    )
                db.execute(
                    text(
                        """
                        UPDATE organizacion
                        SET areas_inicializadas = TRUE
                        WHERE id_organizacion = CAST(:id_org AS uuid)
                        """
                    ),
                    {"id_org": str(id_organizacion)},
                )
                db.commit()

                filas = db.execute(
                    text(
                        """
                        SELECT id_area, id_organizacion, codigo, nombre, descripcion, activo, fecha_creacion
                        FROM organizacion_area
                        WHERE id_organizacion = CAST(:id_org AS uuid)
                        ORDER BY fecha_creacion ASC
                        """
                    ),
                    {"id_org": str(id_organizacion)},
                ).mappings().all()

        return [
            {
                "id_area": str(f["id_area"]),
                "id_organizacion": str(f["id_organizacion"]),
                "codigo": f["codigo"],
                "nombre": f["nombre"],
                "descripcion": f["descripcion"],
                "activo": f["activo"],
                "fecha_creacion": f["fecha_creacion"].isoformat() if f["fecha_creacion"] else None,
            }
            for f in filas
        ]

    @classmethod
    def crear_area(
        cls,
        id_organizacion: str,
        codigo: str,
        nombre: str,
        descripcion: Optional[str],
        usuario: Dict[str, Any],
    ) -> Dict[str, Any]:
        if not id_organizacion or not str(id_organizacion).strip():
            raise ValueError("El parámetro 'id_organizacion' es obligatorio.")
        exigir_misma_organizacion(id_organizacion, usuario)

        cod_limpio = (codigo or "").strip().upper()
        nom_limpio = (nombre or "").strip()
        desc_limpia = (descripcion or "").strip() or None

        if len(cod_limpio) < 2:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="El código del área debe tener al menos 2 caracteres.",
            )
        if len(nom_limpio) < 2:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="El nombre del área debe tener al menos 2 caracteres.",
            )

        with get_db() as db:
            existente = db.execute(
                text(
                    """
                    SELECT id_area FROM organizacion_area
                    WHERE id_organizacion = CAST(:id_org AS uuid) AND codigo = :codigo
                    """
                ),
                {"id_org": str(id_organizacion), "codigo": cod_limpio},
            ).first()

            if existente:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Ya existe un área con el código '{cod_limpio}' en esta organización.",
                )

            res = db.execute(
                text(
                    """
                    INSERT INTO organizacion_area (id_organizacion, codigo, nombre, descripcion, activo)
                    VALUES (CAST(:id_org AS uuid), :codigo, :nombre, :descripcion, TRUE)
                    RETURNING id_area, id_organizacion, codigo, nombre, descripcion, activo, fecha_creacion
                    """
                ),
                {
                    "id_org": str(id_organizacion),
                    "codigo": cod_limpio,
                    "nombre": nom_limpio,
                    "descripcion": desc_limpia,
                },
            ).mappings().first()
            db.commit()

        logger.info(f"[OrganizacionService] Nueva área '{cod_limpio}' creada para org {id_organizacion}.")

        return {
            "id_area": str(res["id_area"]),
            "id_organizacion": str(res["id_organizacion"]),
            "codigo": res["codigo"],
            "nombre": res["nombre"],
            "descripcion": res["descripcion"],
            "activo": res["activo"],
            "fecha_creacion": res["fecha_creacion"].isoformat() if res["fecha_creacion"] else None,
        }

    @classmethod
    def eliminar_area(
        cls,
        id_organizacion: str,
        id_area: str,
        usuario: Dict[str, Any],
    ) -> Dict[str, Any]:
        if not id_organizacion or not str(id_organizacion).strip():
            raise ValueError("El parámetro 'id_organizacion' es obligatorio.")
        exigir_misma_organizacion(id_organizacion, usuario)

        with get_db() as db:
            area = db.execute(
                text(
                    """
                    SELECT id_area, codigo, nombre
                    FROM organizacion_area
                    WHERE id_organizacion = CAST(:id_org AS uuid)
                      AND (CAST(id_area AS text) = :id_area OR codigo = :id_area)
                    """
                ),
                {"id_org": str(id_organizacion), "id_area": str(id_area)},
            ).mappings().first()

            if not area:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="No se encontró el área especificada en esta organización.",
                )

            db.execute(
                text(
                    """
                    DELETE FROM organizacion_area
                    WHERE id_organizacion = CAST(:id_org AS uuid)
                      AND id_area = :id_area
                    """
                ),
                {"id_org": str(id_organizacion), "id_area": area["id_area"]},
            )
            db.commit()

        logger.info(
            f"[OrganizacionService] Área '{area['codigo']}' ({area['id_area']}) eliminada de la org {id_organizacion}."
        )

        return {
            "status": "success",
            "message": f"Área '{area['nombre']}' eliminada exitosamente.",
            "id_area": str(area["id_area"]),
            "codigo": area["codigo"],
        }

    @classmethod
    def obtener_configuracion_envio_email(
        cls, id_organizacion: str, usuario: dict
    ) -> Dict[str, Any]:
        """Consulta el estado del switch de envío automático de correos de la organización."""
        if not id_organizacion or not str(id_organizacion).strip():
            raise ValueError("El parámetro 'id_organizacion' es obligatorio.")
        exigir_misma_organizacion(id_organizacion, usuario)

        with get_db() as db:
            org = db.execute(
                text(
                    """
                    SELECT id_organizacion, envio_automatico_email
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

            habilitado = org.get("envio_automatico_email")
            if habilitado is None:
                habilitado = True

            return {
                "status": "success",
                "id_organizacion": str(id_organizacion),
                "envio_automatico_email": bool(habilitado),
            }

    @classmethod
    def actualizar_configuracion_envio_email(
        cls, id_organizacion: str, envio_automatico_email: bool, usuario: dict
    ) -> Dict[str, Any]:
        """Actualiza el switch para habilitar o deshabilitar el envío automático de correos (requiere Maestro)."""
        if not id_organizacion or not str(id_organizacion).strip():
            raise ValueError("El parámetro 'id_organizacion' es obligatorio.")
        exigir_misma_organizacion(id_organizacion, usuario)

        with get_db() as db:
            org = db.execute(
                text("SELECT id_organizacion FROM organizacion WHERE id_organizacion = :id_org"),
                {"id_org": str(usuario["id_organizacion"])},
            ).mappings().first()

            if not org:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Organización no encontrada.",
                )

            db.execute(
                text(
                    """
                    UPDATE organizacion
                    SET envio_automatico_email = :habilitado
                    WHERE id_organizacion = :id_org
                    """
                ),
                {
                    "id_org": str(id_organizacion),
                    "habilitado": bool(envio_automatico_email),
                },
            )
            if hasattr(db, "commit") and callable(getattr(db, "commit")):
                db.commit()

        estado_txt = "habilitado" if envio_automatico_email else "deshabilitado"
        logger.info(
            f"[OrganizacionService] Envío automático de correo {estado_txt} para organización "
            f"{id_organizacion} por usuario {usuario.get('id_user')}."
        )

        return {
            "status": "success",
            "message": f"Envío automático de respuestas por correo {estado_txt} exitosamente.",
            "id_organizacion": str(id_organizacion),
            "envio_automatico_email": bool(envio_automatico_email),
        }
