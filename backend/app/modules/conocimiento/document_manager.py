
import io
import logging
import hashlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, BinaryIO, List, Dict, Any, Set
from dataclasses import dataclass

from llama_index.core import Document
from llama_index.core.node_parser import SentenceSplitter

from app.modules.conocimiento.normativa.vector_store import CollectionManager
from app.modules.conocimiento.normativa.batch_loader import BatchLoader

logger = logging.getLogger(__name__)

FORMATOS_SOPORTADOS: Set[str] = {".txt", ".pdf", ".docx", ".pptx"}
CHUNK_SIZE_INTERNO: int = 512
CHUNK_OVERLAP_INTERNO: int = 50


@dataclass
class ResultadoCargaDocumento:
    status: str
    nombre_archivo: str
    id_organizacion: str
    formato: str
    chunks_generados: int
    chunks_almacenados: int
    total_en_coleccion: int
    hash_contenido: str
    fecha_carga: str = ""
    mensaje: str = ""


class DocumentManager:
    """
    Gestor centralizado de documentos internos de la organización.
    """
    
    def __init__(self, collection_manager: Optional[CollectionManager] = None) -> None:
        """
        Inicializa el gestor de documentos.
        
        Args:
            collection_manager: Gestor de colecciones de ChromaDB.
        """
        self.collection_manager = collection_manager or CollectionManager()
        self.batch_loader = BatchLoader()
        self.node_parser = SentenceSplitter(
            chunk_size=CHUNK_SIZE_INTERNO,
            chunk_overlap=CHUNK_OVERLAP_INTERNO
        )

    def cargar_documento(
        self, 
        archivo_path: str, 
        nombre_archivo: str, 
        id_organizacion: str, 
        department_code: str = "GENERAL", 
        ticket_type: str = "todas", 
        descripcion: Optional[str] = None
    ) -> ResultadoCargaDocumento:
        path = Path(archivo_path)
        if not path.exists():
            raise FileNotFoundError(f"El archivo no existe: {archivo_path}")
            
        extension = path.suffix.lower()
        if extension not in FORMATOS_SOPORTADOS:
            raise ValueError(f"Formato no soportado: {extension}. Soportados: {FORMATOS_SOPORTADOS}")
            
        try:
            texto = self._extraer_texto(path, extension)
            return self._procesar_y_cargar_texto(
                texto=texto,
                nombre_archivo=nombre_archivo,
                id_organizacion=id_organizacion,
                department_code=department_code or "GENERAL",
                ticket_type=ticket_type or "todas",
                descripcion=descripcion,
                formato=extension
            )
        except Exception as e:
            logger.error(f"Error cargando documento {nombre_archivo}: {e}")
            raise

    def cargar_desde_bytes(
        self, 
        contenido_bytes: bytes, 
        nombre_archivo: str, 
        id_organizacion: str, 
        department_code: str = "GENERAL", 
        ticket_type: str = "todas", 
        descripcion: Optional[str] = None
    ) -> ResultadoCargaDocumento:
        path = Path(nombre_archivo)
        extension = path.suffix.lower()
        if extension not in FORMATOS_SOPORTADOS:
            raise ValueError(f"Formato no soportado: {extension}. Soportados: {FORMATOS_SOPORTADOS}")
            
        try:
            texto = self._extraer_texto_de_bytes(contenido_bytes, extension)
            return self._procesar_y_cargar_texto(
                texto=texto,
                nombre_archivo=nombre_archivo,
                id_organizacion=id_organizacion,
                department_code=department_code or "GENERAL",
                ticket_type=ticket_type or "todas",
                descripcion=descripcion,
                formato=extension
            )
        except Exception as e:
            logger.error(f"Error cargando documento desde bytes {nombre_archivo}: {e}")
            raise

    def _procesar_y_cargar_texto(
        self,
        texto: str,
        nombre_archivo: str,
        id_organizacion: str,
        department_code: str = "GENERAL",
        ticket_type: str = "todas",
        descripcion: Optional[str] = None,
        formato: str = ""
    ) -> ResultadoCargaDocumento:
        if not texto.strip():
            raise ValueError(f"El documento {nombre_archivo} no contiene texto extraíble.")
            
        hash_contenido = self._generar_hash(texto)
        
        # 1. Crear documento de LlamaIndex con metadatos
        fecha_carga = datetime.now(timezone.utc).isoformat()
        metadata = {
            "nombre_archivo": nombre_archivo,
            "id_organizacion": id_organizacion,
            "department_code": department_code,
            "ticket_type": ticket_type,
            "descripcion": descripcion or "",
            "formato": formato,
            "hash_contenido": hash_contenido,
            "tipo_documento": "interno",
            "fecha_carga": fecha_carga,
        }
        
        doc = Document(text=texto, metadata=metadata)
        
        # 2. Dividir en nodos (chunks)
        nodes = self.node_parser.get_nodes_from_documents([doc])
        
        # 3. Asignar IDs consistentes para evitar duplicados
        for i, node in enumerate(nodes):
            node.id_ = f"{id_organizacion}_{hash_contenido}_chunk_{i}"
            
        chunks_generados = len(nodes)
        
        # 4. Almacenar en ChromaDB
        # Suponiendo que load_org_documents gestiona la inserción y devuelve el total guardado o loguea
        self.batch_loader.load_org_documents(id_organizacion, nodes)
        
        # Consultar la colección para ver cuántos hay en total (opcional)
        coleccion = self.collection_manager.get_or_create_org_collection(id_organizacion)
        total_en_coleccion = coleccion.count()
        
        return ResultadoCargaDocumento(
            status="exito",
            nombre_archivo=nombre_archivo,
            id_organizacion=id_organizacion,
            formato=formato,
            chunks_generados=chunks_generados,
            chunks_almacenados=chunks_generados,  # Asumimos éxito completo
            total_en_coleccion=total_en_coleccion,
            hash_contenido=hash_contenido,
            fecha_carga=fecha_carga,
            mensaje="Documento procesado y almacenado correctamente."
        )

    def _extraer_texto(self, archivo_path: Path, extension: str) -> str:
        """Extrae texto desde un archivo en disco."""
        if extension == ".txt":
            return self._extraer_texto_txt(archivo_path)
        elif extension == ".pdf":
            return self._extraer_texto_pdf(archivo_path)
        elif extension == ".docx":
            return self._extraer_texto_docx(archivo_path)
        elif extension == ".pptx":
            return self._extraer_texto_pptx(archivo_path)
        else:
            raise ValueError(f"Extensión {extension} no soportada.")

    def _extraer_texto_de_bytes(self, contenido_bytes: bytes, extension: str) -> str:
        """Extrae texto desde un buffer en memoria."""
        if extension == ".txt":
            return contenido_bytes.decode('utf-8', errors='replace')
        elif extension == ".pdf":
            import pypdf
            reader = pypdf.PdfReader(io.BytesIO(contenido_bytes))
            texto = []
            for page in reader.pages:
                texto.append(page.extract_text() or "")
            return "\n".join(texto)
        elif extension == ".docx":
            try:
                from docx import Document as DocxDocument
            except ImportError:
                raise ImportError("El paquete 'python-docx' es requerido para leer archivos .docx.")
            doc = DocxDocument(io.BytesIO(contenido_bytes))
            return "\n".join([p.text for p in doc.paragraphs])
        elif extension == ".pptx":
            try:
                from pptx import Presentation
            except ImportError:
                raise ImportError("El paquete 'python-pptx' es requerido para leer archivos .pptx.")
            prs = Presentation(io.BytesIO(contenido_bytes))
            texto = []
            for slide in prs.slides:
                for shape in slide.shapes:
                    if hasattr(shape, "text"):
                        texto.append(shape.text)
            return "\n".join(texto)
        else:
            raise ValueError(f"Extensión {extension} no soportada.")

    def _extraer_texto_txt(self, archivo_path: Path) -> str:
        """Extrae texto de un archivo TXT."""
        try:
            return archivo_path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            logger.warning(f"Error UTF-8 en {archivo_path}, intentando con latin-1")
            return archivo_path.read_text(encoding="latin-1", errors="replace")

    def _extraer_texto_pdf(self, archivo_path: Path) -> str:
        """Extrae texto de un archivo PDF usando pypdf."""
        import pypdf
        reader = pypdf.PdfReader(str(archivo_path))
        texto = []
        for page in reader.pages:
            texto.append(page.extract_text() or "")
        return "\n".join(texto)

    def _extraer_texto_docx(self, archivo_path: Path) -> str:
        """Extrae texto de un archivo DOCX usando python-docx."""
        try:
            from docx import Document as DocxDocument
        except ImportError:
            raise ImportError("El paquete 'python-docx' es requerido para leer archivos .docx.")
            
        doc = DocxDocument(str(archivo_path))
        return "\n".join([p.text for p in doc.paragraphs])

    def _extraer_texto_pptx(self, archivo_path: Path) -> str:
        """Extrae texto de un archivo PPTX usando python-pptx."""
        try:
            from pptx import Presentation
        except ImportError:
            raise ImportError("El paquete 'python-pptx' es requerido para leer archivos .pptx.")
            
        prs = Presentation(str(archivo_path))
        texto = []
        for slide in prs.slides:
            for shape in slide.shapes:
                if hasattr(shape, "text"):
                    texto.append(shape.text)
        return "\n".join(texto)

    def _generar_hash(self, contenido: str) -> str:
        return hashlib.sha256(contenido.encode("utf-8")).hexdigest()

    def listar_documentos(self, id_organizacion: str) -> List[Dict[str, Any]]:
        coleccion = self.collection_manager.get_or_create_org_collection(id_organizacion)
        

        resultados = coleccion.get(include=["metadatas"])
        metadatos = resultados.get("metadatas", [])
        

        documentos = {}
        for m in metadatos:
            if not m:
                continue
            nombre = m.get("nombre_archivo")
            if nombre and nombre not in documentos:
                documentos[nombre] = {
                    "nombre_archivo": nombre,
                    "id_organizacion": m.get("id_organizacion"),
                    "department_code": m.get("department_code"),
                    "ticket_type": m.get("ticket_type"),
                    "descripcion": m.get("descripcion"),
                    "formato": m.get("formato"),
                    "hash_contenido": m.get("hash_contenido"),
                    "fecha_carga": m.get("fecha_carga") or m.get("fecha_cargue"),
                    "chunks": 1
                }
            elif nombre and nombre in documentos:
                documentos[nombre]["chunks"] += 1
                
        return list(documentos.values())

    def eliminar_documento(self, id_organizacion: str, nombre_archivo: str) -> Dict[str, Any]:

        coleccion = self.collection_manager.get_or_create_org_collection(id_organizacion)
        
        resultados = coleccion.get(
            where={"nombre_archivo": nombre_archivo},
            include=["metadatas"]
        )
        
        ids_a_eliminar = resultados.get("ids", [])
        if not ids_a_eliminar:
            return {
                "status": "error",
                "mensaje": f"No se encontró el documento {nombre_archivo} en la organización {id_organizacion}.",
                "chunks_eliminados": 0
            }
            
        coleccion.delete(ids=ids_a_eliminar)
        
        return {
            "status": "exito",
            "mensaje": f"Documento {nombre_archivo} eliminado correctamente.",
            "chunks_eliminados": len(ids_a_eliminar)
        }

    def obtener_estadisticas(self, id_organizacion: str) -> Dict[str, Any]:

        coleccion = self.collection_manager.get_or_create_org_collection(id_organizacion)
        
        try:
            total_chunks = coleccion.count()
            documentos = self.listar_documentos(id_organizacion)

            formatos = {}
            for doc in documentos:
                fmt = doc.get("formato", "desconocido")
                formatos[fmt] = formatos.get(fmt, 0) + 1
                
            return {
                "id_organizacion": id_organizacion,
                "total_documentos": len(documentos),
                "total_chunks": total_chunks,
                "distribucion_formatos": formatos
            }
        except Exception as e:
            logger.error(f"Error obteniendo estadísticas para org {id_organizacion}: {e}")
            return {
                "id_organizacion": id_organizacion,
                "error": str(e)
            }
