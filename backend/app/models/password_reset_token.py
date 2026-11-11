from datetime import datetime, timezone
import uuid
from sqlalchemy import Column, String, DateTime, Text, Boolean, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from app.models.base import Base

class PasswordResetToken(Base):
    __tablename__ = "password_reset_token"

    id_token = Column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    id_usuario = Column(
        UUID(as_uuid=True),
        ForeignKey("usuario_sistema.id_user", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    email = Column(Text, nullable=False, index=True)
    token_hash = Column(Text, nullable=False)
    token_plano = Column(Text, nullable=True)
    expira_en = Column(DateTime(timezone=True), nullable=False)
    utilizado = Column(Boolean, nullable=False, default=False)
    fecha_creacion = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
