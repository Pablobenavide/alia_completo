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
class PlantillaRenderRequest(BaseModel):
    plantilla_id: int
    id_pqr: Optional[str] = None
    tracking_number: Optional[str] = None
    decision: Optional[str] = None
    variables_adicionales: Optional[dict] = None

class PlantillaRenderResponse(BaseModel):
    plantilla_id: int
    nombre: str
    tipo_resolucion: str
    contenido_renderizado: str

@router.post("/renderizar", response_model=PlantillaRenderResponse)
def renderizar_plantilla_pqr(
    req: PlantillaRenderRequest,
    usuario: dict = Depends(obtener_usuario_actual),
):
    import re
    from sqlalchemy import text
    org_id = UUID(str(usuario["id_organizacion"]))

    with get_db() as db:
        plantilla = (
            db.query(PlantillaRespuesta)
            .filter(
                PlantillaRespuesta.id == req.plantilla_id,
                PlantillaRespuesta.id_organizacion == org_id,
            )
            .first()
        )
        if not plantilla:
            raise HTTPException(status_code=404, detail="Plantilla no encontrada")

        texto_base = plantilla.contenido
        valores = {
            "decision": req.decision or plantilla.tipo_resolucion,
            "tipo_resolucion": plantilla.tipo_resolucion,
            "resolucion": (req.decision or plantilla.tipo_resolucion).replace("_", " ").capitalize(),
        }

        # Extraer datos de la PQR si se envió id_pqr o tracking_number
        if req.id_pqr or req.tracking_number:
            pqr_query = text("""
                SELECT p.id_pqr, p.tracking_number, p.ticket_type, p.priority,
                       p.sanitized_text, p.original_text, p.created_at, p.due_date,
                       p.client_name, p.client_email,
                       rd.fuentes_rag
                FROM pqr_request p
                LEFT JOIN response_draft rd ON rd.id_pqr = p.id_pqr
                WHERE (p.id_pqr = :id_pqr OR p.tracking_number = :tracking)
                  AND p.id_organizacion = :id_org
                LIMIT 1
            """)
            pqr_row = db.execute(
                pqr_query,
                {
                    "id_pqr": req.id_pqr or "00000000-0000-0000-0000-000000000000",
                    "tracking": req.tracking_number or "",
                    "id_org": str(org_id),
                }
            ).mappings().first()

            if pqr_row:
                radicado = pqr_row["tracking_number"] or ""
                valores["numero_ticket"] = radicado
                valores["ticket"] = radicado
                valores["radicado"] = radicado
                valores["nombre_solicitante"] = pqr_row["client_name"] or "Ciudadano Radicante"
                valores["cliente"] = valores["nombre_solicitante"]
                valores["usuario"] = valores["nombre_solicitante"]
                valores["correo_solicitante"] = pqr_row["client_email"] or ""
                desc = pqr_row["sanitized_text"] or pqr_row["original_text"] or ""
                valores["resumen_reclamacion"] = desc
                valores["hechos"] = desc

                created_dt = pqr_row["created_at"]
                if created_dt:
                    meses_es = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
                    fecha_rad_str = f"{created_dt.day} de {meses_es[created_dt.month - 1]} de {created_dt.year}"
                    valores["fecha_radicacion"] = fecha_rad_str
                    valores["fecha"] = fecha_rad_str

                # Extraer fuentes normativas de los soportes encontrados
                fuentes_data = pqr_row["fuentes_rag"]
                if fuentes_data and isinstance(fuentes_data, list):
                    titulos = []
                    for f in fuentes_data:
                        t = f.get("titulo") or f.get("origen") or ""
                        if t and t not in titulos and "Marco" not in t:
                            titulos.append(t)
                    if titulos:
                        valores["fundamento_normativo"] = ", ".join(titulos[:4]) + " y demás normatividad aplicable"

        # Fecha de respuesta formal en español
        ahora = datetime.now()
        meses_es = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
        fecha_formal = f"{ahora.day} de {meses_es[ahora.month - 1]} de {ahora.year}"
        valores.setdefault("fecha_respuesta", fecha_formal)
        valores.setdefault("fecha_de_respuesta", fecha_formal)
        valores.setdefault("fecha_emision", fecha_formal)
        valores.setdefault("fundamento_normativo", "la normativa legal aplicable y los reglamentos institucionales vigentes")

        # Placeholders de redacción guiada si no fueron provistos
        valores.setdefault("respuesta_formal", "[Escriba aquí el análisis y justificación formal según los soportes consultados]")
        valores.setdefault("accion_solucion", "[Indique aquí la acción, solución o restitución acordada para la solicitud]")
        valores.setdefault("aspectos_procedentes", "[Detalle aquí las pretensiones que resultan favorables o procedentes]")
        valores.setdefault("aspectos_improcedentes", "[Detalle aquí las pretensiones que resultan denegadas o no procedentes]")

        if req.variables_adicionales:
            valores.update(req.variables_adicionales)

        # Reemplazar marcadores: (k), [[k]], {{k}}
        for k, v in valores.items():
            if v is not None:
                patron = re.compile(rf"(\({re.escape(k)}\)|\[\[{re.escape(k)}\]\]|\{{{{{re.escape(k)}\}}}})", re.IGNORECASE)
                texto_base = patron.sub(lambda _: str(v), texto_base)

        return PlantillaRenderResponse(
            plantilla_id=plantilla.id,
            nombre=plantilla.nombre,
            tipo_resolucion=plantilla.tipo_resolucion,
            contenido_renderizado=texto_base,
        )
