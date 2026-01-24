"""
Embedding Interface - Defines what the domain needs from embedding services.
"""
from abc import ABC, abstractmethod
from typing import List
from src.domain.values.embedding import Embedding


class EmbeddingInterface(ABC):
    """
    Interface for embedding generation.

    This defines what the domain layer needs from embedding services,
    without depending on specific implementations (sentence-transformers, OpenAI, etc.)
    """

    @abstractmethod
    def embed_text(self, text: str) -> Embedding:
        """
        Generate embedding for single text.

        Args:
            text: Text to embed

        Returns:
            Embedding value object
        """
        pass

    @abstractmethod
    def embed_batch(self, texts: List[str]) -> List[Embedding]:
        """
        Generate embeddings for batch of texts.

        Args:
            texts: List of texts to embed

        Returns:
            List of Embedding value objects
        """
        pass

    @property
    @abstractmethod
    def dimension(self) -> int:
        """Get embedding dimension"""
        pass

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Get model name for this embedding provider"""
        pass
