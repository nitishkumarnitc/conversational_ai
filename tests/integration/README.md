# Integration Tests

Integration tests verify that multiple components work together correctly with real dependencies.

## Test Files

### `test_end_to_end.py`
**Purpose:** End-to-end integration test of the complete RAG workflow

**Coverage:**
- Document ingestion pipeline
- Embedding generation and storage
- Query processing through full pipeline
- LLM integration
- Response validation
- Cache integration
- Multiple document types (PDF, TXT, DOCX)
- Real vector store operations
- Actual API calls (if running)

**Test Scenarios:**
1. Load documents from disk
2. Generate embeddings
3. Store in vector database
4. Query with real question
5. Retrieve relevant documents
6. Generate LLM response
7. Validate answer quality
8. Check source citations

---

## Running Integration Tests

```bash
# Run all integration tests
pytest tests/integration/ -v

# Run with real services (requires Docker)
pytest tests/integration/ -v --integration

# Run with coverage
pytest tests/integration/ --cov=src --cov-report=html
```

## Prerequisites

### For Local Integration Tests:
```bash
pip install pytest pytest-cov
```

### For Full Integration Tests with Services:
```bash
# Start all services
docker-compose up -d

# Wait for services to be ready
sleep 30

# Run tests
pytest tests/integration/ -v
```

## Environment Setup

Integration tests may require:
- Running Docker containers (API, Redis, Postgres)
- Environment variables from `.env`
- Test data in `data/documents/`
- Valid API keys (OpenAI or Anthropic)

## Test Data

Integration tests use real documents from:
```
data/documents/
├── attention_is_all_you_need.pdf
├── bert_paper.pdf
├── gpt3_paper.pdf
├── vit_paper.pdf
└── resnet_paper.pdf
```

## Expected Behavior

Integration tests:
- Take longer to run (30-120 seconds)
- Use real external services
- Perform actual embeddings
- Make real LLM API calls (may incur costs)
- Validate end-to-end functionality

## Troubleshooting

### Services Not Available
```bash
docker-compose ps
docker logs rag-api
docker logs rag-redis
```

### API Key Issues
Check `.env` file:
```bash
OPENAI_API_KEY=sk-...
# or
ANTHROPIC_API_KEY=sk-ant-...
```

### Test Data Missing
```bash
ls data/documents/
# Should show PDF files
```

## Markers

```bash
# Skip slow integration tests
pytest tests/integration/ -m "not slow"

# Run only integration tests
pytest -m integration
```
