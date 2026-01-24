#!/usr/bin/env python3
"""
Initialization script to index documents.
Run this script to process and index all documents in the data/documents directory.
"""
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.infrastructure.document_processing.loaders.loader import DocumentLoader
from src.infrastructure.document_processing.loaders.chunker import DocumentChunker
from src.infrastructure.adapters.embeddings.service import EmbeddingService
from src.infrastructure.adapters.vector_stores.factory import create_vector_store
from src.shared.config.settings import settings, DOCUMENTS_DIR
from src.shared.logging.logger import get_logger

logger = get_logger(__name__)


def main():
    """Initialize and index documents"""
    logger.info("=" * 60)
    logger.info("Document Indexing Script")
    logger.info("=" * 60)

    # Check if documents directory exists
    if not DOCUMENTS_DIR.exists():
        logger.error(f"Documents directory not found: {DOCUMENTS_DIR}")
        logger.info(f"Please create the directory and add documents to index")
        sys.exit(1)

    # Initialize services
    logger.info("Initializing services...")
    embedding_service = EmbeddingService()

    logger.info(f"Using vector store: {settings.vector_store.provider}")
    vector_store = create_vector_store(
        store_type=settings.vector_store.provider,
        embedding_dim=embedding_service.dimension,
        # Qdrant config
        host=settings.vector_store.qdrant_host,
        port=settings.vector_store.qdrant_port,
        url=settings.vector_store.qdrant_url,
        api_key=settings.vector_store.qdrant_api_key,
        collection_name=settings.vector_store.qdrant_collection,
        # Pinecone config
        index_name=settings.vector_store.pinecone_index,
        environment=settings.vector_store.pinecone_environment,
        cloud=settings.vector_store.pinecone_cloud,
        # Milvus config
        user=settings.vector_store.milvus_user,
        password=settings.vector_store.milvus_password,
    )

    # Load documents
    logger.info(f"Loading documents from: {DOCUMENTS_DIR}")
    loader = DocumentLoader()
    documents = loader.load_directory(DOCUMENTS_DIR, recursive=True)

    if not documents:
        logger.warning(f"No documents found in {DOCUMENTS_DIR}")
        logger.info("Please add PDF, TXT, or DOCX files to the documents directory")
        sys.exit(0)

    logger.info(f"Loaded {len(documents)} documents")

    # Chunk documents
    logger.info(f"Chunking documents (size={settings.rag.chunk_size}, overlap={settings.rag.chunk_overlap})...")
    chunker = DocumentChunker(
        chunk_size=settings.rag.chunk_size,
        chunk_overlap=settings.rag.chunk_overlap
    )

    all_chunks = []
    all_metadatas = []
    for doc in documents:
        chunks_data = chunker.chunk_document(doc)
        for chunk_doc in chunks_data:
            all_chunks.append(chunk_doc.content)
            all_metadatas.append(chunk_doc.metadata)

    logger.info(f"Created {len(all_chunks)} chunks")

    # Generate embeddings
    logger.info("Generating embeddings... (this may take a few minutes)")
    embeddings = embedding_service.embed_batch(
        texts=all_chunks,
        show_progress=True
    )

    logger.info(f"Generated {len(embeddings)} embeddings")

    # Add to vector store
    logger.info("Adding to vector store...")
    vector_store.clear()  # Clear existing data
    vector_store.add_documents(
        documents=all_chunks,
        embeddings=embeddings,
        metadatas=all_metadatas
    )

    # Save vector store
    logger.info("Saving vector store...")
    vector_store.save()

    logger.info("=" * 60)
    logger.info("✅ Indexing completed successfully!")
    logger.info(f"📊 Statistics:")
    logger.info(f"   - Documents processed: {len(documents)}")
    logger.info(f"   - Chunks created: {len(all_chunks)}")
    logger.info(f"   - Vector store size: {vector_store.size}")
    logger.info("=" * 60)


if __name__ == "__main__":
    main()
