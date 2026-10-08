from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from typing import List, Optional
from app.db.postgres import get_db
from app.models.plantilla_respuesta import PlantillaRespuesta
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

@router.post(
    "/",
    response_model=PlantillaResponse,
)
def crear_plantilla(
    plantilla: PlantillaCreate,
    usuario: UsuarioActual = Depends(require_roles(Rol.MAESTRO)),
):
    validar_organizacion(usuario, plantilla.id_organizacion)
    with get_db() as db:
        nueva_plantilla = PlantillaRespuesta(**plantilla.model_dump())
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
    usuario: UsuarioActual = Depends(require_roles(Rol.MAESTRO)),
):
    validar_organizacion(usuario, id_organizacion)

    with get_db() as db:
        query = db.query(PlantillaRespuesta).filter(PlantillaRespuesta.id_organizacion == id_organizacion)
        if activa is not None:
            query = query.filter(PlantillaRespuesta.activa == activa)
        return query.all()


@router.put(
    "/{plantilla_id}",
    response_model=PlantillaResponse,
)
def actualizar_plantilla(
    plantilla_id: int,
    datos: PlantillaUpdate,
    usuario: UsuarioActual = Depends(require_roles(Rol.MAESTRO)),
):

    with get_db() as db:
        plantilla = db.query(PlantillaRespuesta).filter(
            PlantillaRespuesta.id == plantilla_id,
            PlantillaRespuesta.id_organizacion == usuario.id_organizacion,
        ).first()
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


@router.delete(
    "/{plantilla_id}",
)
def eliminar_plantilla(
    plantilla_id: int,
    usuario: UsuarioActual = Depends(require_roles(Rol.MAESTRO)),
):

    with get_db() as db:
        plantilla = db.query(PlantillaRespuesta).filter(
            PlantillaRespuesta.id == plantilla_id,
            PlantillaRespuesta.id_organizacion == usuario.id_organizacion,
        ).first()
        if not plantilla:
            raise HTTPException(status_code=404, detail="Plantilla no encontrada")
            
        db.delete(plantilla)
        db.commit()
        return {"status": "success", "message": "Plantilla eliminada"}
