from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.pqrs.core.auth_deps import require_role
from app.modules.pqrs.core.database import get_db
from app.modules.pqrs.models.funcionario import Funcionario, FuncionarioRole
from app.modules.pqrs.models.outbox_event import OutboxEvent
from app.modules.pqrs.schemas.event import AckResponse, OutboxEventOut

router = APIRouter(
    prefix="/events",
    tags=["Events"],
    dependencies=[Depends(require_role(FuncionarioRole.MASTER))],
)


@router.get("/pending", response_model=list[OutboxEventOut])
def get_pending_events(
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    _: Funcionario = Depends(require_role(FuncionarioRole.MASTER)),
):
    events = db.scalars(
        select(OutboxEvent)
        .where(OutboxEvent.processed.is_(False))
        .order_by(OutboxEvent.created_at.asc())
        .limit(limit)
    ).all()

    return [
        OutboxEventOut(
            event_id=evt.id,
            event_type=evt.event_type,
            payload=evt.payload,
            created_at=evt.created_at,
        )
        for evt in events
    ]


@router.post("/{event_id}/ack", response_model=AckResponse)
def acknowledge_event(
    event_id: UUID,
    db: Session = Depends(get_db),
    _: Funcionario = Depends(require_role(FuncionarioRole.MASTER)),
):
    event = db.get(OutboxEvent, event_id)
    if not event:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Event not found")

    if not event.processed:
        event.processed = True
        event.processed_at = datetime.now(timezone.utc)
        db.commit()

    return AckResponse(status="acknowledged")
