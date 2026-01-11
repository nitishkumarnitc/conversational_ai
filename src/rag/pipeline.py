"""
RAG Pipeline orchestrating document retrieval and response generation.

Retrieval Strategy:
- Top-K: Retrieve top 5 most similar chunks (configurable)
- Similarity Threshold: 0.7 minimum score (filters low-quality matches)
- Re-ranking: Optional (currently disabled, can add cross-encoder)

Prompt Engineering:
- System prompt establishes role and behavior guidelines
- Few-shot examples for consistent response format
- Context assembly with source attribution
- Explicit instructions for handling ambiguous queries
"""
from typing import List, Dict, Optional
from src.embeddings.embedding_service import EmbeddingService
from src.vector_store.faiss_store import FAISSVectorStore
from src.rag.llm_client import LLMClient
from src.utils.logger import get_logger
from src.config.settings import settings

logger = get_logger(__name__)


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

Format your responses professionally and clearly."""

    def __init__(
        self,
        embedding_service: EmbeddingService,
        vector_store: FAISSVectorStore,
        llm_client: LLMClient,
        top_k: int = 5,
        similarity_threshold: float = 0.7
    ):
        """
        Initialize RAG pipeline.

        Args:
            embedding_service: Service for generating embeddings
            vector_store: Vector store for similarity search
            llm_client: LLM client for generation
            top_k: Number of documents to retrieve
            similarity_threshold: Minimum similarity score
        """
        self.embedding_service = embedding_service
        self.vector_store = vector_store
        self.llm_client = llm_client
        self.top_k = top_k
        self.similarity_threshold = similarity_threshold

        logger.info(
            f"Initialized RAG pipeline (top_k={top_k}, "
            f"similarity_threshold={similarity_threshold})"
        )

    def retrieve(self, query: str) -> List[Dict]:
        """
        Retrieve relevant documents for a query.

        Args:
            query: User query text

        Returns:
            List of retrieved documents with metadata and scores
        """
        logger.info(f"Retrieving documents for query: '{query[:100]}...'")

        # Generate query embedding
        query_embedding = self.embedding_service.embed_text(query)

        # Search vector store
        results = self.vector_store.search(
            query_embedding=query_embedding,
            top_k=self.top_k,
            similarity_threshold=self.similarity_threshold
        )

        logger.info(f"Retrieved {len(results)} relevant documents")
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
                "answer": "I couldn't find relevant information in the documents to answer your question. "
                          "Please try rephrasing your question or ask about a different topic.",
                "sources": [],
                "confidence": "low"
            }

        # Build context from retrieved documents
        context = self._build_context(retrieved_docs)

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

        # Guardrail: Check query validity
        if not self._is_valid_query(query):
            return {
                "answer": "Please provide a more specific question. Your query appears to be too short or unclear.",
                "sources": [],
                "confidence": "low"
            }

        # Retrieve relevant documents
        retrieved_docs = self.retrieve(query)

        # Generate response
        response = self.generate_response(query, retrieved_docs, include_sources)

        logger.info(f"Query processed successfully (confidence: {response['confidence']})")
        return response

    def _build_context(self, retrieved_docs: List[Dict]) -> str:
        """Build context string from retrieved documents"""
        context_parts = []

        for idx, doc in enumerate(retrieved_docs, 1):
            metadata = doc.get("metadata", {})
            filename = metadata.get("filename", "Unknown")
            chunk_id = metadata.get("chunk_id", "?")

            context_parts.append(
                f"[Source {idx}: {filename}, Chunk {chunk_id}]\n"
                f"{doc['document']}\n"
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
