"""
Pinecone vector store implementation.

Pinecone is a fully managed vector database optimized for similarity search at scale.
Ideal for production deployments with serverless infrastructure.
"""
from typing import List, Dict, Any, Optional
import numpy as np
from loguru import logger
import time

from src.domain.interfaces.protocols import VectorStore

try:
    from pinecone import Pinecone, ServerlessSpec
    PINECONE_AVAILABLE = True
except ImportError:
    PINECONE_AVAILABLE = False
    logger.warning("Pinecone not installed. Install with: pip install pinecone-client")


class PineconeVectorStore(VectorStore):
    """Pinecone vector store implementation"""

    def __init__(
        self,
        index_name: str = "rag-documents",
        embedding_dim: int = 384,
        api_key: Optional[str] = None,
        environment: str = "us-east-1",
        cloud: str = "aws",
        metric: str = "cosine"
    ):
        """
        Initialize Pinecone vector store.

        Args:
            index_name: Name of the Pinecone index
            embedding_dim: Dimension of embeddings
            api_key: Pinecone API key
            environment: Pinecone environment (e.g., 'us-east-1')
            cloud: Cloud provider ('aws', 'gcp', 'azure')
            metric: Distance metric ('cosine', 'euclidean', 'dotproduct')
        """
        if not PINECONE_AVAILABLE:
            raise ImportError("Pinecone not installed. Install with: pip install pinecone-client")

        if not api_key:
            raise ValueError("Pinecone API key is required")

        self.index_name = index_name
        self.embedding_dim = embedding_dim
        self.metric = metric

        # Initialize Pinecone
        self.pc = Pinecone(api_key=api_key)

        # Create or get index
        self._initialize_index(environment, cloud)

    def _initialize_index(self, environment: str, cloud: str):
        """Create index if it doesn't exist"""
        existing_indexes = [idx.name for idx in self.pc.list_indexes()]

        if self.index_name not in existing_indexes:
            self.pc.create_index(
                name=self.index_name,
                dimension=self.embedding_dim,
                metric=self.metric,
                spec=ServerlessSpec(
                    cloud=cloud,
                    region=environment
                )
            )
            logger.info(f"Created Pinecone index: {self.index_name}")

            # Wait for index to be ready
            while not self.pc.describe_index(self.index_name).status['ready']:
                time.sleep(1)
        else:
            logger.info(f"Using existing Pinecone index: {self.index_name}")

        self.index = self.pc.Index(self.index_name)

    def add_documents(
        self,
        documents: List[str],
        embeddings: np.ndarray,
        metadatas: Optional[List[Dict[str, Any]]] = None
    ):
        """Add documents to Pinecone"""
        if len(documents) != len(embeddings):
            raise ValueError("Number of documents must match number of embeddings")

        if metadatas is None:
            metadatas = [{"text": doc} for doc in documents]

        metadata = metadatas  # For backwards compatibility

        # Get current stats to determine IDs
        stats = self.index.describe_index_stats()
        current_size = stats.total_vector_count

        # Prepare vectors for upsert
        vectors = []
        for idx, (doc, embedding, meta) in enumerate(zip(documents, embeddings, metadata)):
            vector_id = f"doc_{current_size + idx}"
            # Add document text to metadata
            metadata_with_text = {**meta, "text": doc}
            vectors.append({
                "id": vector_id,
                "values": embedding.tolist(),
                "metadata": metadata_with_text
            })

        # Upsert in batches (Pinecone recommends batch size of 100)
        batch_size = 100
        for i in range(0, len(vectors), batch_size):
            batch = vectors[i:i + batch_size]
            self.index.upsert(vectors=batch)

        logger.info(f"Added {len(vectors)} documents to Pinecone")

    def search(
        self,
        query_embedding: np.ndarray,
        top_k: int = 5,
        similarity_threshold: Optional[float] = None
    ) -> List[Dict[str, Any]]:
        """Search for similar documents in Pinecone"""
        results = self.index.query(
            vector=query_embedding.tolist(),
            top_k=top_k,
            include_metadata=True
        )

        documents = []
        for match in results.matches:
            # Apply similarity threshold if specified
            if similarity_threshold and match.score < similarity_threshold:
                continue

            # Extract text content
            text = match.metadata.get('text', '')

            # Build metadata (exclude text from metadata)
            metadata = {k: v for k, v in match.metadata.items() if k != 'text'}

            # Structure document in the format expected by RAG pipeline
            doc = {
                'document': text,
                'metadata': metadata,
                'similarity_score': float(match.score)
            }
            documents.append(doc)

        logger.info(f"Found {len(documents)} documents in Pinecone (top_k={top_k})")
        return documents

    def save(self, path: Optional[str] = None):
        """
        Save operation not needed for Pinecone.
        Pinecone is a managed cloud service that handles persistence automatically.
        """
        logger.info("Pinecone handles persistence automatically - no save needed")

    def load(self, path: str):
        """
        Load operation not needed for Pinecone.
        Pinecone indexes are always available in the cloud.
        """
        logger.info(f"Pinecone index '{self.index_name}' is always available")

    def clear(self):
        """Clear all documents from index"""
        # Delete all vectors by deleting and recreating the index
        self.pc.delete_index(self.index_name)
        logger.info(f"Deleted Pinecone index: {self.index_name}")

        # Note: Recreate would require storing environment and cloud settings
        # For now, just log the deletion
        logger.warning("Index deleted. Recreate manually or reinitialize the store.")

    @property
    def size(self) -> int:
        """Get number of documents"""
        stats = self.index.describe_index_stats()
        return stats.total_vector_count
