import re
from datetime import date
from typing import Optional
from fastapi import HTTPException, status

def validar_tracking_number(tracking_number: Optional[str]) -> Optional[str]:
    """Valida formato seguro del número de radicado."""
    if not tracking_number:
        return None
    cleaned = tracking_number.strip().upper()
    if not re.match(r"^[A-Z0-9\-_]{4,50}$", cleaned):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="El número de radicado debe tener entre 4 y 50 caracteres alfanuméricos.",
        )
    return cleaned

def validar_fecha_vencimiento(fecha: Optional[date]) -> Optional[date]:
    """Valida que la fecha de vencimiento sea futura o actual."""
    if fecha and fecha < date.today():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="La fecha límite de respuesta no puede ser anterior a la fecha actual.",
        )
    return fecha

