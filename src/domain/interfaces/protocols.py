"""
Domain protocols (interfaces) for plugin architecture.

These abstract base classes define contracts for pluggable components,
making it easy to add new implementations (providers, stores, etc.)
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
import numpy as np


class EmbeddingProvider(ABC):
    """Abstract interface for embedding providers"""

    @abstractmethod
    def embed_text(self, text: str) -> np.ndarray:
        """Generate embedding for single text"""
        pass

    @abstractmethod
    def embed_batch(self, texts: List[str]) -> np.ndarray:
        """Generate embeddings for batch of texts"""
        pass

    @property
    @abstractmethod
    def dimension(self) -> int:
        """Get embedding dimension"""
        pass


class VectorStore(ABC):
    """Abstract interface for vector stores"""

    @abstractmethod
    def add_documents(self, embeddings: np.ndarray, metadata: List[Dict[str, Any]]):
        """Add documents to store"""
        pass

    @abstractmethod
    def search(
        self,
        query_embedding: np.ndarray,
        top_k: int = 5,
        similarity_threshold: Optional[float] = None
    ) -> List[Dict[str, Any]]:
        """Search for similar documents"""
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
        """Clear all documents"""
        pass

    @property
    @abstractmethod
    def size(self) -> int:
        """Get number of documents"""
        pass


class LLMProvider(ABC):
    """Abstract interface for LLM providers"""

    @abstractmethod
    def generate(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 2048,
        **kwargs
    ) -> str:
        """Generate text completion"""
        pass

    @abstractmethod
    def stream(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 2048,
        **kwargs
    ):
        """Stream text completion"""
        pass


class CacheBackend(ABC):
    """Abstract interface for cache backends"""

    @abstractmethod
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        pass

    @abstractmethod
    def set(self, key: str, value: Any, ttl: int = 3600):
        """Set value in cache"""
        pass

    @abstractmethod
    def delete(self, key: str):
        """Delete key from cache"""
        pass

    @abstractmethod
    def clear(self):
        """Clear entire cache"""
        pass

    @abstractmethod
    def exists(self, key: str) -> bool:
        """Check if key exists"""
        pass


class DocumentLoader(ABC):
    """Abstract interface for document loaders"""

    @abstractmethod
    def load(self, file_path: str) -> Dict[str, Any]:
        """Load document from file"""
        pass

    @abstractmethod
    def supports(self, file_path: str) -> bool:
        """Check if loader supports this file type"""
        pass
