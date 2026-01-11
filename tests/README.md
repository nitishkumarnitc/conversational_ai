# RAG System Test Suite

Comprehensive test suite for the RAG (Retrieval-Augmented Generation) system with proper organization and environment configuration.

## 📁 Test Structure

```
tests/
├── config.py                    # Central configuration with env vars
├── README.md                    # This file
│
├── functional/                  # Functional/E2E tests (user-facing)
│   ├── test_caching.py         # Cache functionality tests
│   ├── test_new_pdfs.py        # Large PDF with images/tables
│   ├── test_rag_system.py      # Comprehensive system tests
│   └── README.md               # Functional tests documentation
│
├── integration/                 # Integration tests (component interaction)
│   ├── test_end_to_end.py      # Full pipeline integration
│   └── README.md               # Integration tests documentation
│
└── unit/                        # Unit tests (isolated components)
    ├── test_document_loader.py
    ├── test_embedding_service.py
    ├── test_vector_store.py
    ├── test_rag_pipeline.py
    ├── test_advanced_retrieval.py
    ├── test_api.py
    └── README.md               # Unit tests documentation
```

## 🎯 Test Categories

### Functional Tests (`functional/`)
- **Purpose:** Verify end-to-end functionality from user perspective
- **Dependencies:** Requires running API and services
- **Speed:** Fast to moderate (1-30s per test)
- **Examples:** Caching, PDF queries, complete workflows

[📖 See functional/README.md for details](functional/README.md)

### Integration Tests (`integration/`)
- **Purpose:** Test multiple components working together
- **Dependencies:** May require real services and external APIs
- **Speed:** Moderate to slow (30-120s per test)
- **Examples:** Full RAG pipeline, document ingestion

[📖 See integration/README.md for details](integration/README.md)

### Unit Tests (`unit/`)
- **Purpose:** Test individual components in isolation
- **Dependencies:** Minimal, uses mocking
- **Speed:** Fast (<1s per test)
- **Examples:** Embedding service, vector store, document loader

[📖 See unit/README.md for details](unit/README.md)

## 🔧 Configuration

All tests use `tests/config.py` which loads environment variables from `.env`:

```python
API_URL                        # API endpoint (default: http://localhost:8000)
CACHE_ENABLED                  # Cache state (default: true)
CACHE_TTL                      # Cache TTL seconds (default: 3600)
CACHE_SIMILARITY_THRESHOLD     # Similarity threshold (default: 0.95)
TEST_TIMEOUT                   # Test timeout (default: 180)
TEST_RETRY_ATTEMPTS            # Retry attempts (default: 3)
EXPECTED_MIN_SPEEDUP           # Min cache speedup (default: 5.0)
```

## 🚀 Running Tests

### Run All Tests
```bash
pytest tests/ -v
```

### Run by Category
```bash
# Functional tests
pytest tests/functional/ -v

# Integration tests
pytest tests/integration/ -v

# Unit tests
pytest tests/unit/ -v
```

### Run Specific Test File
```bash
python3 tests/functional/test_caching.py
pytest tests/unit/test_embedding_service.py -v
```

### Run with Coverage
```bash
pytest tests/ --cov=src --cov-report=html
```

### Run with Markers
```bash
# Skip slow tests
pytest tests/ -m "not slow"

# Run only unit tests
pytest tests/ -m unit

# Run only integration tests
pytest tests/ -m integration
```

## 📋 Prerequisites

### Minimum Requirements
```bash
pip install pytest pytest-cov pytest-mock requests python-dotenv
```

### For Functional & Integration Tests
```bash
# Start services
docker-compose up -d

# Wait for startup
sleep 30

# Verify health
curl http://localhost:8000/health

# Index documents
curl -X POST http://localhost:8000/index
```

### Environment Variables
Ensure `.env` file exists with:
```bash
# LLM Configuration
OPENAI_API_KEY=sk-...
# or
ANTHROPIC_API_KEY=sk-ant-...

# API Configuration
API_HOST=localhost
API_PORT=8000

# Cache Configuration
CACHE_ENABLED=true
REDIS_URL=redis://redis:6379
CACHE_TTL=3600
```

## 📊 Expected Results

### Functional Tests
| Test | Expected Time | Expected Result |
|------|--------------|-----------------|
| Cache (first) | 3-10s | Cache miss, full pipeline |
| Cache (repeat) | <0.1s | Cache hit, instant |
| PDF Query | 2-5s | Answer with citations |
| RAG System | 5-30s | All checks pass |

### Performance Metrics
- **Cache Speedup:** 50-137x for cached queries
- **Documents Indexed:** 11 (1,257 chunks)
- **Cache Hit Rate:** 40-60% typical
- **Query Latency:** <100ms (cached), 3-10s (uncached)

## 🐛 Troubleshooting

### Tests Fail to Connect
```bash
# Check services
docker-compose ps

# Check API logs
docker logs rag-api

# Test connectivity
curl http://localhost:8000/health
```

### Cache Issues
```bash
# Check cache status
curl http://localhost:8000/cache/stats

# Verify Redis
docker logs rag-redis

# Check env vars
docker-compose exec api env | grep CACHE
```

### Slow Performance
```bash
# Check resources
docker stats

# Check API logs for errors
docker logs rag-api --tail 100

# Verify indexes loaded
curl http://localhost:8000/health | jq '.vector_store_size'
```

### Import Errors
```bash
# Ensure tests directory in Python path
export PYTHONPATH=/Users/nitishkumar/Documents/conversestional_ai:$PYTHONPATH

# Or run from project root
cd /Users/nitishkumar/Documents/conversestional_ai
python3 -m pytest tests/
```

## ✅ Best Practices

1. **Run unit tests first** - Fast feedback on component issues
2. **Use markers** - Tag tests as `@pytest.mark.slow` or `@pytest.mark.integration`
3. **Clean state** - Clear cache between test runs if needed
4. **Check logs** - Review Docker logs when tests fail
5. **Mock external calls** - Use mocking in unit tests to avoid API costs
6. **Parallel execution** - Use `pytest -n auto` for faster runs (requires pytest-xdist)

## 📝 Writing New Tests

### Functional Test Template
```python
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import requests
from tests.config import API_URL

def test_my_feature():
    response = requests.get(f"{API_URL}/endpoint")
    assert response.status_code == 200
```

### Unit Test Template
```python
import pytest
from unittest.mock import Mock
from src.component import MyComponent

def test_component_function():
    component = MyComponent()
    result = component.function()
    assert result == expected_value
```

## 📈 CI/CD Integration

```yaml
# .github/workflows/tests.yml
- name: Run tests
  run: |
    pytest tests/unit/ -v
    pytest tests/integration/ -v --ignore=tests/integration/test_slow.py
    pytest tests/functional/ -v -m "not slow"
```

## 🔗 Related Documentation

- [Main README](../README.md) - Project overview
- [API Documentation](../docs/API.md) - API endpoints
- [Development Guide](../docs/DEVELOPMENT.md) - Setup instructions
- [Evaluation Report](../EVALUATION.md) - System performance metrics
