"""
Document parsing service using alternative libraries.
Note: Docling is not yet compatible with Python 3.13.
This implementation uses PyPDF2 and python-magic as alternatives.
"""
import os
import json
import logging
from pathlib import Path
import PyPDF2
import docx
import magic
from typing import Dict, List, Any

logger = logging.getLogger(__name__)


class DoclingParser:
    """
    Document parser for various file formats.
    Extracts text and structure from documents.
    """

    def __init__(self):
        self.supported_formats = {
            'application/pdf': self.parse_pdf,
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document': self.parse_docx,
            'text/plain': self.parse_txt
        }

    def parse_document(self, file_path: str) -> Dict[str, Any]:
        """
        Parse document and extract text and structure.

        Args:
            file_path: Path to the document file

        Returns:
            Dictionary containing:
            - raw_text: Plain text content
            - formatted_content: Structured representation
            - metadata: Document properties
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")

        # Detect file type
        mime = magic.Magic(mime=True)
        mime_type = mime.from_file(file_path)

        if mime_type not in self.supported_formats:
            raise ValueError(f"Unsupported file format: {mime_type}")

        # Parse based on file type
        parser_func = self.supported_formats[mime_type]
        return parser_func(file_path)

    def parse_pdf(self, file_path: str) -> Dict[str, Any]:
        """Parse PDF document."""
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)

                # Extract metadata
                metadata = {
                    'num_pages': len(pdf_reader.pages),
                    'title': pdf_reader.metadata.title if pdf_reader.metadata else None,
                    'author': pdf_reader.metadata.author if pdf_reader.metadata else None,
                }

                # Extract text from all pages
                raw_text = ""
                formatted_content = {
                    'type': 'document',
                    'pages': []
                }

                for page_num, page in enumerate(pdf_reader.pages):
                    page_text = page.extract_text()
                    raw_text += page_text + "\n\n"

                    formatted_content['pages'].append({
                        'page_number': page_num + 1,
                        'content': self._extract_structure(page_text)
                    })

                return {
                    'raw_text': raw_text.strip(),
                    'formatted_content': formatted_content,
                    'metadata': metadata
                }

        except Exception as e:
            logger.error(f"Error parsing PDF: {e}")
            raise

    def parse_docx(self, file_path: str) -> Dict[str, Any]:
        """Parse DOCX document."""
        try:
            doc = docx.Document(file_path)

            raw_text = ""
            formatted_content = {
                'type': 'document',
                'sections': []
            }

            current_section = None

            for para in doc.paragraphs:
                text = para.text.strip()
                if not text:
                    continue

                raw_text += text + "\n\n"

                # Detect headings based on style
                if para.style.name.startswith('Heading'):
                    level = int(para.style.name[-1]) if para.style.name[-1].isdigit() else 1
                    current_section = {
                        'type': 'heading',
                        'level': level,
                        'text': text,
                        'content': []
                    }
                    formatted_content['sections'].append(current_section)
                else:
                    paragraph_data = {
                        'type': 'paragraph',
                        'text': text
                    }

                    if current_section:
                        current_section['content'].append(paragraph_data)
                    else:
                        formatted_content['sections'].append(paragraph_data)

            # Extract tables
            for table in doc.tables:
                table_data = {
                    'type': 'table',
                    'rows': []
                }

                for row in table.rows:
                    row_data = []
                    for cell in row.cells:
                        row_data.append(cell.text.strip())
                    table_data['rows'].append(row_data)

                formatted_content['sections'].append(table_data)

            return {
                'raw_text': raw_text.strip(),
                'formatted_content': formatted_content,
                'metadata': {
                    'paragraphs': len(doc.paragraphs),
                    'tables': len(doc.tables)
                }
            }

        except Exception as e:
            logger.error(f"Error parsing DOCX: {e}")
            raise

    def parse_txt(self, file_path: str) -> Dict[str, Any]:
        """Parse plain text document."""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                raw_text = file.read()

            formatted_content = {
                'type': 'document',
                'sections': self._extract_structure(raw_text)
            }

            return {
                'raw_text': raw_text,
                'formatted_content': formatted_content,
                'metadata': {
                    'size': len(raw_text),
                    'lines': raw_text.count('\n') + 1
                }
            }

        except Exception as e:
            logger.error(f"Error parsing TXT: {e}")
            raise

    def _extract_structure(self, text: str) -> List[Dict[str, Any]]:
        """Extract basic structure from plain text."""
        sections = []
        paragraphs = text.split('\n\n')

        for para in paragraphs:
            para = para.strip()
            if not para:
                continue

            # Simple heuristic for headings (all caps or ends with colon)
            if para.isupper() or para.endswith(':'):
                sections.append({
                    'type': 'heading',
                    'text': para
                })
            else:
                sections.append({
                    'type': 'paragraph',
                    'text': para
                })

        return sections

    def chunk_text(self, text: str, chunk_size: int = 500, overlap: int = 50) -> List[Dict[str, Any]]:
        """
        Split text into overlapping chunks for embedding.

        Args:
            text: Text to chunk
            chunk_size: Maximum size of each chunk in characters
            overlap: Number of characters to overlap between chunks

        Returns:
            List of chunk dictionaries with text and metadata
        """
        if not text:
            return []

        chunks = []
        start = 0
        text_length = len(text)

        while start < text_length:
            end = start + chunk_size

            # Try to break at sentence boundary
            if end < text_length:
                # Look for sentence ending punctuation
                for punct in ['. ', '.\n', '! ', '!\n', '? ', '?\n']:
                    last_punct = text.rfind(punct, start, end)
                    if last_punct != -1:
                        end = last_punct + 1
                        break

            chunk_text = text[start:end].strip()

            if chunk_text:
                chunks.append({
                    'text': chunk_text,
                    'start': start,
                    'end': end,
                    'index': len(chunks)
                })

            start = max(start + 1, end - overlap)

        return chunks

    def extract_metadata(self, file_path: str) -> Dict[str, Any]:
        """Extract file metadata."""
        path = Path(file_path)

        return {
            'filename': path.name,
            'size': path.stat().st_size,
            'modified': path.stat().st_mtime,
            'extension': path.suffix
        }