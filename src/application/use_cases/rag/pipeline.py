"""
RAG Pipeline orchestrating document retrieval and response generation.

Retrieval Strategy:
- Hybrid Search: Combines BM25 (keyword) + semantic (vector) search via RRF
- Re-ranking: Cross-encoder re-ranking for improved precision (optional)
- Query Enhancement: HyDE, expansion, multi-query for better retrieval (optional)
- Top-K: Retrieve top 5 most similar chunks (configurable)
- Similarity Threshold: 0.7 minimum score (filters low-quality matches)

Context Management:
- Token counting with tiktoken for all major models
- Intelligent budget allocation (70% context, 30% generation)
- Context compression and truncation by relevance

Prompt Engineering:
- System prompt establishes role and behavior guidelines
- Few-shot examples for consistent response format
- Context assembly with source attribution
- Explicit instructions for handling ambiguous queries
"""
from typing import List, Dict, Optional
from src.infrastructure.adapters.embeddings.service import EmbeddingService
from src.infrastructure.adapters.vector_stores.stores.faiss import FAISSVectorStore
from src.infrastructure.adapters.llm.providers.client import LLMClient
from src.shared.logging.logger import get_logger
from src.shared.config.settings import settings

logger = get_logger(__name__)

# Import advanced retrieval features
try:
    from src.infrastructure.adapters.vector_stores.hybrid_search import HybridRetriever
    from src.infrastructure.adapters.vector_stores.reranker import CrossEncoderReranker
    from src.infrastructure.adapters.vector_stores.query_enhancer import AdaptiveQueryEnhancer
    from src.infrastructure.adapters.llm.context_manager import ContextManager
    ADVANCED_FEATURES_AVAILABLE = True
except ImportError as e:
    logger.warning(f"Advanced features not available: {e}")
    ADVANCED_FEATURES_AVAILABLE = False


class RAGPipeline:
    """End-to-end RAG pipeline for question answering"""

    SYSTEM_PROMPT = """You are a helpful AI assistant that answers questions based on the provided context from documents.

Your responsibilities:
1. Answer questions using ONLY the information provided in the context
2. If the context doesn't contain enough information, say so clearly
3. Cite specific parts of the context to support your answers
4. Be concise and accurate
5. If the question is ambiguous, ask for clarification
6. Never make up information not present in the context

Format your responses professionally and clearly.

Here are examples of how to respond:

Example 1 - Technical Question:
Question: What is the attention mechanism?
Context: [Source 1: attention_paper.pdf] The attention mechanism allows models to focus on relevant parts of the input when producing output. It computes attention weights to determine importance.
Answer: The attention mechanism is a neural network component that allows models to focus on relevant parts of the input when producing output. It computes attention weights to determine which input elements are most important for each output element [Source 1].

Example 2 - Comparison Question:
Question: What's the difference between REST and GraphQL?
Context: [Source 1: api_guide.txt] REST uses multiple endpoints returning fixed data structures. GraphQL uses a single endpoint where clients specify exactly what data they need.
Answer: The key differences are:
- **Endpoints**: REST uses multiple endpoints for different resources, while GraphQL uses a single endpoint [Source 1]
- **Data Fetching**: REST returns fixed data structures (often over-fetching), while GraphQL lets clients specify exactly what data they need [Source 1]
- **Flexibility**: GraphQL reduces over-fetching and under-fetching by allowing precise data requests [Source 1]

Example 3 - Insufficient Information:
Question: What is the performance of GPT-5?
Context: [Source 1: ai_models.txt] GPT-4 was released in 2023 with improved reasoning capabilities.
Answer: I don't have information about GPT-5 in the provided context. The available information only discusses GPT-4, which was released in 2023 with improved reasoning capabilities [Source 1]. To answer your question about GPT-5, I would need additional documentation.

Example 4 - Multi-Source Answer:
Question: What are the benefits of microservices?
Context: [Source 1: architecture.pdf] Microservices enable independent deployment and scaling. [Source 2: best_practices.txt] They provide fault isolation and technology diversity.
Answer: Microservices offer several key benefits:
- **Independent deployment and scaling**: Each service can be deployed and scaled independently [Source 1]
- **Fault isolation**: Failures in one service don't cascade to others [Source 2]
- **Technology diversity**: Teams can choose different technologies for different services [Source 2]

Follow these patterns in your responses."""

    def __init__(
        self,
        embedding_service: EmbeddingService,
        vector_store: FAISSVectorStore,
        llm_client: LLMClient,
        top_k: int = 5,
        similarity_threshold: float = 0.7,
        enable_hybrid_search: bool = False,
        enable_reranking: bool = False,
        enable_query_enhancement: bool = False,
        enable_context_management: bool = True
    ):
        """
        Initialize RAG pipeline.

        Args:
            embedding_service: Service for generating embeddings
            vector_store: Vector store for similarity search
            llm_client: LLM client for generation
            top_k: Number of documents to retrieve
            similarity_threshold: Minimum similarity score
            enable_hybrid_search: Use hybrid BM25 + semantic search (default: False)
            enable_reranking: Use cross-encoder re-ranking (default: False)
            enable_query_enhancement: Use query enhancement (default: False)
            enable_context_management: Use token counting and budget management (default: True)
        """
        self.embedding_service = embedding_service
        self.vector_store = vector_store
        self.llm_client = llm_client
        self.llm = llm_client  # Alias for evaluators
        self.top_k = top_k
        self.similarity_threshold = similarity_threshold

        # Advanced features flags
        self.enable_hybrid_search = enable_hybrid_search and ADVANCED_FEATURES_AVAILABLE
        self.enable_reranking = enable_reranking and ADVANCED_FEATURES_AVAILABLE
        self.enable_query_enhancement = enable_query_enhancement and ADVANCED_FEATURES_AVAILABLE
        self.enable_context_management = enable_context_management and ADVANCED_FEATURES_AVAILABLE

        # Initialize advanced components
        self.hybrid_retriever = None
        self.reranker = None
        self.query_enhancer = None
        self.context_manager = None

        if ADVANCED_FEATURES_AVAILABLE:
            if self.enable_hybrid_search:
                try:
                    self.hybrid_retriever = HybridRetriever(
                        embedding_service=embedding_service,
                        vector_store=vector_store,
                        bm25_weight=0.3,
                        semantic_weight=0.7
                    )
                    logger.info("Hybrid search enabled (BM25 + Semantic)")
                except Exception as e:
                    logger.warning(f"Failed to initialize hybrid search: {e}")
                    self.enable_hybrid_search = False

            if self.enable_reranking:
                try:
                    self.reranker = CrossEncoderReranker()
                    logger.info("Cross-encoder re-ranking enabled")
                except Exception as e:
                    logger.warning(f"Failed to initialize re-ranker: {e}")
                    self.enable_reranking = False

            if self.enable_query_enhancement:
                try:
                    self.query_enhancer = AdaptiveQueryEnhancer(llm_client=llm_client)
                    logger.info("Query enhancement enabled (HyDE/expansion/multi-query)")
                except Exception as e:
                    logger.warning(f"Failed to initialize query enhancer: {e}")
                    self.enable_query_enhancement = False

            if self.enable_context_management:
                try:
                    model_name = getattr(settings.llm, 'model', 'gpt-4o-mini')
                    self.context_manager = ContextManager(
                        model_name=model_name,
                        generation_tokens=2000
                    )
                    logger.info(f"Context management enabled (model={model_name})")
                except Exception as e:
                    logger.warning(f"Failed to initialize context manager: {e}")
                    self.enable_context_management = False

        logger.info(
            f"Initialized RAG pipeline (top_k={top_k}, "
            f"similarity_threshold={similarity_threshold}, "
            f"hybrid={self.enable_hybrid_search}, "
            f"rerank={self.enable_reranking}, "
            f"query_enhance={self.enable_query_enhancement}, "
            f"context_mgmt={self.enable_context_management})"
        )

    def retrieve(self, query: str) -> List[Dict]:
        """
        Retrieve relevant documents for a query.
        Uses hybrid search, re-ranking, and query enhancement if enabled.

        Args:
            query: User query text

        Returns:
            List of retrieved documents with metadata and scores
        """
        logger.info(f"Retrieving documents for query: '{query[:100]}...'")

        # Step 1: Query enhancement (if enabled)
        enhanced_query = query
        if self.enable_query_enhancement and self.query_enhancer:
            try:
                enhanced_query = self.query_enhancer.enhance_for_retrieval(query)
                logger.debug(f"Enhanced query: '{enhanced_query[:100]}...'")
            except Exception as e:
                logger.warning(f"Query enhancement failed, using original: {e}")
                enhanced_query = query

        # Step 2: Retrieval (hybrid if enabled, otherwise semantic only)
        results = []
        if self.enable_hybrid_search and self.hybrid_retriever:
            try:
                # Use hybrid search (BM25 + semantic with RRF fusion)
                search_results = self.hybrid_retriever.search(
                    query=enhanced_query,
                    top_k=self.top_k * 4 if self.enable_reranking else self.top_k,
                    similarity_threshold=self.similarity_threshold
                )
                # Convert SearchResult objects to dicts
                results = [
                    {
                        'document': r.document,
                        'metadata': r.metadata,
                        'similarity_score': r.score,
                        'rank': r.rank
                    }
                    for r in search_results
                ]
                logger.info(f"Hybrid search retrieved {len(results)} documents")
            except Exception as e:
                logger.warning(f"Hybrid search failed, falling back to semantic: {e}")
                # Fallback to semantic search
                results = self._semantic_search(enhanced_query)
        else:
            # Standard semantic search
            results = self._semantic_search(enhanced_query)

        # Step 3: Re-ranking (if enabled)
        if self.enable_reranking and self.reranker and results:
            try:
                reranked = self.reranker.rerank(
                    query=enhanced_query,
                    documents=results,
                    top_k=self.top_k
                )
                logger.info(f"Re-ranked to top {len(reranked)} documents")
                results = reranked
            except Exception as e:
                logger.warning(f"Re-ranking failed, using original ranking: {e}")
                results = results[:self.top_k]
        else:
            # Limit to top_k if no re-ranking
            results = results[:self.top_k]

        logger.info(f"Retrieved {len(results)} relevant documents (final)")
        return results

    def _semantic_search(self, query: str) -> List[Dict]:
        """Perform standard semantic search using vector store."""
        query_embedding = self.embedding_service.embed_text(query)
        results = self.vector_store.search(
            query_embedding=query_embedding,
            top_k=self.top_k * 4 if self.enable_reranking else self.top_k,
            similarity_threshold=self.similarity_threshold
        )
        logger.info(f"Semantic search retrieved {len(results)} documents")
        return results

    def generate_response(
        self,
        query: str,
        retrieved_docs: List[Dict],
        include_sources: bool = True
    ) -> Dict:
        """
        Generate a response using retrieved documents.

        Args:
            query: User query
            retrieved_docs: List of retrieved documents
            include_sources: Whether to include source citations

        Returns:
            Dictionary containing answer and metadata
        """
        if not retrieved_docs:
            return {
                "answer": """I couldn't find relevant information in the indexed documents to answer your question.

**This could mean:**
- The topic isn't covered in the current document collection
- Try rephrasing your question with different keywords
- The question might be too specific or too general

**What you can do:**
- Ask about topics related to the indexed documents
- Try a broader or more specific question
- Check what documents are available in the knowledge base

Type 'help' or 'hi' to see what I can do!""",
                "sources": [],
                "confidence": "low",
                "num_sources": 0
            }

        # Build context from retrieved documents (with query for token management)
        context = self._build_context(retrieved_docs, query)

        # Build prompt
        prompt = self._build_prompt(query, context)

        # Generate response
        logger.info("Generating response from LLM")
        answer = self.llm_client.generate(
            prompt=prompt,
            system_prompt=self.SYSTEM_PROMPT
        )

        # Extract sources
        sources = []
        if include_sources:
            sources = self._extract_sources(retrieved_docs)

        # Assess confidence based on similarity scores
        avg_similarity = sum(doc["similarity_score"] for doc in retrieved_docs) / len(retrieved_docs)
        confidence = self._assess_confidence(avg_similarity, len(retrieved_docs))

        return {
            "answer": answer,
            "sources": sources,
            "confidence": confidence,
            "num_sources": len(retrieved_docs)
        }

    def query(
        self,
        query: str,
        include_sources: bool = True
    ) -> Dict:
        """
        End-to-end query processing.

        Args:
            query: User query
            include_sources: Whether to include source citations

        Returns:
            Dictionary with answer and metadata
        """
        logger.info(f"Processing query: '{query[:100]}...'")

        # Check if query is a greeting or general conversation first
        if self._is_greeting(query):
            logger.info("Detected greeting query, returning introduction")
            return self._get_greeting_response()

        # Guardrail: Check query validity
        if not self._is_valid_query(query):
            return {
                "answer": "Please provide a more specific question. Your query appears to be too short or unclear.",
                "sources": [],
                "confidence": "low",
                "num_sources": 0
            }

        # Retrieve relevant documents
        retrieved_docs = self.retrieve(query)

        # Generate response
        response = self.generate_response(query, retrieved_docs, include_sources)

        logger.info(f"Query processed successfully (confidence: {response['confidence']})")
        return response

    def _build_context(self, retrieved_docs: List[Dict], query: str = "") -> str:
        """
        Build context string from retrieved documents.
        Uses context management for token budget if enabled.

        Args:
            retrieved_docs: Retrieved documents
            query: User query (for context management)

        Returns:
            Context string
        """
        # Use context manager if enabled
        if self.enable_context_management and self.context_manager:
            try:
                context = self.context_manager.build_context(
                    documents=retrieved_docs,
                    system_prompt=self.SYSTEM_PROMPT,
                    user_query=query
                )
                logger.info(f"Built context with context manager (tokens managed)")
                return context
            except Exception as e:
                logger.warning(f"Context management failed, using standard build: {e}")

        # Standard context building
        context_parts = []
        for idx, doc in enumerate(retrieved_docs, 1):
            metadata = doc.get("metadata", {})
            filename = metadata.get("filename", "Unknown")
            chunk_id = metadata.get("chunk_id", "?")

            # Get document content
            document = doc.get('document')
            if hasattr(document, 'content'):
                content = document.content
            else:
                content = str(document)

            context_parts.append(
                f"[Source {idx}: {filename}, Chunk {chunk_id}]\n"
                f"{content}\n"
            )

        return "\n".join(context_parts)

    def _build_prompt(self, query: str, context: str) -> str:
        """Build the final prompt for the LLM"""
        prompt = f"""Based on the following context from documents, please answer the question.

Context:
{context}

Question: {query}

Answer (be specific and cite sources):"""

        return prompt

    def _extract_sources(self, retrieved_docs: List[Dict]) -> List[Dict]:
        """Extract source information from retrieved documents"""
        sources = []
        for doc in retrieved_docs:
            metadata = doc.get("metadata", {})
            sources.append({
                "filename": metadata.get("filename", "Unknown"),
                "chunk_id": metadata.get("chunk_id", "?"),
                "similarity_score": doc.get("similarity_score", 0.0)
            })
        return sources

    def _assess_confidence(self, avg_similarity: float, num_docs: int) -> str:
        """
        Assess confidence level based on retrieval metrics.

        Thresholds calibrated for sentence-transformers embeddings
        and configurable via settings.
        """
        high_threshold = settings.rag.confidence_high_threshold
        medium_threshold = settings.rag.confidence_medium_threshold
        min_sources_high = settings.rag.confidence_min_sources_high
        min_sources_medium = settings.rag.confidence_min_sources_medium

        if avg_similarity >= high_threshold and num_docs >= min_sources_high:
            return "high"
        elif avg_similarity >= medium_threshold and num_docs >= min_sources_medium:
            return "medium"
        else:
            return "low"

    def _is_valid_query(self, query: str) -> bool:
        """Validate query before processing"""
        if not query or not query.strip():
            return False
        if len(query.strip()) < 3:
            return False
        return True

    def _is_greeting(self, query: str) -> bool:
        """Detect if query is a greeting or general conversation"""
        greetings = [
            'hi', 'hello', 'hey', 'greetings', 'good morning', 'good afternoon',
            'good evening', 'what can you do', 'who are you', 'what are you',
            'help', 'how do you work', 'what is this', 'introduce yourself'
        ]
        query_lower = query.lower().strip()

        # Check for exact matches or if query starts with greeting
        return any(query_lower == g or query_lower.startswith(g) for g in greetings)

    def _get_greeting_response(self) -> Dict:
        """Generate a friendly greeting response with system capabilities"""
        num_documents = self.vector_store.size if hasattr(self.vector_store, 'size') else 0

        greeting_text = f"""Hello! 👋 I'm your AI Document Assistant powered by RAG (Retrieval-Augmented Generation).

**What I can do:**
- 📚 Answer questions based on {num_documents} indexed document chunks
- 🔍 Search through your documents to find relevant information
- 💡 Provide context-aware answers with source citations
- ⚡ Use semantic caching for faster repeated queries
- 📊 Assess confidence levels based on retrieval quality

**How to use me:**
1. Ask me questions about the documents in the knowledge base
2. I'll search for relevant information and provide accurate answers
3. I'll show you the sources I used (with similarity scores)
4. If I can't find relevant information, I'll let you know

**Example questions you can ask:**
- "What is retrieval-augmented generation?"
- "Explain how transformers work"
- "What are the best practices for Python development?"
- "Compare different AI models"

**Tips for best results:**
- Be specific in your questions
- Ask one question at a time
- Rephrase if you don't get the answer you're looking for

Try asking me something about the documents! 🚀"""

        return {
            "answer": greeting_text,
            "sources": [],
            "confidence": "high",
            "num_sources": 0
        }
