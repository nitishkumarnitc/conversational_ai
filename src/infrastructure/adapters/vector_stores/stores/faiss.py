"""
FAISS vector store for efficient similarity search.

Design Decisions:
- Index Type: IndexFlatL2 for exact search (good for <1M vectors)
- Similarity Metric: L2 distance (converted to cosine via normalization)
- Persistence: Save/load index and metadata for quick restart
- Scalability: Can upgrade to IndexIVFFlat for larger datasets
"""
from pathlib import Path
from typing import List, Dict, Tuple, Optional
import numpy as np
import faiss
import pickle
from src.shared.logging.logger import get_logger
from src.shared.config.settings import settings, VECTOR_DB_DIR

logger = get_logger(__name__)


class FAISSVectorStore:
    """Vector store using FAISS for efficient similarity search"""

    def __init__(
        self,
        dimension: int,
        index_path: Optional[Path] = None,
        metadata_path: Optional[Path] = None
    ):
        """
        Initialize FAISS vector store.

        Args:
            dimension: Dimension of embedding vectors
            index_path: Path to save/load FAISS index
            metadata_path: Path to save/load document metadata
        """
        self.dimension = dimension
        self.index_path = index_path or (VECTOR_DB_DIR / "faiss_index.index")
        self.metadata_path = metadata_path or (VECTOR_DB_DIR / "metadata.pkl")

        # Ensure directory exists
        self.index_path.parent.mkdir(parents=True, exist_ok=True)

        # Initialize FAISS index
        self.index: Optional[faiss.Index] = None
        self.documents: List[str] = []
        self.metadatas: List[Dict] = []

        logger.info(f"Initialized FAISSVectorStore with dimension={dimension}")

    def _create_index(self) -> faiss.Index:
        """Create a new FAISS index"""
        # Using IndexFlatL2 for exact search
        # For larger datasets, consider IndexIVFFlat or IndexHNSWFlat
        index = faiss.IndexFlatL2(self.dimension)
        logger.info(f"Created new FAISS index (dimension={self.dimension})")
        return index

    def add_documents(
        self,
        documents: List[str],
        embeddings: np.ndarray,
        metadatas: Optional[List[Dict]] = None
    ) -> None:
        """
        Add documents and their embeddings to the vector store.

        Args:
            documents: List of document texts
            embeddings: Numpy array of embeddings (shape: [n_docs, dimension])
            metadatas: Optional list of metadata dictionaries
        """
        if len(documents) != len(embeddings):
            raise ValueError(
                f"Number of documents ({len(documents)}) must match "
                f"number of embeddings ({len(embeddings)})"
            )

        if embeddings.shape[1] != self.dimension:
            raise ValueError(
                f"Embedding dimension ({embeddings.shape[1]}) does not match "
                f"expected dimension ({self.dimension})"
            )

        # Create index if it doesn't exist
        if self.index is None:
            self.index = self._create_index()

        # Normalize embeddings for cosine similarity
        faiss.normalize_L2(embeddings)

        # Add to FAISS index
        self.index.add(embeddings.astype(np.float32))

        # Store documents and metadata
        # CRITICAL: Ensure we're only storing strings, not Document objects
        for doc in documents:
            if not isinstance(doc, str):
                raise TypeError(f"Expected string but got {type(doc)}: {repr(doc)[:100]}")

        self.documents.extend(documents)
        if metadatas:
            self.metadatas.extend(metadatas)
        else:
            self.metadatas.extend([{}] * len(documents))

        logger.info(
            f"Added {len(documents)} documents to vector store. "
            f"Total documents: {len(self.documents)}"
        )

    def search(
        self,
        query_embedding: np.ndarray,
        top_k: int = 5,
        similarity_threshold: Optional[float] = None
    ) -> List[Dict]:
        """
        Search for similar documents.

        Args:
            query_embedding: Query embedding vector
            top_k: Number of results to return
            similarity_threshold: Minimum similarity score (0-1)

        Returns:
            List of dictionaries containing matching documents and scores
        """
        if self.index is None or len(self.documents) == 0:
            logger.warning("Vector store is empty, no results to return")
            return []

        # Ensure query embedding is the right shape
        if query_embedding.ndim == 1:
            query_embedding = query_embedding.reshape(1, -1)

        # Normalize query embedding
        faiss.normalize_L2(query_embedding)

        # Search
        top_k = min(top_k, len(self.documents))
        distances, indices = self.index.search(
            query_embedding.astype(np.float32),
            top_k
        )

        # Convert L2 distances to cosine similarities
        # After normalization, L2 distance d relates to cosine similarity s as:
        # d = 2(1 - s), so s = 1 - d/2
        similarities = 1 - (distances[0] / 2)

        # Build results
        results = []
        for idx, similarity in zip(indices[0], similarities):
            if similarity_threshold and similarity < similarity_threshold:
                continue

            result = {
                "document": self.documents[idx],
                "metadata": self.metadatas[idx],
                "similarity_score": float(similarity),
                "index": int(idx)
            }
            results.append(result)

        logger.info(f"Found {len(results)} results for query (top_k={top_k})")
        return results

    def save(self) -> None:
        """Save index and metadata to disk"""
        if self.index is None:
            logger.warning("No index to save")
            return

        # Save FAISS index
        faiss.write_index(self.index, str(self.index_path))
        logger.info(f"Saved FAISS index to {self.index_path}")

        # Save metadata
        metadata = {
            "documents": self.documents,
            "metadatas": self.metadatas,
            "dimension": self.dimension
        }
        with open(self.metadata_path, "wb") as f:
            pickle.dump(metadata, f)
        logger.info(f"Saved metadata to {self.metadata_path}")

    def load(self) -> bool:
        """
        Load index and metadata from disk.

        Returns:
            True if successfully loaded, False otherwise
        """
        try:
            if not self.index_path.exists() or not self.metadata_path.exists():
                logger.info("No saved index found")
                return False

            # Load FAISS index
            self.index = faiss.read_index(str(self.index_path))
            logger.info(f"Loaded FAISS index from {self.index_path}")

            # Load metadata
            with open(self.metadata_path, "rb") as f:
                metadata = pickle.load(f)

            self.documents = metadata["documents"]
            self.metadatas = metadata["metadatas"]

            if metadata["dimension"] != self.dimension:
                logger.warning(
                    f"Loaded index dimension ({metadata['dimension']}) "
                    f"does not match expected dimension ({self.dimension})"
                )

            logger.info(
                f"Loaded {len(self.documents)} documents from metadata"
            )
            return True

        except Exception as e:
            logger.error(f"Error loading index: {e}")
            return False

    def clear(self) -> None:
        """Clear all data from the vector store"""
        self.index = None
        self.documents = []
        self.metadatas = []
        logger.info("Cleared vector store")

    @property
    def size(self) -> int:
        """Get the number of documents in the store"""
        return len(self.documents)

    def __len__(self) -> int:
        return self.size
