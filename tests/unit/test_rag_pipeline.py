"""
Unit tests for RAG pipeline.
"""
import pytest
from unittest.mock import Mock, MagicMock
import numpy as np
from src.rag.pipeline import RAGPipeline


@pytest.fixture
def mock_embedding_service():
    """Create a mock embedding service"""
    service = Mock()
    service.embed_text = Mock(return_value=np.random.rand(384).astype(np.float32))
    service.dimension = 384
    return service


@pytest.fixture
def mock_vector_store():
    """Create a mock vector store"""
    store = Mock()
    store.search = Mock(return_value=[
        {
            "document": "This is a test document about AI.",
            "metadata": {"filename": "test.pdf", "chunk_id": 0},
            "similarity_score": 0.85
        },
        {
            "document": "Another relevant document.",
            "metadata": {"filename": "test2.pdf", "chunk_id": 1},
            "similarity_score": 0.75
        }
    ])
    return store


@pytest.fixture
def mock_llm_client():
    """Create a mock LLM client"""
    client = Mock()
    client.generate = Mock(return_value="This is a generated answer based on the context.")
    return client


@pytest.fixture
def rag_pipeline(mock_embedding_service, mock_vector_store, mock_llm_client):
    """Create a RAG pipeline with mocked dependencies"""
    return RAGPipeline(
        embedding_service=mock_embedding_service,
        vector_store=mock_vector_store,
        llm_client=mock_llm_client,
        top_k=5,
        similarity_threshold=0.7
    )


def test_rag_pipeline_initialization(rag_pipeline):
    """Test RAG pipeline initialization"""
    assert rag_pipeline is not None
    assert rag_pipeline.top_k == 5
    assert rag_pipeline.similarity_threshold == 0.7


def test_retrieve_documents(rag_pipeline, mock_embedding_service, mock_vector_store):
    """Test document retrieval"""
    query = "What is AI?"
    results = rag_pipeline.retrieve(query)

    # Verify embedding service was called
    mock_embedding_service.embed_text.assert_called_once_with(query)

    # Verify vector store search was called
    mock_vector_store.search.assert_called_once()

    # Verify results
    assert len(results) == 2
    assert all("document" in r for r in results)
    assert all("similarity_score" in r for r in results)


def test_generate_response_with_documents(rag_pipeline, mock_llm_client):
    """Test response generation with retrieved documents"""
    query = "What is AI?"
    retrieved_docs = [
        {
            "document": "AI is artificial intelligence.",
            "metadata": {"filename": "test.pdf", "chunk_id": 0},
            "similarity_score": 0.9
        }
    ]

    response = rag_pipeline.generate_response(query, retrieved_docs, include_sources=True)

    # Verify LLM was called
    mock_llm_client.generate.assert_called_once()

    # Verify response structure
    assert "answer" in response
    assert "sources" in response
    assert "confidence" in response
    assert len(response["sources"]) == 1


def test_generate_response_no_documents(rag_pipeline):
    """Test response generation when no documents are found"""
    query = "What is AI?"
    retrieved_docs = []

    response = rag_pipeline.generate_response(query, retrieved_docs)

    assert "answer" in response
    assert "couldn't find relevant information" in response["answer"].lower()
    assert response["confidence"] == "low"


def test_end_to_end_query(rag_pipeline, mock_embedding_service, mock_vector_store, mock_llm_client):
    """Test end-to-end query processing"""
    query = "What is machine learning?"

    response = rag_pipeline.query(query, include_sources=True)

    # Verify all components were called
    mock_embedding_service.embed_text.assert_called()
    mock_vector_store.search.assert_called()
    mock_llm_client.generate.assert_called()

    # Verify response structure
    assert "answer" in response
    assert "sources" in response
    assert "confidence" in response


def test_query_validation_empty(rag_pipeline):
    """Test query validation for empty queries"""
    response = rag_pipeline.query("")

    assert "answer" in response
    assert "more specific question" in response["answer"].lower()
    assert response["confidence"] == "low"


def test_query_validation_too_short(rag_pipeline):
    """Test query validation for very short queries"""
    response = rag_pipeline.query("AI")

    assert "answer" in response
    assert response["confidence"] == "low"


def test_confidence_assessment_high(rag_pipeline):
    """Test confidence assessment for high-quality retrieval"""
    # High: ≥0.55 similarity with ≥3 sources
    confidence = rag_pipeline._assess_confidence(avg_similarity=0.60, num_docs=5)
    assert confidence == "high"


def test_confidence_assessment_medium(rag_pipeline):
    """Test confidence assessment for medium-quality retrieval"""
    # Medium: ≥0.45 similarity with ≥2 sources
    confidence = rag_pipeline._assess_confidence(avg_similarity=0.50, num_docs=2)
    assert confidence == "medium"


def test_confidence_assessment_low(rag_pipeline):
    """Test confidence assessment for low-quality retrieval"""
    # Low: Below medium thresholds
    confidence = rag_pipeline._assess_confidence(avg_similarity=0.40, num_docs=1)
    assert confidence == "low"


def test_build_context(rag_pipeline):
    """Test context building from retrieved documents"""
    retrieved_docs = [
        {
            "document": "Document 1 content",
            "metadata": {"filename": "test1.pdf", "chunk_id": 0},
            "similarity_score": 0.9
        },
        {
            "document": "Document 2 content",
            "metadata": {"filename": "test2.pdf", "chunk_id": 1},
            "similarity_score": 0.8
        }
    ]

    context = rag_pipeline._build_context(retrieved_docs)

    assert "Document 1 content" in context
    assert "Document 2 content" in context
    assert "test1.pdf" in context
    assert "test2.pdf" in context


def test_extract_sources(rag_pipeline):
    """Test source extraction from retrieved documents"""
    retrieved_docs = [
        {
            "document": "Content",
            "metadata": {"filename": "test.pdf", "chunk_id": 0},
            "similarity_score": 0.85
        }
    ]

    sources = rag_pipeline._extract_sources(retrieved_docs)

    assert len(sources) == 1
    assert sources[0]["filename"] == "test.pdf"
    assert sources[0]["chunk_id"] == 0
    assert sources[0]["similarity_score"] == 0.85
