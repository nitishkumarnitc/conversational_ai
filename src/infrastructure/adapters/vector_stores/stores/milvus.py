"""
Milvus vector store implementation.

Milvus is an open-source, highly scalable vector database built for AI applications.
Supports billions of vectors with horizontal scaling and GPU acceleration.
Ideal for large-scale production deployments.
"""
from typing import List, Dict, Any, Optional
import numpy as np
from loguru import logger

from src.domain.interfaces.protocols import VectorStore

try:
    from pymilvus import (
        connections,
        Collection,
        CollectionSchema,
        FieldSchema,
        DataType,
        utility
    )
    MILVUS_AVAILABLE = True
except ImportError:
    MILVUS_AVAILABLE = False
    logger.warning("Milvus not installed. Install with: pip install pymilvus")


class MilvusVectorStore(VectorStore):
    """Milvus vector store implementation - highly scalable for production"""

    def __init__(
        self,
        collection_name: str = "rag_documents",
        embedding_dim: int = 384,
        host: str = "localhost",
        port: int = 19530,
        user: str = "",
        password: str = "",
        index_type: str = "IVF_FLAT",
        metric_type: str = "COSINE",
        nlist: int = 128  # Number of cluster units for IVF index
    ):
        """
        Initialize Milvus vector store.

        Args:
            collection_name: Name of the collection
            embedding_dim: Dimension of embeddings
            host: Milvus server host
            port: Milvus server port
            user: Username for authentication
            password: Password for authentication
            index_type: Index type (IVF_FLAT, IVF_SQ8, IVF_PQ, HNSW, etc.)
            metric_type: Distance metric (COSINE, L2, IP)
            nlist: Number of cluster units (for IVF indexes)
        """
        if not MILVUS_AVAILABLE:
            raise ImportError("Milvus not installed. Install with: pip install pymilvus")

        self.collection_name = collection_name
        self.embedding_dim = embedding_dim
        self.index_type = index_type
        self.metric_type = metric_type
        self.nlist = nlist

        # Connect to Milvus
        connections.connect(
            alias="default",
            host=host,
            port=port,
            user=user,
            password=password
        )
        logger.info(f"Connected to Milvus at {host}:{port}")

        # Create collection if it doesn't exist
        self._initialize_collection()

    def _initialize_collection(self):
        """Create collection with schema if it doesn't exist"""
        if utility.has_collection(self.collection_name):
            self.collection = Collection(self.collection_name)
            logger.info(f"Using existing Milvus collection: {self.collection_name}")
        else:
            # Define schema
            fields = [
                FieldSchema(name="id", dtype=DataType.INT64, is_primary=True, auto_id=True),
                FieldSchema(name="embedding", dtype=DataType.FLOAT_VECTOR, dim=self.embedding_dim),
                FieldSchema(name="text", dtype=DataType.VARCHAR, max_length=65535),
                FieldSchema(name="chunk_id", dtype=DataType.VARCHAR, max_length=255),
                FieldSchema(name="filename", dtype=DataType.VARCHAR, max_length=1024),
                FieldSchema(name="page_number", dtype=DataType.INT64),
            ]

            schema = CollectionSchema(
                fields=fields,
                description="RAG document embeddings"
            )

            self.collection = Collection(
                name=self.collection_name,
                schema=schema
            )
            logger.info(f"Created Milvus collection: {self.collection_name}")

            # Create index for efficient search
            self._create_index()

    def _create_index(self):
        """Create vector index for efficient similarity search"""
        index_params = {
            "metric_type": self.metric_type,
            "index_type": self.index_type,
            "params": {"nlist": self.nlist}
        }

        self.collection.create_index(
            field_name="embedding",
            index_params=index_params
        )
        logger.info(f"Created {self.index_type} index with metric {self.metric_type}")

    def add_documents(
        self,
        documents: List[str],
        embeddings: np.ndarray,
        metadatas: Optional[List[Dict[str, Any]]] = None
    ):
        """Add documents to Milvus"""
        if len(documents) != len(embeddings):
            raise ValueError("Number of documents must match number of embeddings")

        if metadatas is None:
            metadatas = [{"text": doc} for doc in documents]

        metadata = metadatas  # For backwards compatibility

        # Add document text to metadata
        metadata_with_text = []
        for doc, meta in zip(documents, metadata):
            metadata_with_text.append({**meta, "text": doc})

        # Prepare data for insertion
        entities = [
            embeddings.tolist(),  # embedding vectors
            [meta.get("text", "") for meta in metadata_with_text],
            [meta.get("chunk_id", "") for meta in metadata_with_text],
            [meta.get("filename", "") for meta in metadata_with_text],
            [meta.get("page_number", 0) for meta in metadata_with_text],
        ]

        # Insert data
        self.collection.insert(entities)
        self.collection.flush()  # Ensure data is persisted
        logger.info(f"Added {len(embeddings)} documents to Milvus")

    def search(
        self,
        query_embedding: np.ndarray,
        top_k: int = 5,
        similarity_threshold: Optional[float] = None
    ) -> List[Dict[str, Any]]:
        """Search for similar documents in Milvus"""
        # Load collection to memory for search
        self.collection.load()

        search_params = {
            "metric_type": self.metric_type,
            "params": {"nprobe": 10}  # Number of clusters to search
        }

        results = self.collection.search(
            data=[query_embedding.tolist()],
            anns_field="embedding",
            param=search_params,
            limit=top_k,
            output_fields=["text", "chunk_id", "filename", "page_number"]
        )

        documents = []
        for hits in results:
            for hit in hits:
                # Calculate similarity score based on metric type
                if self.metric_type == "COSINE":
                    similarity = float(hit.distance)
                elif self.metric_type == "L2":
                    # Convert L2 distance to similarity (0-1 range)
                    similarity = 1 / (1 + float(hit.distance))
                else:  # IP (Inner Product)
                    similarity = float(hit.distance)

                # Apply similarity threshold
                if similarity_threshold and similarity < similarity_threshold:
                    continue

                # Structure document in the format expected by RAG pipeline
                text = hit.entity.get("text", "")
                doc = {
                    "document": text,
                    "metadata": {
                        "chunk_id": hit.entity.get("chunk_id"),
                        "filename": hit.entity.get("filename"),
                        "page_number": hit.entity.get("page_number")
                    },
                    "similarity_score": similarity
                }
                documents.append(doc)

        logger.info(f"Found {len(documents)} documents in Milvus (top_k={top_k})")
        return documents

    def save(self, path: Optional[str] = None):
        """
        Save collection.
        Note: Milvus persists data automatically. This flushes data to disk.
        """
        self.collection.flush()
        logger.info(f"Flushed Milvus collection to disk")

    def load(self, path: str):
        """
        Load collection into memory for search.
        Note: Milvus handles persistence automatically.
        """
        self.collection.load()
        logger.info(f"Loaded Milvus collection '{self.collection_name}' into memory")

    def clear(self):
        """Clear all documents from collection"""
        if utility.has_collection(self.collection_name):
            utility.drop_collection(self.collection_name)
            logger.info(f"Dropped Milvus collection: {self.collection_name}")
            self._initialize_collection()

    @property
    def size(self) -> int:
        """Get number of documents"""
        stats = self.collection.num_entities
        return stats
