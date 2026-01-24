"""
Qdrant vector store implementation.

Qdrant is a high-performance vector similarity search engine with advanced filtering.
Supports both local and cloud deployments.
"""
from typing import List, Dict, Any, Optional
import numpy as np
from loguru import logger

from src.domain.interfaces.protocols import VectorStore

try:
    from qdrant_client import QdrantClient
    from qdrant_client.models import Distance, VectorParams, PointStruct, SearchRequest
    QDRANT_AVAILABLE = True
except ImportError:
    QDRANT_AVAILABLE = False
    logger.warning("Qdrant not installed. Install with: pip install qdrant-client")


class QdrantVectorStore(VectorStore):
    """Qdrant vector store implementation"""

    def __init__(
        self,
        collection_name: str = "rag_documents",
        embedding_dim: int = 384,
        host: str = "localhost",
        port: int = 6333,
        url: Optional[str] = None,
        api_key: Optional[str] = None,
        path: Optional[str] = None  # For local storage
    ):
        """
        Initialize Qdrant vector store.

        Args:
            collection_name: Name of the collection
            embedding_dim: Dimension of embeddings
            host: Qdrant server host (if not using url)
            port: Qdrant server port (if not using url)
            url: Full Qdrant URL (e.g., for Qdrant Cloud)
            api_key: API key for Qdrant Cloud
            path: Path for local storage (embedded mode)
        """
        if not QDRANT_AVAILABLE:
            raise ImportError("Qdrant not installed. Install with: pip install qdrant-client")

        self.collection_name = collection_name
        self.embedding_dim = embedding_dim

        # Initialize client
        if path:
            # Local embedded mode
            self.client = QdrantClient(path=path)
            logger.info(f"Initialized Qdrant in local mode: {path}")
        elif url:
            # Remote mode with URL (e.g., Qdrant Cloud)
            self.client = QdrantClient(url=url, api_key=api_key)
            logger.info(f"Initialized Qdrant with URL: {url}")
        else:
            # Remote mode with host:port
            self.client = QdrantClient(host=host, port=port)
            logger.info(f"Initialized Qdrant at {host}:{port}")

        # Create collection if it doesn't exist
        self._initialize_collection()

    def _initialize_collection(self):
        """Create collection if it doesn't exist"""
        collections = self.client.get_collections().collections
        collection_names = [col.name for col in collections]

        if self.collection_name not in collection_names:
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(
                    size=self.embedding_dim,
                    distance=Distance.COSINE
                )
            )
            logger.info(f"Created Qdrant collection: {self.collection_name}")
        else:
            logger.info(f"Using existing Qdrant collection: {self.collection_name}")

    def add_documents(
        self,
        documents: List[str],
        embeddings: np.ndarray,
        metadatas: Optional[List[Dict[str, Any]]] = None
    ):
        """Add documents to Qdrant"""
        if len(documents) != len(embeddings):
            raise ValueError("Number of documents must match number of embeddings")

        if metadatas is None:
            metadatas = [{"text": doc} for doc in documents]

        metadata = metadatas  # For backwards compatibility

        # Get current max ID
        current_size = self.size
        points = []

        for idx, (doc, embedding, meta) in enumerate(zip(documents, embeddings, metadata)):
            point_id = current_size + idx
            # Add document text to payload
            payload = {**meta, "text": doc}
            points.append(
                PointStruct(
                    id=point_id,
                    vector=embedding.tolist(),
                    payload=payload
                )
            )

        self.client.upsert(
            collection_name=self.collection_name,
            points=points
        )
        logger.info(f"Added {len(points)} documents to Qdrant")

    def search(
        self,
        query_embedding: np.ndarray,
        top_k: int = 5,
        similarity_threshold: Optional[float] = None
    ) -> List[Dict[str, Any]]:
        """Search for similar documents in Qdrant"""
        # Use query_points for newer Qdrant client versions
        try:
            results = self.client.query_points(
                collection_name=self.collection_name,
                query=query_embedding.tolist(),
                limit=top_k,
                score_threshold=similarity_threshold
            ).points
        except AttributeError:
            # Fallback to older API
            results = self.client.search(
                collection_name=self.collection_name,
                query_vector=query_embedding.tolist(),
                limit=top_k,
                score_threshold=similarity_threshold
            )

        documents = []
        for result in results:
            payload = result.payload
            # Extract text content
            text = payload.get('text', '')

            # Build metadata (exclude text from metadata)
            metadata = {k: v for k, v in payload.items() if k != 'text'}

            # Structure document in the format expected by RAG pipeline
            doc = {
                'document': text,
                'metadata': metadata,
                'similarity_score': float(result.score)
            }
            documents.append(doc)

        logger.info(f"Found {len(documents)} documents in Qdrant (top_k={top_k})")
        return documents

    def save(self, path: Optional[str] = None):
        """
        Save collection snapshot.
        Note: Qdrant handles persistence automatically.
        This creates a snapshot for backup purposes.
        """
        if path:
            snapshot_name = self.client.create_snapshot(collection_name=self.collection_name)
            logger.info(f"Created Qdrant snapshot: {snapshot_name}")
        else:
            logger.info("Qdrant persists data automatically - no save needed")

    def load(self, path: str):
        """
        Load collection from snapshot.
        Note: Qdrant collections persist automatically.
        """
        logger.info(f"Qdrant collection '{self.collection_name}' loaded automatically")

    def clear(self):
        """Clear all documents from collection"""
        self.client.delete_collection(collection_name=self.collection_name)
        self._initialize_collection()
        logger.info(f"Cleared Qdrant collection: {self.collection_name}")

    @property
    def size(self) -> int:
        """Get number of documents"""
        collection_info = self.client.get_collection(collection_name=self.collection_name)
        return collection_info.points_count
