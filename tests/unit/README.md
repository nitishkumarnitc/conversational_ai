# Unit Tests

Unit tests verify individual components in isolation with mocked dependencies.

## Test Files

### `test_document_loader.py`
**Purpose:** Tests document loading functionality

**Coverage:**
- Loading PDF files
- Loading text files
- Loading DOCX files
- Document metadata extraction
- Error handling for invalid files

---

### `test_embedding_service.py`
**Purpose:** Tests embedding generation service

**Coverage:**
- Single text embedding generation
- Batch embedding generation
- Embedding dimensions
- Model initialization
- Error handling

---

### `test_vector_store.py`
**Purpose:** Tests FAISS vector store operations

**Coverage:**
- Adding documents to vector store
- Searching for similar documents
- Saving and loading index
- Clearing vector store
- Metadata management

---

### `test_rag_pipeline.py`
**Purpose:** Tests RAG pipeline components

**Coverage:**
- Document retrieval
- Context building
- Response generation
- Query processing
- Confidence scoring

---

### `test_advanced_retrieval.py`
**Purpose:** Tests advanced retrieval features

**Coverage:**
- Hybrid search (BM25 + semantic)
- Cross-encoder re-ranking
- Query enhancement (HyDE, expansion)
- Context window management
- Multi-query retrieval

---

### `test_api.py`
**Purpose:** Tests API endpoints

**Coverage:**
- Health endpoint
- Query endpoint
- Metrics endpoint
- Cache stats endpoint
- Index endpoint

---

## Running Unit Tests

```bash
# Run all unit tests
pytest tests/unit/ -v

# Run specific test file
pytest tests/unit/test_embedding_service.py -v

# Run with coverage
pytest tests/unit/ --cov=src --cov-report=html

# Run specific test function
pytest tests/unit/test_rag_pipeline.py::test_query_processing -v
```

## Markers

Unit tests support pytest markers:

```bash
# Run only fast tests
pytest tests/unit/ -m "not slow"

# Run only unit tests
pytest tests/unit/ -m unit
```

## Mocking

Unit tests use mocking to isolate components:
- Mock LLM responses
- Mock embedding generation
- Mock vector store operations
- Mock HTTP requests

## Prerequisites

```bash
pip install pytest pytest-cov pytest-mock
```

## Writing New Unit Tests

1. Create test file: `test_<component>.py`
2. Import component to test
3. Use fixtures for setup/teardown
4. Mock external dependencies
5. Assert expected behavior

Example:
```python
import pytest
from unittest.mock import Mock
from src.embeddings.embedding_service import EmbeddingService

def test_embed_single_text():
    service = EmbeddingService()
    embedding = service.embed("test text")
    assert len(embedding) == 384  # Expected dimension
```
