"""
Enhanced PDF loader with multi-modal support.
Extracts text, images, tables, and maintains document structure.
"""
from typing import List, Dict, Any, Optional
from pathlib import Path
import base64
from io import BytesIO

try:
    from pdf2image import convert_from_path
    PDF2IMAGE_AVAILABLE = True
except ImportError:
    PDF2IMAGE_AVAILABLE = False

try:
    import pytesseract
    from PIL import Image
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False

from pypdf import PdfReader
from src.api.models import Document
from src.utils.logger import get_logger

logger = get_logger(__name__)


class EnhancedPDFLoader:
    """
    Enhanced PDF loader supporting:
    - Text extraction
    - Image extraction and OCR
    - Table detection
    - Structural metadata (headers, sections)
    """

    def __init__(self, extract_images: bool = True, perform_ocr: bool = True):
        self.extract_images = extract_images and PDF2IMAGE_AVAILABLE
        self.perform_ocr = perform_ocr and OCR_AVAILABLE

        if extract_images and not PDF2IMAGE_AVAILABLE:
            logger.warning("pdf2image not available. Image extraction disabled.")
        if perform_ocr and not OCR_AVAILABLE:
            logger.warning("pytesseract not available. OCR disabled.")

    def load(self, file_path: Path) -> List[Document]:
        """Load PDF with enhanced extraction capabilities"""
        try:
            documents = []
            pdf_reader = PdfReader(str(file_path))

            for page_num, page in enumerate(pdf_reader.pages, 1):
                # Extract text
                text = page.extract_text()

                # Create base document
                doc_metadata = {
                    "source": str(file_path),
                    "page": page_num,
                    "total_pages": len(pdf_reader.pages),
                    "file_type": "pdf"
                }

                # Extract images if enabled
                images = []
                if self.extract_images:
                    images = self._extract_images_from_page(page, page_num)
                    if images:
                        doc_metadata["num_images"] = len(images)
                        doc_metadata["has_images"] = True

                # Detect structure (headers, lists, etc.)
                structure = self._detect_structure(text)
                doc_metadata.update(structure)

                # Create document with text
                if text.strip():
                    doc = Document(
                        content=text,
                        metadata=doc_metadata
                    )
                    documents.append(doc)

                # Create separate documents for images with OCR
                if self.perform_ocr and images:
                    for idx, img_data in enumerate(images):
                        ocr_text = self._perform_ocr(img_data)
                        if ocr_text.strip():
                            img_doc = Document(
                                content=f"[IMAGE {idx + 1}] {ocr_text}",
                                metadata={
                                    **doc_metadata,
                                    "content_type": "image",
                                    "image_index": idx + 1,
                                    "image_data": img_data  # Base64 encoded
                                }
                            )
                            documents.append(img_doc)

            logger.info(f"Extracted {len(documents)} document chunks from {file_path} ({len(pdf_reader.pages)} pages)")
            return documents

        except Exception as e:
            logger.error(f"Error loading PDF {file_path}: {e}")
            return []

    def _extract_images_from_page(self, page, page_num: int) -> List[str]:
        """Extract images from a PDF page"""
        images = []
        try:
            if '/XObject' in page['/Resources']:
                xObject = page['/Resources']['/XObject'].get_object()

                for obj in xObject:
                    if xObject[obj]['/Subtype'] == '/Image':
                        try:
                            # Extract image data
                            size = (xObject[obj]['/Width'], xObject[obj]['/Height'])
                            data = xObject[obj].get_data()

                            # Convert to PIL Image
                            img = Image.frombytes('RGB', size, data)

                            # Convert to base64 for storage
                            buffered = BytesIO()
                            img.save(buffered, format="PNG")
                            img_str = base64.b64encode(buffered.getvalue()).decode()
                            images.append(img_str)

                        except Exception as e:
                            logger.debug(f"Could not extract image from page {page_num}: {e}")
                            continue

        except Exception as e:
            logger.debug(f"Error accessing images on page {page_num}: {e}")

        return images

    def _perform_ocr(self, image_data: str) -> str:
        """Perform OCR on base64 encoded image"""
        if not OCR_AVAILABLE:
            return ""

        try:
            # Decode base64 image
            img_bytes = base64.b64decode(image_data)
            img = Image.open(BytesIO(img_bytes))

            # Perform OCR
            text = pytesseract.image_to_string(img)
            return text.strip()

        except Exception as e:
            logger.debug(f"OCR failed: {e}")
            return ""

    def _detect_structure(self, text: str) -> Dict[str, Any]:
        """Detect document structure (headers, lists, etc.)"""
        structure = {}

        lines = text.split('\n')

        # Detect headers (lines that are short and followed by content)
        potential_headers = []
        for i, line in enumerate(lines):
            stripped = line.strip()
            if stripped and len(stripped) < 100 and i < len(lines) - 1:
                # Check if it looks like a header
                if stripped.isupper() or stripped.endswith(':'):
                    potential_headers.append(stripped)

        if potential_headers:
            structure['headers'] = potential_headers[:3]  # Keep top 3

        # Detect lists
        list_markers = ['•', '-', '*', '1.', '2.', '3.']
        has_list = any(any(line.strip().startswith(marker) for marker in list_markers) for line in lines)
        structure['has_list'] = has_list

        # Detect tables (rough heuristic)
        has_table = any('|' in line or '\t\t' in line for line in lines)
        structure['has_table'] = has_table

        return structure
