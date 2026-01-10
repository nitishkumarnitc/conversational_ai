"""
FastAPI application for RAG chatbot.

Endpoints:
- POST /query: Ask questions about documents
- GET /health: Health check and system status
- POST /index: Trigger document indexing
- GET /status: Get indexing status
"""
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from pathlib import Path

from src.api.models import QueryRequest, QueryResponse, HealthResponse, IndexStatus
from src.embeddings.embedding_service import EmbeddingService
from src.vector_store.faiss_store import FAISSVectorStore
from src.rag.llm_client import LLMClient
from src.rag.pipeline import RAGPipeline
from src.document_processing.loader import DocumentLoader
from src.document_processing.chunker import DocumentChunker
from src.utils.logger import get_logger
from src.config.settings import settings, DOCUMENTS_DIR

logger = get_logger(__name__)

# Global instances
embedding_service: EmbeddingService = None
vector_store: FAISSVectorStore = None
llm_client: LLMClient = None
rag_pipeline: RAGPipeline = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize services on startup"""
    global embedding_service, vector_store, llm_client, rag_pipeline

    logger.info("Starting application...")

    try:
        # Initialize services
        embedding_service = EmbeddingService()
        vector_store = FAISSVectorStore(dimension=embedding_service.dimension)
        llm_client = LLMClient()

        # Try to load existing index
        if vector_store.load():
            logger.info(f"Loaded existing vector store with {vector_store.size} documents")
        else:
            logger.info("No existing vector store found. Please index documents.")

        # Initialize RAG pipeline
        rag_pipeline = RAGPipeline(
            embedding_service=embedding_service,
            vector_store=vector_store,
            llm_client=llm_client,
            top_k=settings.rag.top_k,
            similarity_threshold=settings.rag.similarity_threshold
        )

        logger.info("Application started successfully")

    except Exception as e:
        logger.error(f"Failed to initialize application: {e}")
        raise

    yield

    # Cleanup on shutdown
    logger.info("Shutting down application...")
    if vector_store:
        vector_store.save()
        logger.info("Saved vector store")


app = FastAPI(
    title="RAG Chatbot API",
    description="Conversational AI Assistant for Document Q&A",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", tags=["Root"])
async def root():
    """Root endpoint"""
    return {
        "message": "RAG Chatbot API",
        "docs": "/docs",
        "health": "/health"
    }


@app.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check():
    """Health check endpoint"""
    return HealthResponse(
        status="healthy",
        vector_store_size=vector_store.size if vector_store else 0,
        embedding_model=settings.embedding.model_name,
        llm_model=settings.llm.model
    )


@app.post("/query", response_model=QueryResponse, tags=["Query"])
async def query(request: QueryRequest):
    """
    Ask a question about the documents.

    The system will retrieve relevant document chunks and generate
    an answer based on the retrieved context.
    """
    if not rag_pipeline:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="RAG pipeline not initialized"
        )

    if vector_store.size == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No documents indexed. Please index documents first."
        )

    try:
        # Override top_k if provided
        if request.top_k:
            rag_pipeline.top_k = request.top_k

        # Process query
        result = rag_pipeline.query(
            query=request.question,
            include_sources=request.include_sources
        )

        return QueryResponse(**result)

    except Exception as e:
        logger.error(f"Error processing query: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing query: {str(e)}"
        )


@app.post("/index", tags=["Indexing"])
async def index_documents():
    """
    Index all documents in the documents directory.

    This will:
    1. Load all supported documents (PDF, TXT, DOCX)
    2. Chunk them into smaller segments
    3. Generate embeddings
    4. Store in vector database
    """
    if not embedding_service or not vector_store:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Services not initialized"
        )

    try:
        logger.info("Starting document indexing...")

        # Load documents
        loader = DocumentLoader()
        documents = loader.load_directory(DOCUMENTS_DIR, recursive=True)

        if not documents:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"No documents found in {DOCUMENTS_DIR}"
            )

        logger.info(f"Loaded {len(documents)} documents")

        # Chunk documents
        chunker = DocumentChunker(
            chunk_size=settings.rag.chunk_size,
            chunk_overlap=settings.rag.chunk_overlap
        )

        all_chunks = []
        for doc in documents:
            chunks_text = chunker.chunk_document(doc)
            all_chunks.extend(chunks_text)

        logger.info(f"Created {len(all_chunks)} chunks")

        # Generate embeddings
        embeddings = embedding_service.embed_batch(
            texts=all_chunks,
            show_progress=True
        )

        # Clear existing index and add new documents
        vector_store.clear()
        vector_store.add_documents(
            documents=all_chunks,
            embeddings=embeddings
        )

        # Save index
        vector_store.save()

        logger.info("Indexing completed successfully")

        return {
            "status": "success",
            "num_documents": len(documents),
            "num_chunks": len(all_chunks),
            "message": "Documents indexed successfully"
        }

    except Exception as e:
        logger.error(f"Error indexing documents: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error indexing documents: {str(e)}"
        )


@app.get("/status", response_model=IndexStatus, tags=["Indexing"])
async def get_status():
    """Get indexing status and statistics"""
    if not vector_store or not embedding_service:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Services not initialized"
        )

    return IndexStatus(
        num_documents=vector_store.size,
        num_chunks=vector_store.size,
        embedding_dimension=embedding_service.dimension
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "src.api.main:app",
        host=settings.api.host,
        port=settings.api.port,
        reload=settings.api.reload
    )
