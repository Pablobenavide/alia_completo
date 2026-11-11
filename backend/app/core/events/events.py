from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List
import uuid

@dataclass
class BaseEvent:
    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    @property
    def event_name(self) -> str:
        return self.__class__.__name__

@dataclass
class PQRReceivedEvent(BaseEvent):
    id_pqr: str = ""
    id_organizacion: str = ""
    tracking_number: str = ""
    ticket_type: str = "PETITION"  # PETITION, COMPLAINT, CLAIM, SUGGESTION
    priority: str = "MEDIUM"        # HIGH, MEDIUM, LOW
    department_code: str = "GENERAL"
    raw_text: str = ""
    external_reference: Optional[str] = None
    variables_sistema: Dict[str, Any] = field(default_factory=dict)

@dataclass
class PQRSanitizedEvent(BaseEvent):
    id_pqr: str = ""
    id_organizacion: str = ""
    tracking_number: str = ""
    ticket_type: str = "PETITION"
    priority: str = "MEDIUM"
    department_code: str = "GENERAL"
    sanitized_text: str = ""
    external_reference: Optional[str] = None
    variables_sistema: Dict[str, Any] = field(default_factory=dict)

@dataclass
class RAGContextRetrievedEvent(BaseEvent):
    id_pqr: str = ""
    id_organizacion: str = ""
    tracking_number: str = ""
    total_fragmentos: int = 0
    fragmentos_fuentes: List[str] = field(default_factory=list)

@dataclass
class DraftGeneratedEvent(BaseEvent):
    id_pqr: str = ""
    id_organizacion: str = ""
    tracking_number: str = ""
    decision: str = "procedente"
    draft_text: str = ""
    prompt_tokens: int = 0
    completion_tokens: int = 0
    latency_ms: int = 0
    ai_model_version: str = "unknown"
    advertencias: List[str] = field(default_factory=list)
    fuentes_rag: List[Dict[str, Any]] = field(default_factory=list)

@dataclass
class PQRAssignedEvent(BaseEvent):
    id_pqr: str = ""
    id_response: str = ""
    id_organizacion: str = ""
    tracking_number: str = ""
    assigned_to_user_id: Optional[str] = None
    analyst_name: Optional[str] = None

@dataclass
class PQRApprovedEvent(BaseEvent):
    id_pqr: str = ""
    id_response: str = ""
    id_organizacion: str = ""
    approved_by_user_id: str = ""
    final_text: str = ""
    was_modified: bool = False
    tracking_number: Optional[str] = None
    client_email: Optional[str] = None
    client_name: Optional[str] = None
