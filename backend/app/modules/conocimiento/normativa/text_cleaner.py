import re
import logging
from typing import List

from llama_index.core import Document

logger = logging.getLogger(__name__)


class TextCleaner:

    DIARIO_OFICIAL_PATTERN = re.compile(
        r"DIARIO\s+OFICIAL\s+No\.\s*[\d.]+\s+de\s+\d+\s+de\s+\w+\s+de\s+\d{4}",
        re.IGNORECASE,
    )

    # Numeración de página ("Página 1 de 45", "Pág. 12", "- 3 -")
    PAGE_NUMBER_PATTERNS = [
        re.compile(r"[Pp]ágina\s+\d+\s+de\s+\d+"),
        re.compile(r"[Pp]ág\.?\s*\d+"),
        re.compile(r"^\s*-\s*\d+\s*-\s*$", re.MULTILINE),
    ]

    # Múltiples espacios en blanco consecutivos
    MULTIPLE_SPACES = re.compile(r"[ \t]+")

    # Múltiples saltos de línea consecutivos (más de 2)
    MULTIPLE_NEWLINES = re.compile(r"\n{3,}")

    # Caracteres de control y no imprimibles (excepto newline y tab)
    CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]")

    # Encabezados/pies de página repetidos de documentos oficiales
    HEADER_FOOTER_PATTERNS = [
        re.compile(r"REPÚBLICA\s+DE\s+COLOMBIA", re.IGNORECASE),
        re.compile(
            r"SUPERINTENDENCIA\s+DE\s+INDUSTRIA\s+Y\s+COMERCIO",
            re.IGNORECASE,
        ),
        re.compile(r"CONGRESO\s+DE\s+(LA\s+)?REPÚBLICA", re.IGNORECASE),
    ]

    def clean(self, text: str) -> str:

        if not text or not text.strip():
            return ""

        result = text

        result = self.CONTROL_CHARS.sub("", result)

        result = self.DIARIO_OFICIAL_PATTERN.sub("", result)

        for pattern in self.PAGE_NUMBER_PATTERNS:
            result = pattern.sub("", result)

        lines = result.split("\n")
        cleaned_lines = []
        for line in lines:
            stripped = line.strip()
            is_header_footer = False
            for pattern in self.HEADER_FOOTER_PATTERNS:
                # Solo eliminar si la línea COMPLETA es un encabezado
                if pattern.fullmatch(stripped):
                    is_header_footer = True
                    break
            if not is_header_footer:
                cleaned_lines.append(line)
        result = "\n".join(cleaned_lines)

        result = self.MULTIPLE_SPACES.sub(" ", result)

        result = self.MULTIPLE_NEWLINES.sub("\n\n", result)

        lines = result.split("\n")
        result = "\n".join(line.strip() for line in lines)

        result = result.strip()

        return result

    def clean_documents(self, documents: List[Document]) -> List[Document]:

        cleaned_docs = []

        for doc in documents:
            original_length = len(doc.text)
            cleaned_text = self.clean(doc.text)
            cleaned_length = len(cleaned_text)

            # Crear nuevo Document con texto limpio y mismos metadatos
            cleaned_doc = Document(
                text=cleaned_text,
                metadata=doc.metadata.copy(),
                id_=doc.id_,
            )
            cleaned_docs.append(cleaned_doc)

            reduction = (
                ((original_length - cleaned_length) / original_length * 100)
                if original_length > 0
                else 0
            )
            logger.info(
                f"Limpieza de '{doc.metadata.get('source_file', 'desconocido')}': "
                f"{original_length} → {cleaned_length} caracteres "
                f"(reducción: {reduction:.1f}%)"
            )

        return cleaned_docs
