"""
Vector store factory for creating vector database instances.

Supports: FAISS, Qdrant, Pinecone, Milvus
"""
from typing import Optional
from loguru import logger

from src.domain.interfaces.protocols import VectorStore
from src.infrastructure.adapters.vector_stores.stores.faiss import FAISSVectorStore


def create_vector_store(
    store_type: str,
    embedding_dim: int = 384,
    **kwargs
) -> VectorStore:
    """
    Factory function to create vector store instances.

    Args:
        store_type: Type of vector store ('faiss', 'qdrant', 'pinecone', 'milvus')
        embedding_dim: Dimension of embeddings
        **kwargs: Additional configuration for specific vector stores

    Returns:
        VectorStore instance

    Vector Store Configurations:

    FAISS (local, fast):
        - No additional config needed
        - Good for: Development, small datasets, local deployments

    Qdrant (local or cloud, advanced filtering):
        - host: str (default: 'localhost')
        - port: int (default: 6333)
        - url: Optional[str] (for Qdrant Cloud)
        - api_key: Optional[str] (for Qdrant Cloud)
        - path: Optional[str] (for local embedded mode)
        - Good for: Medium-scale, requires filtering, hybrid cloud

    Pinecone (cloud, managed):
        - api_key: str (required)
        - environment: str (default: 'us-east-1')
        - cloud: str (default: 'aws')
        - Good for: Serverless, managed, production

    Milvus (self-hosted, highly scalable):
        - host: str (default: 'localhost')
        - port: int (default: 19530)
        - user: str (optional)
        - password: str (optional)
        - index_type: str (default: 'IVF_FLAT')
        - Good for: Large-scale, billions of vectors, GPU acceleration
    """
    store_type = store_type.lower()

    if store_type == "faiss":
        logger.info("Creating FAISS vector store")
        return FAISSVectorStore(dimension=embedding_dim)

    elif store_type == "qdrant":
        from src.infrastructure.adapters.vector_stores.stores.qdrant import QdrantVectorStore
        logger.info("Creating Qdrant vector store")
        return QdrantVectorStore(
            embedding_dim=embedding_dim,
            collection_name=kwargs.get("collection_name", "rag_documents"),
            host=kwargs.get("host", "localhost"),
            port=kwargs.get("port", 6333),
            url=kwargs.get("url"),
            api_key=kwargs.get("api_key"),
            path=kwargs.get("path")
        )

    elif store_type == "pinecone":
        from src.infrastructure.adapters.vector_stores.stores.pinecone import PineconeVectorStore
        logger.info("Creating Pinecone vector store")
        return PineconeVectorStore(
            embedding_dim=embedding_dim,
            index_name=kwargs.get("index_name", "rag-documents"),
            api_key=kwargs.get("api_key"),
            environment=kwargs.get("environment", "us-east-1"),
            cloud=kwargs.get("cloud", "aws"),
            metric=kwargs.get("metric", "cosine")
        )

    elif store_type == "milvus":
        from src.infrastructure.adapters.vector_stores.stores.milvus import MilvusVectorStore
        logger.info("Creating Milvus vector store")
        return MilvusVectorStore(
            embedding_dim=embedding_dim,
            collection_name=kwargs.get("collection_name", "rag_documents"),
            host=kwargs.get("host", "localhost"),
            port=kwargs.get("port", 19530),
            user=kwargs.get("user", ""),
            password=kwargs.get("password", ""),
            index_type=kwargs.get("index_type", "IVF_FLAT"),
            metric_type=kwargs.get("metric_type", "COSINE"),
            nlist=kwargs.get("nlist", 128)
        )

    else:
        raise ValueError(
            f"Unknown vector store type: {store_type}. "
            f"Supported types: faiss, qdrant, pinecone, milvus"
        )


# Convenience functions for specific stores
def create_faiss_store(embedding_dim: int = 384) -> VectorStore:
    """Create FAISS vector store (local, fast)"""
    return create_vector_store("faiss", embedding_dim)


def create_qdrant_store(
    embedding_dim: int = 384,
    host: str = "localhost",
    port: int = 6333,
    url: Optional[str] = None,
    api_key: Optional[str] = None
) -> VectorStore:
    """Create Qdrant vector store (local or cloud)"""
    return create_vector_store(
        "qdrant",
        embedding_dim,
        host=host,
        port=port,
        url=url,
        api_key=api_key
    )


def create_pinecone_store(
    embedding_dim: int = 384,
    api_key: str = None,
    environment: str = "us-east-1"
) -> VectorStore:
    """Create Pinecone vector store (cloud, managed)"""
    return create_vector_store(
        "pinecone",
        embedding_dim,
        api_key=api_key,
        environment=environment
    )


def create_milvus_store(
    embedding_dim: int = 384,
    host: str = "localhost",
    port: int = 19530
) -> VectorStore:
    """Create Milvus vector store (highly scalable)"""
    return create_vector_store(
        "milvus",
        embedding_dim,
        host=host,
        port=port
    )
