"""
Unit tests for FastAPI endpoints.
"""
import pytest
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch
import numpy as np


@pytest.fixture
def mock_rag_pipeline():
    """Create a mock RAG pipeline"""
    pipeline = Mock()
    pipeline.query = Mock(return_value={
        "answer": "This is a test answer.",
        "sources": [
            {"filename": "test.pdf", "chunk_id": "0", "similarity_score": 0.85}
        ],
        "confidence": "high",
        "num_sources": 1
    })
    return pipeline


@pytest.fixture
def mock_vector_store():
    """Create a mock vector store"""
    store = Mock()
    store.size = 10
    store.load = Mock(return_value=True)
    store.save = Mock()
    return store


@pytest.fixture
def mock_embedding_service():
    """Create a mock embedding service"""
    service = Mock()
    service.dimension = 384
    service.embed_batch = Mock(return_value=np.random.rand(5, 384).astype(np.float32))
    return service


@pytest.fixture
def client():
    """Create a test client"""
    # Import here to avoid loading the full app with all dependencies
    from src.api.main import app
    return TestClient(app)


def test_root_endpoint(client):
    """Test the root endpoint"""
    response = client.get("/")
    assert response.status_code == 200
    assert "message" in response.json()
    assert response.json()["message"] == "RAG Chatbot API"


def test_health_endpoint(client, mock_vector_store, mock_embedding_service):
    """Test the health check endpoint"""
    response = client.get("/health")
    assert response.status_code == 200

    data = response.json()
    assert data["status"] == "healthy"
    assert "vector_store_size" in data
    assert "embedding_model" in data
    assert "llm_model" in data


def test_query_endpoint_success(client, mock_rag_pipeline, mock_vector_store):
    """Test successful query endpoint"""
    with patch('src.api.main.rag_pipeline', mock_rag_pipeline), \
         patch('src.api.main.vector_store', mock_vector_store):

        query_data = {
            "question": "What is machine learning?",
            "top_k": 5,
            "include_sources": True
        }

        response = client.post("/query", json=query_data)
        assert response.status_code == 200

        data = response.json()
        assert "answer" in data
        assert "sources" in data
        assert "confidence" in data

        # Verify RAG pipeline was called
        mock_rag_pipeline.query.assert_called_once()


def test_query_endpoint_empty_store():
    """Test query endpoint when vector store is empty"""
    mock_empty_store = Mock()
    mock_empty_store.size = 0

    with patch('src.api.main.rag_pipeline') as mock_pipeline, \
         patch('src.api.main.vector_store', mock_empty_store):

        from src.api.main import app
        client = TestClient(app)

        query_data = {
            "question": "What is AI?",
            "include_sources": True
        }

        response = client.post("/query", json=query_data)
        assert response.status_code == 400
        assert "No documents indexed" in response.json()["detail"]


def test_status_endpoint(client, mock_vector_store, mock_embedding_service):
    """Test the status endpoint"""
    with patch('src.api.main.vector_store', mock_vector_store), \
         patch('src.api.main.embedding_service', mock_embedding_service):

        response = client.get("/status")
        assert response.status_code == 200

        data = response.json()
        assert "num_documents" in data
        assert "num_chunks" in data
        assert "embedding_dimension" in data
        assert data["embedding_dimension"] == 384


def test_query_validation():
    """Test query request validation"""
    from src.api.models import QueryRequest

    # Valid request
    valid_request = QueryRequest(question="What is AI?", include_sources=True)
    assert valid_request.question == "What is AI?"
    assert valid_request.include_sources is True

    # Request with defaults
    default_request = QueryRequest(question="What is AI?")
    assert default_request.include_sources is True
    assert default_request.top_k is None


def test_health_response_model():
    """Test health response model"""
    from src.api.models import HealthResponse

    response = HealthResponse(
        status="healthy",
        vector_store_size=100,
        embedding_model="test-model",
        llm_model="test-llm"
    )

    assert response.status == "healthy"
    assert response.vector_store_size == 100
    assert response.embedding_model == "test-model"
    assert response.llm_model == "test-llm"


def test_query_response_model():
    """Test query response model"""
    from src.api.models import QueryResponse, Source

    response = QueryResponse(
        answer="Test answer",
        sources=[Source(filename="test.pdf", chunk_id="0", similarity_score=0.85)],
        confidence="high",
        num_sources=1
    )

    assert response.answer == "Test answer"
    assert len(response.sources) == 1
    assert response.sources[0].filename == "test.pdf"
    assert response.confidence == "high"
