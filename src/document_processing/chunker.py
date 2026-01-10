"""
Document chunking with advanced strategies.
Uses LangChain's RecursiveCharacterTextSplitter for intelligent chunking.
"""
from typing import List, Dict, Optional
from langchain.text_splitters import RecursiveCharacterTextSplitter
import tiktoken
from src.utils.logger import get_logger
from src.config.settings import settings
from src.document_processing.loader import Document

logger = get_logger(__name__)


class DocumentChunk:
    """Represents a chunk of a document"""

    def __init__(
        self,
        content: str,
        metadata: Dict[str, any],
        chunk_id: Optional[str] = None
    ):
        self.content = content
        self.metadata = metadata
        self.chunk_id = chunk_id or f"{metadata.get('source', 'unknown')}_{id(self)}"

    def __repr__(self):
        return f"DocumentChunk(source={self.metadata.get('source')}, length={len(self.content)})"


class DocumentChunker:
    """
    Intelligent document chunking using RecursiveCharacterTextSplitter.

    Design Decisions:
    - Chunk Size: 512 characters provides good context while staying within embedding limits
    - Overlap: 50 characters (10%) ensures context continuity across chunks
    - Separators: Prioritizes semantic boundaries (paragraphs, sentences, words)
    """

    def __init__(
        self,
        chunk_size: int = 512,
        chunk_overlap: int = 50,
    ):
        """
        Initialize the document chunker.

        Args:
            chunk_size: Target size for each chunk in characters
            chunk_overlap: Number of characters to overlap between chunks
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.logger = get_logger(__name__)

    def chunk_document(self, document: Document) -> List[Dict[str, any]]:
        """
        Chunk a document into smaller segments with overlap.

        Args:
            document: Document object to chunk

        Returns:
            List of dictionaries containing chunk text and metadata
        """
        from langchain_text_splitters import RecursiveCharacterTextSplitter

        # Use RecursiveCharacterTextSplitter for better semantic chunking
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", ". ", " ", ""],
        )

        chunks = text_splitter.split_text(document.content)

        logger.info(
            f"Split document '{document.metadata.get('filename', 'unknown')}' "
            f"into {len(chunks)} chunks"
        )

        # Create chunk documents with metadata
        chunked_docs = []
        for idx, chunk in enumerate(chunks):
            chunk_metadata = {
                **document.metadata,
                "chunk_id": idx,
                "total_chunks": len(chunks),
                "chunk_size": len(chunk)
            }

            chunked_doc = Document(
                content=chunk,
                metadata=chunk_metadata,
                source=document.source
            )
            chunked_docs.append(chunked_doc)

        return chunked_docs


class TokenCounter:
    """Utility for counting tokens in text"""

    def __init__(self, model_name: str = "cl100k_base"):
        """
        Initialize token counter.

        Args:
            model_name: Tiktoken model name for tokenization
        """
        try:
            import tiktoken
            self.encoding = tiktoken.get_encoding("cl100k_base")
        except Exception as e:
            logger.warning(f"Could not load tiktoken encoder: {e}. Using character-based approximation.")
            self.encoding = None

    def count_tokens(self, text: str) -> int:
        """Count tokens in text"""
        if hasattr(self, '_tokenizer'):
            return len(self.encoding.encode(text))
        # Fallback: rough estimate
        return len(text) // 4
