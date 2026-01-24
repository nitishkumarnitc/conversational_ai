"""
Embedding value object (immutable).
"""
from dataclasses import dataclass
from typing import List
import numpy as np


@dataclass(frozen=True)
class Embedding:
    """
    Immutable embedding value object.

    Represents a vector embedding with its dimension.
    """
    vector: tuple  # Tuple for immutability
    dimension: int

    def __post_init__(self):
        """Validate embedding after initialization"""
        if len(self.vector) != self.dimension:
            raise ValueError(f"Vector length {len(self.vector)} doesn't match dimension {self.dimension}")

        # Common embedding dimensions, but allow any positive integer
        if self.dimension < 1:
            raise ValueError(f"Embedding dimension must be positive: {self.dimension}")

    @classmethod
    def from_array(cls, array: np.ndarray) -> "Embedding":
        """Create embedding from numpy array"""
        if array.ndim != 1:
            raise ValueError("Embedding must be 1-dimensional")
        return cls(vector=tuple(array.tolist()), dimension=len(array))

    @classmethod
    def from_list(cls, values: List[float]) -> "Embedding":
        """Create embedding from list"""
        return cls(vector=tuple(values), dimension=len(values))

    def to_array(self) -> np.ndarray:
        """Convert to numpy array"""
        return np.array(self.vector, dtype=np.float32)

    def cosine_similarity(self, other: "Embedding") -> float:
        """Compute cosine similarity with another embedding"""
        if self.dimension != other.dimension:
            raise ValueError("Cannot compare embeddings of different dimensions")

        a = self.to_array()
        b = other.to_array()

        dot_product = np.dot(a, b)
        norm_a = np.linalg.norm(a)
        norm_b = np.linalg.norm(b)

        if norm_a == 0 or norm_b == 0:
            return 0.0

        return float(dot_product / (norm_a * norm_b))

    def __repr__(self) -> str:
        return f"Embedding(dimension={self.dimension})"
