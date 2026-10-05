from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, BackgroundTasks
from pydantic import BaseModel
from typing import Optional, Any
import shutil
import tempfile
from pathlib import Path
import os
import uuid

from llama_index.core import Document
from llama_index.core.node_parser import SentenceSplitter

from app.modules.conocimiento.normativa.batch_loader import BatchLoader
from app.modules.conocimiento.normativa.constants import CHUNK_SIZE

router = APIRouter(prefix="/conocimiento", tags=["Base de Conocimiento"])


class MarcoNormativoResponse(BaseModel):
    status: str
    pipeline: Optional[dict] = None
    storage: Optional[dict] = None


@router.post("/marco-normativo/cargar", response_model=MarcoNormativoResponse)
async def cargar_marco_normativo(
    force_reload: bool = False,
    # TODO: Inyectar dependencias de auth aquí para requerir rol 'DEV' o 'ADMIN'
):
    """
    (Solo Admins/Devs) Ejecuta el pipeline completo del marco normativo nacional (SIC).
    Limpia, segmenta y almacena en la colección compartida de ChromaDB.
    """
    try:
        loader = BatchLoader()
        result = loader.load_full_marco_pipeline(force_reload=force_reload)
        return {"status": "success", **result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/organizacion/documento/cargar")
async def cargar_documento_interno(
    # TODO: Inyectar dependencia del usuario actual para obtener su id_organizacion real
    # current_user = Depends(get_current_user),
    
    file: UploadFile = File(...),
    department_code: str = Form(...),
    ticket_type: str = Form(...),
    id_organizacion: str = Form(..., description="Temporalmente por Form, luego será por Auth token"),
):
    """
    (Usuario Maestro) Carga un documento interno de la empresa, lo segmenta (chunks más pequeños)
    y lo almacena en la colección AISLADA de la organización.
    """
    # 1. Validar que el archivo sea txt o pdf (para este ejemplo asumimos TXT)
    if not file.filename.endswith('.txt'):
        raise HTTPException(status_code=400, detail="Por ahora solo se soportan archivos .txt")
        
    temp_file_path = None
    try:
        # 2. Guardar temporalmente
        fd, temp_file_path = tempfile.mkstemp(suffix=".txt")
        with os.fdopen(fd, "wb") as f:
            shutil.copyfileobj(file.file, f)
            
        with open(temp_file_path, "r", encoding="utf-8") as f:
            content = f.read()
            
        # 3. Crear LlamaIndex Document con los metadatos que dicta la lógica de negocio
        doc = Document(
            text=content,
            metadata={
                "id_marco_normativo": "none", # Es interno, no pertenece al marco nacional
                "id_organizacion": id_organizacion,
                "tipo_documento": "interno",
                "department_code": department_code,
                "ticket_type": ticket_type, # Puede ser CSV o string según el uso
                "document_source": file.filename,
            }
        )
        
        # 4. Chunking (Más pequeño para internos)
        # 512 tokens en vez de 1024 para ser más directos con manuales internos
        splitter = SentenceSplitter(chunk_size=512, chunk_overlap=50)
        nodes = splitter.get_nodes_from_documents([doc])
        
        # Asignar un ID consistente a los chunks para no duplicar si suben el mismo doc
        # Para un caso real, un hash del contenido ayudaría a evitar dupes si cambian el nombre
        for i, node in enumerate(nodes):
            node.id_ = f"{id_organizacion}_{file.filename}_chunk_{i}"
            
        # 5. Cargar a ChromaDB
        loader = BatchLoader()
        result = loader.load_org_documents(
            id_organizacion=id_organizacion,
            nodes=nodes
        )
        
        return {
            "status": "success",
            "message": "Documento procesado e indexado correctamente.",
            "details": result
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        # 6. Limpieza
        if temp_file_path and os.path.exists(temp_file_path):
            os.remove(temp_file_path)
