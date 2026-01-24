"""
FastAPI application for RAG chatbot.

Endpoints:
- POST /query: Ask questions about documents
- POST /query/stream: Ask questions with streaming response
- GET /health: Health check and system status
- POST /index: Trigger document indexing
- GET /status: Get indexing status
- GET /cache/stats: Get cache statistics
- POST /cache/clear: Clear cache
- GET /metrics: Prometheus metrics
"""
from fastapi import FastAPI, HTTPException, status, Response
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from pathlib import Path
import json
import hashlib
import time

from src.presentation.api.v1.schemas.models import QueryRequest, QueryResponse, HealthResponse, IndexStatus
from src.infrastructure.adapters.embeddings.service import EmbeddingService
from src.infrastructure.adapters.vector_stores.factory import create_vector_store
from src.infrastructure.adapters.llm.providers.client import LLMClient
from src.application.use_cases.rag.pipeline import RAGPipeline
from src.infrastructure.document_processing.loaders.loader import DocumentLoader
from src.infrastructure.document_processing.loaders.chunker import DocumentChunker
from src.infrastructure.adapters.cache.caching.semantic_cache import SemanticCache
from src.integrations.observability.metrics import metrics
from src.integrations.observability.tracer import tracer
from src.shared.logging.logger import get_logger
from src.infrastructure.question_generation.generator import QuestionGenerator
from src.shared.config.settings import settings, DOCUMENTS_DIR
from src.domain.interfaces.protocols import VectorStore

logger = get_logger(__name__)

# Global instances
embedding_service: EmbeddingService = None
vector_store: VectorStore = None
llm_client: LLMClient = None
rag_pipeline: RAGPipeline = None
cache: SemanticCache = None
question_generator: QuestionGenerator = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize services on startup"""
    global embedding_service, vector_store, llm_client, rag_pipeline, cache, question_generator

    logger.info("Starting application...")

    try:
        # Initialize services
        embedding_service = EmbeddingService()

        # Create vector store based on configuration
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

        llm_client = LLMClient()

        # Try to load existing index (for FAISS)
        if settings.vector_store.provider == "faiss":
            if vector_store.load():
                logger.info(f"Loaded existing vector store with {vector_store.size} documents")
            else:
                logger.info("No existing vector store found. Please index documents.")
        else:
            # For cloud vector stores, just log the size
            logger.info(f"Connected to {settings.vector_store.provider} with {vector_store.size} documents")

        # Initialize RAG pipeline with advanced features
        rag_pipeline = RAGPipeline(
            embedding_service=embedding_service,
            vector_store=vector_store,
            llm_client=llm_client,
            top_k=settings.rag.top_k,
            similarity_threshold=settings.rag.similarity_threshold,
            enable_hybrid_search=settings.rag.enable_hybrid_search,
            enable_reranking=settings.rag.enable_reranking,
            enable_query_enhancement=settings.rag.enable_query_enhancement,
            enable_context_management=settings.rag.enable_context_management
        )

        # Initialize semantic cache
        cache = SemanticCache(embedding_service=embedding_service)

        # Initialize question generator with LLM and Redis
        question_generator = QuestionGenerator(
            llm_client=llm_client,
            redis_client=cache.redis_client,
            max_question_length=settings.question_generator.max_question_length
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
        llm_model=settings.llm.model,
        llm_provider=settings.llm.provider,
        cache_enabled=settings.cache.enabled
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

    start_time = time.time()
    cache_hit = False
    try:
        # Override top_k if provided
        if request.top_k:
            rag_pipeline.top_k = request.top_k

        # Check cache first (if enabled)
        cached_response = None
        context_hash = "default"  # Simple context hash for now

        if cache and settings.cache.enabled:
            try:
                cached_response = cache.get(request.question, context_hash)
                if cached_response:
                    cache_hit = True
                    logger.info(f"Cache hit for query: '{request.question[:50]}...'")
            except Exception as e:
                logger.warning(f"Cache check failed: {e}")

        # If cache miss, process query
        if not cached_response:
            # Process query with observability
            with metrics.time_operation("query_total"):
                result = rag_pipeline.query(
                    query=request.question,
                    include_sources=request.include_sources
                )

            # Store in cache (if enabled) - but skip caching if no relevant information found
            if cache and settings.cache.enabled:
                # Check if the answer indicates no information was found
                answer = result.get("answer", "").lower()
                has_information = (
                    not answer.startswith("i don't have information") and
                    not answer.startswith("i couldn't find relevant information")
                )

                if has_information:
                    try:
                        cache.set(request.question, context_hash, result)
                        logger.info("Response cached successfully")
                    except Exception as e:
                        logger.warning(f"Cache set failed: {e}")
                else:
                    logger.info("Skipping cache - no relevant information found in RAG")
        else:
            result = cached_response

        # Track metrics
        duration = time.time() - start_time
        metrics.track_query(status="success", cache_hit=cache_hit)
        metrics.track_query_duration("query", duration)

        # Add cache hit info to response
        if cache_hit:
            result['cached'] = True

        return QueryResponse(**result)

    except Exception as e:
        logger.error(f"Error processing query: {e}")
        metrics.track_error(type(e).__name__, "query")
        metrics.track_query(status="error", cache_hit=cache_hit)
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
            chunks_doc = chunker.chunk_document(doc)
            all_chunks.extend(chunks_doc)

        logger.info(f"Created {len(all_chunks)} chunks")

        # Extract text content and metadata from Document objects
        chunk_texts = [chunk.content for chunk in all_chunks]
        chunk_metadatas = [chunk.metadata for chunk in all_chunks]

        # Generate embeddings
        embeddings = embedding_service.embed_batch(
            texts=chunk_texts,
            show_progress=True
        )

        # Clear existing index and add new documents
        vector_store.clear()
        vector_store.add_documents(
            documents=chunk_texts,
            embeddings=embeddings,
            metadatas=chunk_metadatas
        )

        # Save index
        vector_store.save()

        # Generate suggested questions from indexed documents using LLM
        # Questions will be cached in Redis automatically
        filenames = list(set(meta.get("filename", "") for meta in chunk_metadatas))
        questions = question_generator.generate_questions_from_documents(
            chunk_texts=chunk_texts[:100],  # Sample first 100 chunks
            filenames=filenames
        )

        logger.info(f"Generated {len(questions)} sample questions (cached in Redis)")
        logger.info("Indexing completed successfully")

        return {
            "status": "success",
            "num_documents": len(documents),
            "num_chunks": len(all_chunks),
            "suggested_questions": questions,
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


@app.get("/suggested-questions", tags=["Query"])
async def get_suggested_questions():
    """
    Get dynamically generated suggested questions based on indexed documents.

    Questions are generated during indexing using LLM and cached in Redis.
    Fetches from cache if available, otherwise returns default questions.
    """
    if not question_generator:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Question generator not initialized"
        )

    # Try to get questions from Redis cache
    cached_questions = question_generator._get_from_cache()

    if cached_questions:
        return {"questions": cached_questions}
    else:
        # Return default questions if cache is empty (no indexing done yet)
        default = question_generator._get_default_questions()
        return {"questions": default}


@app.post("/query/stream", tags=["Query"])
async def query_stream(request: QueryRequest):
    """
    Query documents and get streaming response.

    Checks cache first for semantic similarity match. If found, returns
    cached response as stream for fast initial response. Otherwise,
    generates new response with streaming and caches for future queries.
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

    query_start_time = time.time()
    try:
        # Generate context hash for cache key
        context_hash = hashlib.md5(request.question.encode()).hexdigest()

        # Check cache first
        cache_lookup_start = time.time()
        cached_response = cache.get(request.question, context_hash)
        cache_lookup_time = time.time() - cache_lookup_start

        if cached_response:
            # Track cache hit metrics
            metrics.track_cache("get", "hit")
            metrics.track_query(status="success", cache_hit=True)
            metrics.track_query_duration("cache_hit", cache_lookup_time)

            # Return cached response as stream (fast first response!)
            async def cached_stream():
                yield json.dumps({"type": "cache_hit", "data": True}) + "\n"
                # Stream the cached answer character by character
                for char in cached_response["answer"]:
                    yield json.dumps({"type": "content", "data": char}) + "\n"
                yield json.dumps({"type": "sources", "data": cached_response.get("sources", [])}) + "\n"
                yield json.dumps({"type": "confidence", "data": cached_response.get("confidence", "medium")}) + "\n"
                yield json.dumps({"type": "done"}) + "\n"

            return StreamingResponse(cached_stream(), media_type="application/x-ndjson")

        # Cache miss
        metrics.track_cache("get", "miss")

        # Generate new response with streaming
        async def generate_stream():
            retrieval_start = time.time()
            try:
                yield json.dumps({"type": "cache_hit", "data": False}) + "\n"

                # Check if query is a greeting
                if rag_pipeline._is_greeting(request.question):
                    greeting_response = rag_pipeline._get_greeting_response()
                    # Stream the greeting response
                    for char in greeting_response["answer"]:
                        yield json.dumps({"type": "content", "data": char}) + "\n"
                    yield json.dumps({"type": "sources", "data": []}) + "\n"
                    yield json.dumps({"type": "confidence", "data": "high"}) + "\n"
                    yield json.dumps({"type": "done"}) + "\n"
                    metrics.track_query(status="success", cache_hit=False)
                    return

                # Retrieve documents
                retrieved_docs = rag_pipeline.retrieve(request.question)
                retrieval_time = time.time() - retrieval_start

                if not retrieved_docs:
                    # Provide a helpful message instead of just an error
                    helpful_msg = """I couldn't find relevant information in the indexed documents to answer your question.

**This could mean:**
- The topic isn't covered in the current document collection
- Try rephrasing your question with different keywords
- The question might be too specific or too general

**What you can do:**
- Ask about topics related to the indexed documents
- Try a broader or more specific question
- Check what documents are available in the knowledge base

Type 'help' or 'hi' to see what I can do!"""

                    for char in helpful_msg:
                        yield json.dumps({"type": "content", "data": char}) + "\n"
                    yield json.dumps({"type": "sources", "data": []}) + "\n"
                    yield json.dumps({"type": "confidence", "data": "low"}) + "\n"
                    yield json.dumps({"type": "done"}) + "\n"
                    metrics.track_query(status="success", cache_hit=False)
                    return

                # Track retrieval metrics
                avg_sim = sum(d["similarity_score"] for d in retrieved_docs) / len(retrieved_docs)
                metrics.track_retrieval(len(retrieved_docs), avg_sim)
                metrics.track_query_duration("retrieval", retrieval_time)

                # Build context and prompt
                context = rag_pipeline._build_context(retrieved_docs)
                prompt = rag_pipeline._build_prompt(request.question, context)

                # Stream response from LLM
                llm_start = time.time()
                full_answer = ""
                for chunk in rag_pipeline.llm_client.generate_stream(
                    prompt=prompt,
                    system_prompt=rag_pipeline.SYSTEM_PROMPT
                ):
                    full_answer += chunk
                    yield json.dumps({"type": "content", "data": chunk}) + "\n"

                llm_time = time.time() - llm_start

                # Track LLM metrics
                metrics.track_llm(
                    model=settings.llm.model,
                    duration=llm_time,
                    completion_tokens=len(full_answer.split())  # Rough estimate
                )

                # Send metadata
                sources = rag_pipeline._extract_sources(retrieved_docs) if request.include_sources else []
                confidence = rag_pipeline._assess_confidence(avg_sim, len(retrieved_docs))

                yield json.dumps({"type": "sources", "data": sources}) + "\n"
                yield json.dumps({"type": "confidence", "data": confidence}) + "\n"
                yield json.dumps({"type": "done"}) + "\n"

                # Cache the response for future similar queries - but skip if no relevant information
                answer_lower = full_answer.lower()
                has_information = (
                    not answer_lower.startswith("i don't have information") and
                    not answer_lower.startswith("i couldn't find relevant information")
                )

                if has_information:
                    cache_data = {
                        "answer": full_answer,
                        "sources": sources,
                        "confidence": confidence,
                        "num_sources": len(sources)
                    }
                    cache.set(request.question, context_hash, cache_data)
                    metrics.track_cache("set", "success")
                    logger.info("Response cached successfully")
                else:
                    logger.info("Skipping cache - no relevant information found in RAG")
                    metrics.track_cache("skip", "no_information")

                # Track overall query success
                total_time = time.time() - query_start_time
                metrics.track_query(status="success", cache_hit=False)
                metrics.track_query_duration("stream_query_total", total_time)

            except Exception as e:
                logger.error(f"Error in streaming generation: {str(e)}")
                metrics.track_error(type(e).__name__, "stream_generation")
                metrics.track_query(status="error", cache_hit=False)
                yield json.dumps({"type": "error", "data": str(e)}) + "\n"

        return StreamingResponse(generate_stream(), media_type="application/x-ndjson")

    except Exception as e:
        logger.error(f"Error in streaming query: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error processing query: {str(e)}")


@app.get("/cache/stats", tags=["Cache"])
def get_cache_stats():
    """Get cache statistics"""
    if not cache:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Cache not initialized"
        )
    return cache.get_stats()


@app.post("/cache/clear", tags=["Cache"])
def clear_cache():
    """Clear all cache entries"""
    if not cache:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Cache not initialized"
        )
    cache.clear()
    return {"message": "Cache cleared successfully"}


@app.get("/metrics", tags=["Monitoring"])
def get_prometheus_metrics():
    """Get Prometheus metrics"""
    # Update system metrics
    if vector_store:
        metrics.update_vector_store_size(vector_store.size)

    if cache:
        cache_stats = cache.get_stats()
        if cache_stats.get("enabled"):
            metrics.update_cache_size(cache_stats.get("entries", 0))

    return Response(content=metrics.get_metrics(), media_type="text/plain")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "src.api.main:app",
        host=settings.api.host,
        port=settings.api.port,
        reload=settings.api.reload
    )
