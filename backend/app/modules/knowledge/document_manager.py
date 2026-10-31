import io
import logging
import hashlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, BinaryIO, List, Dict, Any, Set
from dataclasses import dataclass

from llama_index.core import Document
from llama_index.core.node_parser import SentenceSplitter

from app.modules.knowledge.regulatory.vector_store import CollectionManager
from app.modules.knowledge.regulatory.batch_loader import BatchLoader
from app.modules.knowledge.regulatory.text_cleaner import TextCleaner

logger = logging.getLogger(__name__)

FORMATOS_SOPORTADOS: Set[str] = {".txt", ".pdf", ".docx", ".pptx"}
CHUNK_SIZE_INTERNO: int = 512
CHUNK_OVERLAP_INTERNO: int = 50

def normalizar_tipo_documento(tipo: Optional[str]) -> str:
    """Normaliza el tipo de documento a 'NORMATIVA_INTERNA' o 'NORMATIVA_LEGAL_EXTERNA'."""
    if not tipo:
        return "NORMATIVA_INTERNA"
    tipo_upper = str(tipo).strip().upper()
    if "LEGAL" in tipo_upper or "EXTERNA" in tipo_upper:
        return "NORMATIVA_LEGAL_EXTERNA"
    return "NORMATIVA_INTERNA"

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
    tipo_documento: str = "NORMATIVA_INTERNA"
    cargado_por: str = ""
    fecha_carga: str = ""
    mensaje: str = ""

class DocumentManager:
    """Gestor centralizado de documentos institucionales y normativos de la organización."""

    def __init__(self, collection_manager: Optional[CollectionManager] = None) -> None:
        """Inicializa el gestor de documentos."""
        self.collection_manager = collection_manager or CollectionManager()
        self.batch_loader = BatchLoader(collection_manager=self.collection_manager)
        self._cleaner = TextCleaner()
        self.node_parser = SentenceSplitter(
            chunk_size=CHUNK_SIZE_INTERNO,
            chunk_overlap=CHUNK_OVERLAP_INTERNO,
        )

    def cargar_documento(
        self,
        archivo_path: str,
        nombre_archivo: str,
        id_organizacion: str,
        department_code: str = "GENERAL",
        ticket_type: str = "todas",
        descripcion: Optional[str] = None,
        tipo_documento: str = "NORMATIVA_INTERNA",
        cargado_por: Optional[str] = None,
        cargado_por_nombre: Optional[str] = None,
    ) -> ResultadoCargaDocumento:
        if not id_organizacion or not str(id_organizacion).strip():
            raise ValueError(
                "El parámetro 'id_organizacion' es obligatorio para operar sobre documentos de la organización."
            )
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
                tipo_documento=tipo_documento,
                cargado_por=cargado_por,
                cargado_por_nombre=cargado_por_nombre,
                formato=extension,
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
        descripcion: Optional[str] = None,
        tipo_documento: str = "NORMATIVA_INTERNA",
        cargado_por: Optional[str] = None,
        cargado_por_nombre: Optional[str] = None,
    ) -> ResultadoCargaDocumento:
        if not id_organizacion or not str(id_organizacion).strip():
            raise ValueError(
                "El parámetro 'id_organizacion' es obligatorio para operar sobre documentos de la organización."
            )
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
                tipo_documento=tipo_documento,
                cargado_por=cargado_por,
                cargado_por_nombre=cargado_por_nombre,
                formato=extension,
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
        tipo_documento: str = "NORMATIVA_INTERNA",
        cargado_por: Optional[str] = None,
        cargado_por_nombre: Optional[str] = None,
        formato: str = "",
    ) -> ResultadoCargaDocumento:
        if not id_organizacion or not str(id_organizacion).strip():
            raise ValueError(
                "El parámetro 'id_organizacion' es obligatorio para operar sobre documentos de la organización."
            )
        if not texto.strip():
            raise ValueError(f"El documento {nombre_archivo} no contiene texto extraíble.")

        # HU-05: Limpieza de texto previa al chunking
        texto_limpio = self._cleaner.clean(texto)
        if not texto_limpio.strip():
            texto_limpio = texto.strip()

        hash_contenido = self._generar_hash(texto_limpio)
        tipo_normativa = normalizar_tipo_documento(tipo_documento)
        fecha_carga = datetime.now(timezone.utc).isoformat()

        # 1. Crear documento LlamaIndex con metadatos completos para filtrado RAG
        metadata = {
            "nombre_archivo": nombre_archivo,
            "source_file": nombre_archivo,
            "document_source": nombre_archivo,
            "id_organizacion": id_organizacion,
            "department_code": department_code,
            "ticket_type": ticket_type,
            "tipo_documento": tipo_normativa,
            "descripcion": descripcion or "",
            "formato": formato,
            "hash_contenido": hash_contenido,
            "cargado_por": str(cargado_por) if cargado_por else "",
            "cargado_por_nombre": str(cargado_por_nombre) if cargado_por_nombre else "",
            "activo": True,
            "fecha_carga": fecha_carga,
        }

        doc = Document(text=texto_limpio, metadata=metadata)

        # 2. HU-05: Segmentar en nodos (chunks)
        nodes = self.node_parser.get_nodes_from_documents([doc])

        # 3. Asignar IDs consistentes y metadatos por chunk
        for i, node in enumerate(nodes):
            node.id_ = f"{id_organizacion}_{hash_contenido}_chunk_{i}"
            node.metadata["chunk_index"] = i
            node.metadata["tipo_documento"] = tipo_normativa
            node.metadata["activo"] = True
            node.metadata["cargado_por"] = str(cargado_por) if cargado_por else ""
            node.metadata["cargado_por_nombre"] = str(cargado_por_nombre) if cargado_por_nombre else ""
            node.metadata["document_source"] = nombre_archivo

        chunks_generados = len(nodes)

        # 4. Remover versión previa si existía en ChromaDB antes de reindexar
        try:
            self.eliminar_documento(id_organizacion, nombre_archivo)
        except Exception as e:
            logger.debug(f"Limpieza de versión previa para {nombre_archivo}: {e}")

        # 5. HU-06: Almacenar e indexar en ChromaDB
        self.batch_loader.load_org_documents(id_organizacion, nodes)

        coleccion = self.collection_manager.get_or_create_org_collection(id_organizacion)
        total_en_coleccion = coleccion.count()

        # 6. Sincronizar en base de datos PostgreSQL si está disponible
        self._sincronizar_db_carga(
            id_organizacion=id_organizacion,
            nombre_archivo=nombre_archivo,
            tipo_documento=tipo_normativa,
            department_code=department_code,
            ticket_type=ticket_type,
            descripcion=descripcion,
            formato=formato,
            hash_contenido=hash_contenido,
            chunks_generados=chunks_generados,
            cargado_por=cargado_por,
        )

        return ResultadoCargaDocumento(
            status="exito",
            nombre_archivo=nombre_archivo,
            id_organizacion=id_organizacion,
            tipo_documento=tipo_normativa,
            formato=formato,
            chunks_generados=chunks_generados,
            chunks_almacenados=chunks_generados,
            total_en_coleccion=total_en_coleccion,
            hash_contenido=hash_contenido,
            cargado_por=str(cargado_por) if cargado_por else "",
            fecha_carga=fecha_carga,
            mensaje="Documento procesado e indexado correctamente en la base de conocimiento.",
        )

    def _sincronizar_db_carga(
        self,
        id_organizacion: str,
        nombre_archivo: str,
        tipo_documento: str,
        department_code: str,
        ticket_type: str,
        descripcion: Optional[str],
        formato: str,
        hash_contenido: str,
        chunks_generados: int,
        cargado_por: Optional[str],
    ) -> None:
        try:
            import uuid
            from app.db.postgres import get_db
            from app.models.knowledge_document import DocumentoBaseConocimiento

            org_uuid = uuid.UUID(str(id_organizacion)) if str(id_organizacion).count("-") == 4 else None
            user_uuid = uuid.UUID(str(cargado_por)) if cargado_por and str(cargado_por).count("-") == 4 else None

            if not org_uuid or not user_uuid:
                return

            with get_db() as db:
                doc_db = db.query(DocumentoBaseConocimiento).filter(
                    DocumentoBaseConocimiento.id_organizacion == org_uuid,
                    DocumentoBaseConocimiento.nombre_archivo == nombre_archivo,
                ).first()

                ahora = datetime.now(timezone.utc)
                if not doc_db:
                    doc_db = DocumentoBaseConocimiento(
                        id_organizacion=org_uuid,
                        nombre_archivo=nombre_archivo,
                        tipo_documento=tipo_documento,
                        department_code=department_code,
                        ticket_type=ticket_type,
                        descripcion=descripcion,
                        formato=formato,
                        hash_contenido=hash_contenido,
                        chunks_generados=chunks_generados,
                        cargado_por=user_uuid,
                        activo=True,
                        uploaded_at=ahora,
                    )
                    db.add(doc_db)
                else:
                    doc_db.tipo_documento = tipo_documento
                    doc_db.department_code = department_code
                    doc_db.ticket_type = ticket_type
                    doc_db.descripcion = descripcion
                    doc_db.formato = formato
                    doc_db.hash_contenido = hash_contenido
                    doc_db.chunks_generados = chunks_generados
                    doc_db.cargado_por = user_uuid
                    doc_db.activo = True
                    doc_db.desactivado_por = None
                    doc_db.fecha_desactivacion = None
                    doc_db.uploaded_at = ahora

                db.commit()
        except Exception as e:
            logger.debug(f"Persistencia relacional no disponible para carga: {e}")

    def cambiar_estado_documento(
        self,
        id_organizacion: str,
        nombre_archivo: str,
        activo: bool,
        usuario_id: Optional[str] = None,
        usuario_nombre: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Permite activar o desactivar un documento sin eliminarlo (HU-17)."""
        coleccion = self.collection_manager.get_or_create_org_collection(id_organizacion)
        resultados = coleccion.get(
            where={"nombre_archivo": nombre_archivo},
            include=["metadatas"]
        )

        ids = resultados.get("ids", [])
        metadatas = resultados.get("metadatas", [])
        ahora_iso = datetime.now(timezone.utc).isoformat()

        if ids and metadatas:
            nuevos_metas = []
            for m in metadatas:
                m_copy = dict(m) if m else {}
                m_copy["activo"] = activo
                if not activo:
                    m_copy["desactivado_por"] = str(usuario_id) if usuario_id else ""
                    m_copy["desactivado_por_nombre"] = str(usuario_nombre) if usuario_nombre else ""
                    m_copy["fecha_desactivacion"] = ahora_iso
                else:
                    m_copy["desactivado_por"] = ""
                    m_copy["desactivado_por_nombre"] = ""
                    m_copy["fecha_desactivacion"] = ""
                nuevos_metas.append(m_copy)

            coleccion.update(ids=ids, metadatas=nuevos_metas)

        self._sincronizar_db_estado(
            id_organizacion=id_organizacion,
            nombre_archivo=nombre_archivo,
            activo=activo,
            usuario_id=usuario_id,
        )

        estado_texto = "activado" if activo else "desactivado"
        return {
            "status": "success",
            "mensaje": f"Documento '{nombre_archivo}' {estado_texto} correctamente.",
            "nombre_archivo": nombre_archivo,
            "activo": activo,
            "chunks_afectados": len(ids),
            "desactivado_por": usuario_id if not activo else None,
            "desactivado_por_nombre": usuario_nombre if not activo else None,
            "fecha_desactivacion": ahora_iso if not activo else None,
        }

    def _sincronizar_db_estado(
        self,
        id_organizacion: str,
        nombre_archivo: str,
        activo: bool,
        usuario_id: Optional[str],
    ) -> None:
        try:
            import uuid
            from app.db.postgres import get_db
            from app.models.knowledge_document import DocumentoBaseConocimiento

            org_uuid = uuid.UUID(str(id_organizacion)) if str(id_organizacion).count("-") == 4 else None
            user_uuid = uuid.UUID(str(usuario_id)) if usuario_id and str(usuario_id).count("-") == 4 else None

            if not org_uuid:
                return

            with get_db() as db:
                doc_db = db.query(DocumentoBaseConocimiento).filter(
                    DocumentoBaseConocimiento.id_organizacion == org_uuid,
                    DocumentoBaseConocimiento.nombre_archivo == nombre_archivo,
                ).first()

                if doc_db:
                    doc_db.activo = activo
                    if not activo:
                        doc_db.desactivado_por = user_uuid
                        doc_db.fecha_desactivacion = datetime.now(timezone.utc)
                    else:
                        doc_db.desactivado_por = None
                        doc_db.fecha_desactivacion = None
                    db.commit()
        except Exception as e:
            logger.debug(f"Persistencia relacional no disponible para cambio de estado: {e}")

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
            return contenido_bytes.decode("utf-8", errors="replace")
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
        """Lista todos los documentos de la organización propietaria."""
        if not id_organizacion or not str(id_organizacion).strip():
            raise ValueError(
                "El parámetro 'id_organizacion' es obligatorio para listar documentos de la organización."
            )
        coleccion = self.collection_manager.get_or_create_org_collection(id_organizacion)
        resultados = coleccion.get(include=["metadatas"])
        metadatos = resultados.get("metadatas", [])

        documentos = {}
        for m in metadatos:
            if not m:
                continue
            nombre = m.get("nombre_archivo")
            if not nombre:
                continue

            if nombre not in documentos:
                activo_val = m.get("activo", True)
                esta_activo = activo_val not in (False, "N", "false", "FALSE", 0)

                documentos[nombre] = {
                    "id": nombre,
                    "nombre_archivo": nombre,
                    "id_organizacion": m.get("id_organizacion"),
                    "department_code": m.get("department_code") or "GENERAL",
                    "ticket_type": m.get("ticket_type") or "todas",
                    "tipo_documento": m.get("tipo_documento") or "NORMATIVA_INTERNA",
                    "descripcion": m.get("descripcion") or "",
                    "formato": m.get("formato") or "",
                    "hash_contenido": m.get("hash_contenido") or "",
                    "fecha_carga": m.get("fecha_carga") or m.get("fecha_cargue") or "",
                    "cargado_por": m.get("cargado_por") or "",
                    "cargado_por_nombre": m.get("cargado_por_nombre") or "",
                    "activo": esta_activo,
                    "desactivado_por": m.get("desactivado_por") or None,
                    "desactivado_por_nombre": m.get("desactivado_por_nombre") or None,
                    "fecha_desactivacion": m.get("fecha_desactivacion") or None,
                    "chunks": 1,
                }
            else:
                documentos[nombre]["chunks"] += 1

        # Enriquecer con PostgreSQL si está disponible
        try:
            import uuid
            from app.db.postgres import get_db
            from app.models.knowledge_document import DocumentoBaseConocimiento

            org_uuid = uuid.UUID(str(id_organizacion)) if str(id_organizacion).count("-") == 4 else None
            if org_uuid:
                with get_db() as db:
                    docs_db = db.query(DocumentoBaseConocimiento).filter(
                        DocumentoBaseConocimiento.id_organizacion == org_uuid
                    ).all()

                    for d in docs_db:
                        nombre = d.nombre_archivo
                        cargado_nombre = d.usuario_carga.full_name if d.usuario_carga else ""
                        desactivado_nombre = d.usuario_desactivacion.full_name if d.usuario_desactivacion else ""
                        fecha_desact = d.fecha_desactivacion.isoformat() if d.fecha_desactivacion else None

                        if nombre in documentos:
                            documentos[nombre]["activo"] = d.activo
                            documentos[nombre]["tipo_documento"] = d.tipo_documento or documentos[nombre]["tipo_documento"]
                            if d.cargado_por:
                                documentos[nombre]["cargado_por"] = str(d.cargado_por)
                            if cargado_nombre:
                                documentos[nombre]["cargado_por_nombre"] = cargado_nombre
                            if d.desactivado_por:
                                documentos[nombre]["desactivado_por"] = str(d.desactivado_por)
                            if desactivado_nombre:
                                documentos[nombre]["desactivado_por_nombre"] = desactivado_nombre
                            if fecha_desact:
                                documentos[nombre]["fecha_desactivacion"] = fecha_desact
                        else:
                            documentos[nombre] = {
                                "id": nombre,
                                "nombre_archivo": nombre,
                                "id_organizacion": str(d.id_organizacion),
                                "department_code": d.department_code or "GENERAL",
                                "ticket_type": d.ticket_type or "todas",
                                "tipo_documento": d.tipo_documento or "NORMATIVA_INTERNA",
                                "descripcion": d.descripcion or "",
                                "formato": d.formato or "",
                                "hash_contenido": d.hash_contenido or "",
                                "fecha_carga": d.uploaded_at.isoformat() if d.uploaded_at else "",
                                "cargado_por": str(d.cargado_por) if d.cargado_por else "",
                                "cargado_por_nombre": cargado_nombre,
                                "activo": d.activo,
                                "desactivado_por": str(d.desactivado_por) if d.desactivado_por else None,
                                "desactivado_por_nombre": desactivado_nombre,
                                "fecha_desactivacion": fecha_desact,
                                "chunks": d.chunks_generados or 0,
                            }
        except Exception as e:
            logger.debug(f"Consulta de base relacional no disponible para listar: {e}")

        return list(documentos.values())

    def eliminar_documento(self, id_organizacion: str, nombre_archivo: str) -> Dict[str, Any]:
        """Elimina físicamente los chunks de ChromaDB y el registro en la BD."""
        if not id_organizacion or not str(id_organizacion).strip():
            raise ValueError(
                "El parámetro 'id_organizacion' es obligatorio para eliminar documentos de la organización."
            )
        coleccion = self.collection_manager.get_or_create_org_collection(id_organizacion)

        resultados = coleccion.get(
            where={"nombre_archivo": nombre_archivo},
            include=["metadatas"]
        )

        ids_a_eliminar = resultados.get("ids", [])
        if ids_a_eliminar:
            coleccion.delete(ids=ids_a_eliminar)

        # Eliminar de PostgreSQL
        try:
            import uuid
            from app.db.postgres import get_db
            from app.models.knowledge_document import DocumentoBaseConocimiento

            org_uuid = uuid.UUID(str(id_organizacion)) if str(id_organizacion).count("-") == 4 else None
            if org_uuid:
                with get_db() as db:
                    doc_db = db.query(DocumentoBaseConocimiento).filter(
                        DocumentoBaseConocimiento.id_organizacion == org_uuid,
                        DocumentoBaseConocimiento.nombre_archivo == nombre_archivo,
                    ).first()
                    if doc_db:
                        db.delete(doc_db)
                        db.commit()
        except Exception as e:
            logger.debug(f"Error eliminando de PostgreSQL: {e}")

        if not ids_a_eliminar:
            return {
                "status": "error",
                "mensaje": f"No se encontró el documento {nombre_archivo} en la organización {id_organizacion}.",
                "chunks_eliminados": 0,
            }

        return {
            "status": "exito",
            "mensaje": f"Documento {nombre_archivo} eliminado correctamente.",
            "chunks_eliminados": len(ids_a_eliminar),
        }

    def obtener_estadisticas(self, id_organizacion: str) -> Dict[str, Any]:
        if not id_organizacion or not str(id_organizacion).strip():
            raise ValueError(
                "El parámetro 'id_organizacion' es obligatorio para obtener estadísticas de la organización."
            )
        coleccion = self.collection_manager.get_or_create_org_collection(id_organizacion)

        try:
            total_chunks = coleccion.count()
            documentos = self.listar_documentos(id_organizacion)

            formatos = {}
            tipos = {}
            activos_count = 0
            for doc in documentos:
                fmt = doc.get("formato", "desconocido")
                formatos[fmt] = formatos.get(fmt, 0) + 1
                tipo = doc.get("tipo_documento", "NORMATIVA_INTERNA")
                tipos[tipo] = tipos.get(tipo, 0) + 1
                if doc.get("activo", True):
                    activos_count += 1

            return {
                "id_organizacion": id_organizacion,
                "total_documentos": len(documentos),
                "documentos_activos": activos_count,
                "documentos_inactivos": len(documentos) - activos_count,
                "total_chunks": total_chunks,
                "distribucion_formatos": formatos,
                "distribucion_tipos": tipos,
            }
        except Exception as e:
            logger.error(f"Error obteniendo estadísticas para org {id_organizacion}: {e}")
            return {
                "id_organizacion": id_organizacion,
                "error": str(e),
            }
