"""
Document loader for various file formats (PDF, TXT, DOCX, CSV).
Handles document loading with proper error handling and validation.
"""
from pathlib import Path
from typing import List, Dict, Optional
import csv
from pypdf import PdfReader
import docx
from src.shared.logging.logger import get_logger

logger = get_logger(__name__)


class Document:
    """Represents a loaded document with metadata"""

    def __init__(
        self,
        content: str,
        metadata: Optional[Dict[str, any]] = None,
        source: Optional[str] = None
    ):
        self.content = content
        self.metadata = metadata or {}
        self.source = source or "unknown"

    def __repr__(self):
        return f"Document(source={self.source}, length={len(self.content)}, metadata={self.metadata})"


class DocumentLoader:
    """Loads documents from various file formats"""

    SUPPORTED_FORMATS = {".pdf", ".txt", ".docx", ".csv"}

    @classmethod
    def load_file(cls, file_path: Path) -> Document:
        """
        Load a single file and return a Document object.

        Args:
            file_path: Path to the file to load

        Returns:
            Document object containing the file content and metadata

        Raises:
            ValueError: If file format is not supported
            FileNotFoundError: If file does not exist
        """
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        suffix = file_path.suffix.lower()
        if suffix not in cls.SUPPORTED_FORMATS:
            raise ValueError(
                f"Unsupported file format: {suffix}. "
                f"Supported formats: {cls.SUPPORTED_FORMATS}"
            )

        logger.info(f"Loading document: {file_path}")

        try:
            if suffix == ".pdf":
                content = cls._load_pdf(file_path)
            elif suffix == ".txt":
                content = cls._load_txt(file_path)
            elif suffix == ".docx":
                content = cls._load_docx(file_path)
            elif suffix == ".csv":
                content = cls._load_csv(file_path)
            else:
                raise ValueError(f"Unsupported format: {suffix}")

            metadata = {
                "filename": file_path.name,
                "file_type": suffix,
                "file_size": file_path.stat().st_size,
            }

            logger.info(
                f"Successfully loaded {file_path.name}: "
                f"{len(content)} characters"
            )

            return Document(
                content=content,
                metadata=metadata,
                source=str(file_path)
            )

        except Exception as e:
            logger.error(f"Error loading {file_path}: {e}")
            raise

    @staticmethod
    def _load_pdf(file_path: Path) -> str:
        """Load PDF file and extract text"""
        try:
            reader = PdfReader(str(file_path))
            text_parts = []

            for page_num, page in enumerate(reader.pages, 1):
                text = page.extract_text()
                if text:
                    text_parts.append(text)

            content = "\n\n".join(text_parts)

            if not content.strip():
                logger.warning(f"PDF appears to be empty or text could not be extracted: {file_path}")

            return content

        except Exception as e:
            logger.error(f"Error reading PDF {file_path}: {e}")
            raise ValueError(f"Failed to read PDF: {e}")

    @staticmethod
    def _load_txt(file_path: Path) -> str:
        """Load text file"""
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                return f.read()
        except UnicodeDecodeError:
            # Try alternative encoding
            with open(file_path, "r", encoding="latin-1") as f:
                return f.read()

    @staticmethod
    def _load_docx(file_path: Path) -> str:
        """Load DOCX file and extract text"""
        try:
            doc = docx.Document(str(file_path))
            text_parts = [paragraph.text for paragraph in doc.paragraphs]
            return "\n\n".join(text_parts)
        except Exception as e:
            logger.error(f"Error reading DOCX {file_path}: {e}")
            raise ValueError(f"Failed to read DOCX: {e}")

    @staticmethod
    def _load_csv(file_path: Path) -> str:
        """Load CSV file and convert to text format"""
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                rows = list(reader)

                if not rows:
                    return ""

                # Format as readable text
                text_parts = []
                headers = rows[0].keys()

                # Add header information
                text_parts.append(f"CSV File: {file_path.name}")
                text_parts.append(f"Columns: {', '.join(headers)}")
                text_parts.append(f"Total Rows: {len(rows)}\n")

                # Convert each row to text
                for idx, row in enumerate(rows, 1):
                    row_text = f"Row {idx}:"
                    for key, value in row.items():
                        if value:  # Only include non-empty values
                            row_text += f"\n  {key}: {value}"
                    text_parts.append(row_text)

                return "\n\n".join(text_parts)

        except Exception as e:
            logger.error(f"Error reading CSV {file_path}: {e}")
            raise ValueError(f"Failed to read CSV: {e}")

    @classmethod
    def load_directory(
        cls,
        directory_path: Path,
        recursive: bool = True
    ) -> List[Document]:
        """
        Load all supported documents from a directory.

        Args:
            directory_path: Path to directory containing documents
            recursive: Whether to search subdirectories

        Returns:
            List of Document objects
        """
        if not directory_path.exists():
            raise FileNotFoundError(f"Directory not found: {directory_path}")

        if not directory_path.is_dir():
            raise ValueError(f"Not a directory: {directory_path}")

        logger.info(f"Loading documents from: {directory_path}")

        documents = []
        pattern = "**/*" if recursive else "*"

        for file_path in directory_path.glob(pattern):
            if file_path.is_file() and file_path.suffix.lower() in cls.SUPPORTED_FORMATS:
                try:
                    doc = cls.load_file(file_path)
                    documents.append(doc)
                except Exception as e:
                    logger.error(f"Skipping {file_path}: {e}")
                    continue

        logger.info(f"Loaded {len(documents)} documents from {directory_path}")
        return documents
