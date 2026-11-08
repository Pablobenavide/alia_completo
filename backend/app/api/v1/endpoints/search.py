import logging
from typing import Optional
from fastapi import APIRouter, Depends, Query, status

from app.modules.search.schemas import (
    TicketBusquedaResponse,
    TicketHistorialResponse,
    ListaTicketsBusquedaResponse,
)
from app.modules.search.service import BusquedaTicketService
from app.modules.security.dependencies import obtener_usuario_actual

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Búsqueda y Trazabilidad de Tickets (HU-25)"])

@router.get(
    "/tickets/{tracking_number}",
    response_model=TicketBusquedaResponse,
    summary="Buscar PQR por número de ticket/radicado con trazabilidad (HU-25)",
)
def buscar_ticket_por_radicado(
    tracking_number: str,
    usuario: dict = Depends(obtener_usuario_actual),
):
    """Busca una PQR por su número de ticket, con nivel de detalle según el rol:

    - MAESTRO: Ve la trazabilidad completa de cualquier ticket de su organización.
    - SUPERVISOR: Ve la trazabilidad completa de los tickets de sus analistas asignados (su equipo).
      Nunca ve la trazabilidad de un ticket ajeno a su equipo.
    - ANALISTA: Ve el estado y la respuesta de los tickets que tiene o tuvo asignados.
    - Fuera de alcance o inexistente: Retorna 404 sin exponer información.
    """
    return BusquedaTicketService.buscar_por_tracking(
        tracking_number=tracking_number,
        usuario=usuario,
    )

@router.get(
    "/search/tickets/{tracking_number}",
    response_model=TicketBusquedaResponse,
    summary="Búsqueda de ticket por radicado (Ruta alternativa)",
)
def buscar_ticket_ruta_search(
    tracking_number: str,
    usuario: dict = Depends(obtener_usuario_actual),
):
    """Alias del endpoint de búsqueda por número de ticket."""
    return BusquedaTicketService.buscar_por_tracking(
        tracking_number=tracking_number,
        usuario=usuario,
    )

@router.get(
    "/search",
    response_model=TicketBusquedaResponse,
    summary="Búsqueda de ticket mediante query param (HU-25)",
)
def buscar_ticket_query_param(
    tracking_number: str = Query(..., description="Número de radicado/ticket a buscar"),
    usuario: dict = Depends(obtener_usuario_actual),
):
    """Permite buscar un ticket usando parámetro de consulta (?tracking_number=...)."""
    return BusquedaTicketService.buscar_por_tracking(
        tracking_number=tracking_number,
        usuario=usuario,
    )

@router.get(
    "/tickets",
    response_model=ListaTicketsBusquedaResponse,
    summary="Listar tickets del usuario o buscar por radicado (HU-25)",
)
def listar_o_buscar_tickets(
    tracking_number: Optional[str] = Query(None, description="Filtro opcional por radicado"),
    limit: int = Query(100, ge=1, le=200, description="Límite de resultados"),
    offset: int = Query(0, ge=0, description="Desplazamiento para paginación"),
    usuario: dict = Depends(obtener_usuario_actual),
):
    """Lista tickets según el alcance del usuario o filtra por número de radicado."""
    return BusquedaTicketService.listar_o_buscar_tickets(
        usuario=usuario,
        tracking_number=tracking_number,
        limit=limit,
        offset=offset,
    )

@router.get(
    "/tickets/{tracking_number}/historial",
    response_model=TicketHistorialResponse,
    summary="Consultar línea de tiempo completa del historial (Maestro y Supervisor)",
)
def consultar_historial_por_ticket(
    tracking_number: str,
    usuario: dict = Depends(obtener_usuario_actual),
):
    """Devuelve la línea de tiempo completa de un ticket para roles con permiso (Maestro y Supervisor).

    El rol Analista recibe 403 Forbidden para esta consulta específica de trazabilidad completa.
    """
    return BusquedaTicketService.consultar_historial_completo(
        tracking_number=tracking_number,
        usuario=usuario,
    )

@router.get(
    "/tickets/historial",
    response_model=TicketHistorialResponse,
    summary="Consultar historial por query param (Maestro y Supervisor)",
)
def consultar_historial_query_param(
    tracking_number: str = Query(..., description="Número de radicado"),
    usuario: dict = Depends(obtener_usuario_actual),
):
    """Permite consultar el historial completo vía query param (?tracking_number=...)."""
    return BusquedaTicketService.consultar_historial_completo(
        tracking_number=tracking_number,
        usuario=usuario,
    )
