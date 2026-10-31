from datetime import datetime
from uuid import UUID
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Union
from app.db.postgres import get_db
from app.models.organization import Organizacion  # Asegura registro de tabla 'organizacion' en Base.metadata
from app.models.response_template import PlantillaRespuesta
from app.modules.security.dependencies import (
    exigir_misma_organizacion,
    exigir_rol,
    obtener_usuario_actual,
)

router = APIRouter(prefix="/templates", tags=["Plantillas de Respuesta"])

class PlantillaCreate(BaseModel):
    id_organizacion: Optional[str] = Field(None, description="ID de la organización")
    nombre: str = Field(..., description="Nombre descriptivo de la plantilla")
    tipo_resolucion: str = Field(..., description="procedente, no_procedente o parcial")
    contenido: str = Field(..., description="El contenido de la plantilla con marcadores")
    activa: bool = True

class PlantillaUpdate(BaseModel):
    nombre: Optional[str] = None
    tipo_resolucion: Optional[str] = None
    contenido: Optional[str] = None
    activa: Optional[bool] = None

class PlantillaResponse(BaseModel):
    id: int
    id_organizacion: Union[str, UUID]
    nombre: str
    tipo_resolucion: str
    contenido: str
    activa: bool
    fecha_creacion: Optional[datetime] = None
    fecha_actualizacion: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)

@router.post("/", response_model=PlantillaResponse)
def crear_plantilla(
    plantilla: PlantillaCreate,
    usuario: dict = Depends(obtener_usuario_actual),
):
    exigir_rol(usuario, "MAESTRO")
    if plantilla.id_organizacion:
        exigir_misma_organizacion(plantilla.id_organizacion, usuario)

    with get_db() as db:
        datos = plantilla.model_dump()
        org_id = UUID(str(usuario["id_organizacion"]))
        datos["id_organizacion"] = org_id
        nueva_plantilla = PlantillaRespuesta(**datos)
        db.add(nueva_plantilla)
        try:
            db.commit()
            db.refresh(nueva_plantilla)
            return nueva_plantilla
        except Exception as e:
            db.rollback()
            raise HTTPException(status_code=500, detail=f"Error al guardar: {str(e)}")

@router.get("/organizacion/{id_organizacion}", response_model=List[PlantillaResponse])
def listar_plantillas(
    id_organizacion: str,
    activa: Optional[bool] = None,
    usuario: dict = Depends(obtener_usuario_actual),
):
    exigir_misma_organizacion(id_organizacion, usuario)
    org_id = UUID(str(usuario["id_organizacion"]))

    with get_db() as db:
        query = db.query(PlantillaRespuesta).filter(
            PlantillaRespuesta.id_organizacion == org_id
        )
        if activa is not None:
            query = query.filter(PlantillaRespuesta.activa == activa)
        return query.order_by(PlantillaRespuesta.fecha_creacion.desc()).all()

@router.get("/{plantilla_id}", response_model=PlantillaResponse)
def obtener_plantilla(
    plantilla_id: int,
    usuario: dict = Depends(obtener_usuario_actual),
):
    org_id = UUID(str(usuario["id_organizacion"]))
    with get_db() as db:
        plantilla = (
            db.query(PlantillaRespuesta)
            .filter(
                PlantillaRespuesta.id == plantilla_id,
                PlantillaRespuesta.id_organizacion == org_id,
            )
            .first()
        )
        if not plantilla:
            raise HTTPException(status_code=404, detail="Plantilla no encontrada")
        return plantilla

@router.put("/{plantilla_id}", response_model=PlantillaResponse)
def actualizar_plantilla(
    plantilla_id: int,
    datos: PlantillaUpdate,
    usuario: dict = Depends(obtener_usuario_actual),
):
    exigir_rol(usuario, "MAESTRO")
    org_id = UUID(str(usuario["id_organizacion"]))

    with get_db() as db:
        plantilla = (
            db.query(PlantillaRespuesta)
            .filter(
                PlantillaRespuesta.id == plantilla_id,
                PlantillaRespuesta.id_organizacion == org_id,
            )
            .first()
        )
        if not plantilla:
            raise HTTPException(status_code=404, detail="Plantilla no encontrada")
            
        for key, value in datos.model_dump(exclude_unset=True).items():
            setattr(plantilla, key, value)
            
        try:
            db.commit()
            db.refresh(plantilla)
            return plantilla
        except Exception as e:
            db.rollback()
            raise HTTPException(status_code=500, detail=f"Error al actualizar: {str(e)}")

@router.delete("/{plantilla_id}")
def eliminar_plantilla(
    plantilla_id: int,
    usuario: dict = Depends(obtener_usuario_actual),
):
    exigir_rol(usuario, "MAESTRO")
    org_id = UUID(str(usuario["id_organizacion"]))

    with get_db() as db:
        plantilla = (
            db.query(PlantillaRespuesta)
            .filter(
                PlantillaRespuesta.id == plantilla_id,
                PlantillaRespuesta.id_organizacion == org_id,
            )
            .first()
        )
        if not plantilla:
            raise HTTPException(status_code=404, detail="Plantilla no encontrada")
            
        db.delete(plantilla)
        db.commit()
        return {"status": "success", "message": "Plantilla eliminada"}
