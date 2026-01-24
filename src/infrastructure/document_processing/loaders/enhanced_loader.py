"""
Enhanced document loader with multi-modal support.
Extracts images from PDFs along with their surrounding context.
"""
import io
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
import base64

from pypdf import PdfReader
from PIL import Image
from docx import Document as DocxDocument

from src.infrastructure.document_processing.loaders.loader import DocumentLoader, Document
from src.shared.logging.logger import get_logger

logger = get_logger(__name__)


@dataclass
class ImageContext:
    """Container for image with its surrounding context"""
    image_data: bytes  # Raw image bytes
    image_format: str  # PNG, JPEG, etc.
    page_number: int
    context_before: str  # Text before the image
    context_after: str  # Text after the image
    caption: Optional[str] = None  # Extracted caption if available


class EnhancedDocumentLoader(DocumentLoader):
    """
    Enhanced document loader that extracts images and their context from PDFs.

    Features:
    - Extract embedded images from PDFs
    - Capture surrounding text context
    - Identify and extract figure captions
    - Support for multi-modal RAG pipelines
    """

    def __init__(self, extract_images: bool = True, image_context_window: int = 500):
        """
        Initialize enhanced loader.

        Args:
            extract_images: Whether to extract images from PDFs
            image_context_window: Number of characters before/after image to capture as context
        """
        super().__init__()
        self.extract_images = extract_images
        self.image_context_window = image_context_window

    def load_pdf_with_images(self, file_path: Path) -> Tuple[Document, List[ImageContext]]:
        """
        Load PDF and extract both text and images with context.

        Returns:
            Tuple of (Document with text, List of ImageContexts)
        """
        try:
            reader = PdfReader(file_path)

            # Extract text content
            text_content = []
            images = []

            for page_num, page in enumerate(reader.pages, start=1):
                page_text = page.extract_text() or ""
                text_content.append(page_text)

                # Extract images if enabled
                if self.extract_images and hasattr(page, 'images'):
                    try:
                        for img_index, image in enumerate(page.images):
                            # Get image data
                            image_bytes = image.data
                            image_name = image.name

                            # Determine format
                            try:
                                img = Image.open(io.BytesIO(image_bytes))
                                img_format = img.format or 'PNG'
                            except Exception as e:
                                logger.warning(f"Could not process image {image_name}: {e}")
                                continue

                            # Extract context around the image
                            # Use page text as context
                            context_before, context_after = self._extract_image_context(
                                page_text, img_index, page_num
                            )

                            # Try to find caption
                            caption = self._extract_caption(context_after)

                            image_context = ImageContext(
                                image_data=image_bytes,
                                image_format=img_format,
                                page_number=page_num,
                                context_before=context_before,
                                context_after=context_after,
                                caption=caption
                            )
                            images.append(image_context)

                            logger.debug(f"Extracted image from page {page_num}: {image_name}")

                    except Exception as e:
                        logger.warning(f"Error extracting images from page {page_num}: {e}")

            # Create document with metadata about images
            full_text = "\n\n".join(text_content)
            metadata = {
                "filename": file_path.name,
                "file_type": "pdf",
                "pages": len(reader.pages),
                "num_images": len(images),
                "has_images": len(images) > 0
            }

            document = Document(content=full_text, metadata=metadata)
            logger.info(f"Loaded PDF {file_path.name}: {len(reader.pages)} pages, {len(images)} images")

            return document, images

        except Exception as e:
            logger.error(f"Error loading PDF {file_path}: {e}")
            raise

    def _extract_image_context(
        self,
        page_text: str,
        image_index: int,
        page_num: int
    ) -> Tuple[str, str]:
        """
        Extract text context before and after an image on a page.

        Since we can't determine exact image position, we split the page
        text and use heuristics to find relevant context.
        """
        # Split by common separators
        paragraphs = page_text.split('\n\n')

        # For simplicity, take text around the middle of the page
        # In production, you'd use more sophisticated position detection
        mid_point = len(page_text) // 2

        start = max(0, mid_point - self.image_context_window)
        end = min(len(page_text), mid_point + self.image_context_window)

        context_before = page_text[start:mid_point].strip()
        context_after = page_text[mid_point:end].strip()

        return context_before, context_after

    def _extract_caption(self, context_after: str) -> Optional[str]:
        """
        Attempt to extract figure caption from text following an image.

        Looks for common caption patterns like:
        - "Figure X: ..."
        - "Fig. X. ..."
        - "Image X - ..."
        """
        if not context_after:
            return None

        # Common caption patterns
        patterns = [
            "Figure",
            "Fig.",
            "Image",
            "Diagram",
            "Chart",
            "Graph",
            "Table"
        ]

        lines = context_after.split('\n')
        for line in lines[:3]:  # Check first 3 lines
            line = line.strip()
            if any(line.startswith(pattern) for pattern in patterns):
                # Extract up to first sentence or 150 chars
                caption = line.split('.')[0] if '.' in line else line
                return caption[:150] if len(caption) > 150 else caption

        return None

    def load_document_enhanced(self, file_path: Path) -> Dict[str, Any]:
        """
        Load document with enhanced multi-modal support.

        Returns dict with:
        - document: Document object
        - images: List of ImageContext objects (empty for non-PDF)
        """
        suffix = file_path.suffix.lower()

        if suffix == '.pdf' and self.extract_images:
            document, images = self.load_pdf_with_images(file_path)
            return {"document": document, "images": images}
        else:
            # Fall back to standard loading
            document = self.load_document(file_path)
            return {"document": document, "images": []}

    def load_directory_enhanced(
        self,
        directory_path: Path,
        recursive: bool = False
    ) -> Dict[str, Any]:
        """
        Load all documents from directory with enhanced support.

        Returns dict with:
        - documents: List of Document objects
        - images: Dict mapping document filename to list of ImageContext objects
        """
        all_documents = []
        all_images = {}

        documents = self.load_directory(directory_path, recursive)

        # Reload PDFs with image extraction
        for doc in documents:
            filename = doc.metadata.get("filename", "")
            if filename.endswith('.pdf') and self.extract_images:
                # Find the file path
                file_path = self._find_file(directory_path, filename, recursive)
                if file_path:
                    try:
                        result = self.load_document_enhanced(file_path)
                        all_documents.append(result["document"])
                        if result["images"]:
                            all_images[filename] = result["images"]
                    except Exception as e:
                        logger.error(f"Error loading {filename} with images: {e}")
                        all_documents.append(doc)
            else:
                all_documents.append(doc)

        return {
            "documents": all_documents,
            "images": all_images
        }

    def _find_file(self, directory: Path, filename: str, recursive: bool) -> Optional[Path]:
        """Find a file in directory"""
        pattern = "**/*" if recursive else "*"
        for file_path in directory.glob(pattern):
            if file_path.name == filename:
                return file_path
        return None


# Helper function to encode image for storage/transmission
def encode_image_base64(image_data: bytes) -> str:
    """Encode image bytes to base64 string"""
    return base64.b64encode(image_data).decode('utf-8')


def decode_image_base64(base64_str: str) -> bytes:
    """Decode base64 string to image bytes"""
    return base64.b64decode(base64_str)
