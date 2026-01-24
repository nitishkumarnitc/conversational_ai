"""
Embedding service using sentence-transformers.

Design Decisions:
- Model: all-MiniLM-L6-v2
  * Dimensions: 384 (compact, fast)
  * Performance: Good balance of quality and speed
  * Domain: General purpose, works well for technical content
  * Cost: Free, runs locally
  * Latency: ~30ms per batch on CPU
"""
from typing import List, Optional
import numpy as np
from sentence_transformers import SentenceTransformer
from src.shared.logging.logger import get_logger
from src.shared.config.settings import settings

logger = get_logger(__name__)


class EmbeddingService:
    """Service for generating embeddings from text"""

    def __init__(
        self,
        model_name: Optional[str] = None,
        device: str = "cpu"
    ):
        """
        Initialize the embedding service.

        Args:
            model_name: Name of the sentence-transformers model
            device: Device to run the model on ('cpu' or 'cuda')
        """
        self.model_name = model_name or settings.embedding.model_name
        self.device = device
        self._model = None

        logger.info(f"Initializing EmbeddingService with model: {self.model_name}")

    @property
    def model(self) -> SentenceTransformer:
        """Lazy load the embedding model"""
        if self._model is None:
            logger.info(f"Loading embedding model: {self.model_name}")
            self._model = SentenceTransformer(self.model_name, device=self.device)
            logger.info(f"Model loaded successfully. Embedding dimension: {self.dimension}")
        return self._model

    @property
    def dimension(self) -> int:
        """Get the embedding dimension"""
        return self.model.get_sentence_embedding_dimension()

    def embed_text(self, text: str) -> np.ndarray:
        """
        Generate embedding for a single text.

        Args:
            text: Text to embed

        Returns:
            Numpy array of embeddings
        """
        if not text or not text.strip():
            logger.warning("Empty text provided for embedding")
            return np.zeros(self.dimension)

        try:
            embedding = self.model.encode(
                text,
                convert_to_numpy=True,
                show_progress_bar=False
            )
            return embedding
        except Exception as e:
            logger.error(f"Error generating embedding: {e}")
            raise

    def embed_batch(
        self,
        texts: List[str],
        batch_size: int = 32,
        show_progress: bool = True
    ) -> np.ndarray:
        """
        Generate embeddings for multiple texts.

        Args:
            texts: List of texts to embed
            batch_size: Batch size for encoding
            show_progress: Whether to show progress bar

        Returns:
            Numpy array of embeddings (shape: [n_texts, embedding_dim])
        """
        if not texts:
            logger.warning("Empty text list provided for embedding")
            return np.array([])

        # Filter out empty texts
        valid_texts = [t for t in texts if t and t.strip()]
        if len(valid_texts) != len(texts):
            logger.warning(
                f"Filtered out {len(texts) - len(valid_texts)} empty texts"
            )

        if not valid_texts:
            return np.zeros((0, self.dimension))

        try:
            logger.info(f"Generating embeddings for {len(valid_texts)} texts")
            embeddings = self.model.encode(
                valid_texts,
                batch_size=batch_size,
                convert_to_numpy=True,
                show_progress_bar=show_progress
            )
            logger.info(
                f"Successfully generated {len(embeddings)} embeddings "
                f"with dimension {embeddings.shape[1]}"
            )
            return embeddings

        except Exception as e:
            logger.error(f"Error generating batch embeddings: {e}")
            raise

    def compute_similarity(
        self,
        embedding1: np.ndarray,
        embedding2: np.ndarray
    ) -> float:
        """
        Compute cosine similarity between two embeddings.

        Args:
            embedding1: First embedding
            embedding2: Second embedding

        Returns:
            Similarity score between -1 and 1
        """
        # Normalize embeddings
        norm1 = embedding1 / np.linalg.norm(embedding1)
        norm2 = embedding2 / np.linalg.norm(embedding2)

        # Compute cosine similarity
        similarity = np.dot(norm1, norm2)
        return float(similarity)

    def compute_similarity_matrix(
        self,
        embeddings1: np.ndarray,
        embeddings2: np.ndarray
    ) -> np.ndarray:
        """
        Compute pairwise similarity matrix between two sets of embeddings.

        Args:
            embeddings1: First set of embeddings (shape: [n, dim])
            embeddings2: Second set of embeddings (shape: [m, dim])

        Returns:
            Similarity matrix (shape: [n, m])
        """
        # Normalize embeddings
        norm1 = embeddings1 / np.linalg.norm(embeddings1, axis=1, keepdims=True)
        norm2 = embeddings2 / np.linalg.norm(embeddings2, axis=1, keepdims=True)

        # Compute similarity matrix
        similarity_matrix = np.dot(norm1, norm2.T)
        return similarity_matrix
