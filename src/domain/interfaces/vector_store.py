"""
Vector Store Interface - Defines what the domain needs from vector storage.
"""
from abc import ABC, abstractmethod
from typing import List, Optional
from src.domain.entities.document import Document
from src.domain.values.embedding import Embedding
from src.domain.values.chunk import Chunk


class VectorStoreInterface(ABC):
    """
    Interface (interface) for vector storage and similarity search.

    This defines what the domain layer needs from vector stores,
    without depending on specific implementations (FAISS, Pinecone, Weaviate, etc.)
    """

    @abstractmethod
    def add_documents(self, chunks: List[Chunk], embeddings: List[Embedding]):
        """
        Add documents with their embeddings to the store.

        Args:
            chunks: List of document chunks
            embeddings: List of embeddings corresponding to chunks
        """
        pass

    @abstractmethod
    def search(
        self,
        query_embedding: Embedding,
        top_k: int = 5,
        similarity_threshold: Optional[float] = None
    ) -> List[tuple[Chunk, float]]:
        """
        Search for similar documents.

        Args:
            query_embedding: Query embedding
            top_k: Number of results to return
            similarity_threshold: Minimum similarity score

        Returns:
            List of (Chunk, similarity_score) tuples
        """
        pass

    @abstractmethod
    def save(self, path: str):
        """Save store to disk"""
        pass

    @abstractmethod
    def load(self, path: str):
        """Load store from disk"""
        pass

    @abstractmethod
    def clear(self):
        """Clear all documents from store"""
        pass

    @property
    @abstractmethod
    def size(self) -> int:
        """Get number of documents in store"""
        pass
