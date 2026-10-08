from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from typing import List, Optional
from app.db.postgres import get_db
from app.models.plantilla_respuesta import PlantillaRespuesta
from app.modules.seguridad.dependencies import (
    exigir_misma_organizacion,
    exigir_rol,
    obtener_usuario_actual,
)
from sqlalchemy.orm import Session
from app.api.v1.endpoints.auth import (
    UsuarioActual,
    require_roles,
    validar_organizacion,
)
from app.modules.seguridad.roles import Rol

router = APIRouter(prefix="/plantillas", tags=["Plantillas de Respuesta"])

class PlantillaCreate(BaseModel):
    id_organizacion: str = Field(..., description="ID de la organización")
    nombre: str = Field(..., description="Nombre descriptivo de la plantilla")
    tipo_resolucion: str = Field(..., description="procedente, no_procedente, parcial, etc.")
    contenido: str = Field(..., description="El contenido de la plantilla con marcadores")
    activa: bool = True

class PlantillaUpdate(BaseModel):
    nombre: Optional[str] = None
    tipo_resolucion: Optional[str] = None
    contenido: Optional[str] = None
    activa: Optional[bool] = None

class PlantillaResponse(PlantillaCreate):
    id: int
    
    class Config:
        from_attributes = True

@router.post("/", response_model=PlantillaResponse)
def crear_plantilla(
    plantilla: PlantillaCreate,
    usuario: dict = Depends(obtener_usuario_actual),
):
    exigir_rol(usuario, "MAESTRO")
    exigir_misma_organizacion(plantilla.id_organizacion, usuario)
    with get_db() as db:
        datos = plantilla.model_dump()
        datos["id_organizacion"] = str(usuario["id_organizacion"])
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

    with get_db() as db:
        query = db.query(PlantillaRespuesta).filter(
            PlantillaRespuesta.id_organizacion == str(usuario["id_organizacion"])
        )
        if activa is not None:
            query = query.filter(PlantillaRespuesta.activa == activa)
        return query.all()


@router.put("/{plantilla_id}", response_model=PlantillaResponse)
def actualizar_plantilla(
    plantilla_id: int,
    datos: PlantillaUpdate,
    usuario: dict = Depends(obtener_usuario_actual),
):
    exigir_rol(usuario, "MAESTRO")

    with get_db() as db:
        plantilla = (
            db.query(PlantillaRespuesta)
            .filter(
                PlantillaRespuesta.id == plantilla_id,
                PlantillaRespuesta.id_organizacion == str(usuario["id_organizacion"]),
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

    with get_db() as db:
        plantilla = (
            db.query(PlantillaRespuesta)
            .filter(
                PlantillaRespuesta.id == plantilla_id,
                PlantillaRespuesta.id_organizacion == str(usuario["id_organizacion"]),
            )
            .first()
        )
        if not plantilla:
            raise HTTPException(status_code=404, detail="Plantilla no encontrada")
            
        db.delete(plantilla)
        db.commit()
        return {"status": "success", "message": "Plantilla eliminada"}
