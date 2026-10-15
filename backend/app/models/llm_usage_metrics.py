import uuid
from sqlalchemy import Column, Integer, Text, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from app.models.base import Base


class LLMUsageMetrics(Base):
    __tablename__ = "llm_usage_metrics"

    id_metric = Column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    id_response = Column(
        UUID(as_uuid=True),
        ForeignKey("response_draft.id_response", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    prompt_tokens = Column(Integer, nullable=False, default=0)
    completion_tokens = Column(Integer, nullable=False, default=0)
    latency_ms = Column(Integer, nullable=False, default=0)
    ai_model_version = Column(Text, nullable=True)
