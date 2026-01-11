# Functional Tests

Functional tests verify end-to-end functionality of the RAG system from a user's perspective.

## Test Files

### `test_caching.py`
**Purpose:** Tests the semantic caching functionality

**Coverage:**
- Cache enable/disable status
- Cache hit rates for identical queries
- Semantic cache for similar queries
- Performance improvements (speedup metrics)
- Cache statistics endpoint

**Expected Results:**
- First query: 3-10s (cache miss)
- Repeated query: <0.1s (cache hit)
- Speedup: 50-137x for cached queries

**Run:**
```bash
python3 tests/functional/test_caching.py
```

---

### `test_new_pdfs.py`
**Purpose:** Tests querying large PDFs with complex content (images, tables, diagrams)

**Coverage:**
- GPT-3 paper queries (6.5MB PDF)
- Vision Transformer paper queries (3.6MB with architecture diagrams)
- ResNet paper queries (800KB with network diagrams)
- Cache performance with large documents
- Response quality from complex documents

**Expected Results:**
- Successfully extracts content from PDFs with images/tables
- Cache provides 80-140x speedup for repeated queries
- Answers include proper citations

**Run:**
```bash
python3 tests/functional/test_new_pdfs.py
```

---

### `test_rag_system.py`
**Purpose:** Comprehensive integration test of the entire RAG system

**Coverage:**
- API health check
- Cache statistics
- Basic factual queries
- Technical/architectural queries
- Comparison queries
- Multi-document queries
- Metrics collection
- Source attribution

**Expected Results:**
- All endpoints respond successfully
- Queries return relevant answers with citations
- Confidence scores calculated correctly
- Metrics properly tracked

**Run:**
```bash
python3 tests/functional/test_rag_system.py
```

---

### `test_streaming.py`
**Purpose:** Tests real-time streaming response functionality

**Coverage:**
- `/query/stream` endpoint with Server-Sent Events (SSE)
- Real-time token-by-token streaming
- Time to first chunk measurement
- Streaming vs regular endpoint comparison
- Cache hit streaming performance
- User experience metrics

**Expected Results:**
- Streaming starts immediately after retrieval
- Cache hits stream almost instantly (<0.5s to first chunk)
- Cache misses stream after retrieval (4-6s to first chunk)
- Responses stream smoothly word-by-word
- Total time similar to regular endpoint but better UX

**Run:**
```bash
python3 tests/functional/test_streaming.py
```

---

## Running All Functional Tests

```bash
# Run all functional tests
pytest tests/functional/ -v

# Run specific test
pytest tests/functional/test_caching.py -v

# Run with coverage
pytest tests/functional/ --cov=src --cov-report=html
```

## Configuration

All tests use configuration from `tests/config.py` which loads:
- `API_URL` - API endpoint (default: http://localhost:8000)
- `CACHE_ENABLED` - Expected cache state (default: true)
- `TEST_TIMEOUT` - Test timeout in seconds (default: 180)
- `EXPECTED_MIN_SPEEDUP` - Minimum cache speedup (default: 5.0x)

## Prerequisites

1. **API must be running:**
   ```bash
   docker-compose up -d
   ```

2. **Documents must be indexed:**
   ```bash
   curl -X POST http://localhost:8000/index
   ```

3. **Python dependencies:**
   ```bash
   pip install requests python-dotenv
   ```

## Troubleshooting

### Cache Not Working
- Check `.env` has `CACHE_ENABLED=true`
- Verify Redis is running: `docker-compose ps redis`
- Check cache stats: `curl http://localhost:8000/cache/stats`

### Connection Errors
- Ensure API is running: `docker-compose ps api`
- Check API logs: `docker logs rag-api`
- Verify port 8000: `curl http://localhost:8000/health`

### Slow Performance
- First queries are slower (cache miss + LLM call)
- Subsequent queries should be <100ms
- Check system resources: `docker stats`
