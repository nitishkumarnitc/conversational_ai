# Low-Level Design (LLD) - RAG Conversational AI System

## Table of Contents
1. [Module Architecture](#1-module-architecture)
2. [Class Diagrams](#2-class-diagrams)
3. [Sequence Diagrams](#3-sequence-diagrams)
4. [Data Models](#4-data-models)
5. [API Specifications](#5-api-specifications)
6. [Database Schema](#6-database-schema)
7. [Algorithms](#7-algorithms)

---

## 1. Module Architecture

### 1.1 Project Structure

```
conversestional_ai/
├── src/
│   ├── core/                          # Core domain and shared components
│   │   ├── domain/                    # Domain models and protocols
│   │   │   └── protocols.py           # Abstract interfaces
│   │   ├── shared/                    # Shared utilities
│   │   │   └── logger.py              # Centralized logging
│   │   └── config/                    # Configuration management
│   │       └── settings.py            # Pydantic settings
│   │
│   ├── features/                      # Feature modules (plugin architecture)
│   │   ├── document_processing/       # Document loading and parsing
│   │   │   ├── loader.py
│   │   │   ├── chunker.py
│   │   │   ├── context_aware_chunker.py
│   │   │   └── enhanced_loader.py
│   │   ├── embeddings/                # Embedding generation
│   │   │   ├── service.py
│   │   │   └── providers/             # Embedding provider plugins
│   │   ├── vector_search/             # Vector similarity search
│   │   │   ├── stores/                # Vector store implementations
│   │   │   │   └── faiss.py
│   │   │   └── hybrid_search.py
│   │   ├── llm/                       # LLM interaction
│   │   │   └── providers/             # LLM provider plugins
│   │   │       └── client.py
│   │   ├── rag/                       # RAG pipeline orchestration
│   │   │   └── pipeline.py
│   │   ├── caching/                   # Semantic caching
│   │   │   └── semantic_cache.py
│   │   └── question_generation/       # Dynamic question generation
│   │       └── generator.py
│   │
│   ├── integrations/                  # External service integrations
│   │   └── observability/             # Metrics and tracing
│   │       ├── metrics.py
│   │       └── tracer.py
│   │
│   ├── api/                           # FastAPI REST API
│   │   ├── main.py
│   │   ├── routes/
│   │   └── schemas/
│   │       └── models.py
│   │
│   ├── ui/                            # Streamlit web interface
│   │   └── app.py
│   │
│   └── evaluation/                    # Evaluation framework
│       └── evaluator.py
│
├── tests/                     # Test suites
│   ├── unit/                  # Unit tests
│   └── integration/           # Integration tests
├── data/                      # Data storage
│   ├── documents/             # Source documents
│   └── vector_db/             # FAISS index & metadata
├── config/                    # External configuration
│   ├── clickhouse/            # ClickHouse config
│   └── prometheus.yml         # Prometheus config
├── docs/                      # Documentation
│   ├── HLD.md                 # High-level design
│   ├── LLD.md                 # Low-level design (this file)
│   └── *.md                   # Feature-specific guides
├── scripts/                   # Utility scripts
│   ├── init_index.py          # Document indexing
│   └── run_evaluation.py      # Evaluation runner
├── docker-compose.yml         # Container orchestration
├── Dockerfile                 # Container image
├── requirements.txt           # Python dependencies
└── .env                       # Environment variables
```

**Architecture Principles:**
- **Feature-Based**: Each feature is self-contained (document_processing, embeddings, llm, etc.)
- **Plugin Architecture**: Easy to add new providers (stores/, providers/ subdirectories)
- **Clean Architecture**: Core domain → Features → Integrations → API/UI layers
- **Dependency Inversion**: Features depend on protocols (abstractions), not concrete implementations

---

## 2. Class Diagrams

### 2.1 RAG Pipeline Module

```
┌─────────────────────────────────────────────────────────────┐
│                        RAGPipeline                           │
├─────────────────────────────────────────────────────────────┤
│ - embedding_service: EmbeddingService                        │
│ - vector_store: FAISSVectorStore                             │
│ - llm_client: LLMClient                                      │
│ - top_k: int = 5                                             │
│ - similarity_threshold: float = 0.3                          │
│ - SYSTEM_PROMPT: str (class constant)                        │
├─────────────────────────────────────────────────────────────┤
│ + __init__(embedding_service, vector_store, llm_client)     │
│ + query(query: str, include_sources: bool) -> Dict          │
│ + retrieve(query: str) -> List[Dict]                        │
│ + generate_response(query, retrieved_docs) -> Dict          │
│ - _build_context(retrieved_docs: List[Dict]) -> str         │
│ - _build_prompt(query: str, context: str) -> str            │
│ - _extract_sources(retrieved_docs) -> List[Dict]            │
│ - _assess_confidence(avg_sim: float, num_docs: int) -> str  │
│ - _is_valid_query(query: str) -> bool                       │
│ - _is_greeting(query: str) -> bool                          │
│ - _get_greeting_response() -> Dict                          │
└─────────────────────────────────────────────────────────────┘
           │                    │                    │
           │ uses               │ uses               │ uses
           ▼                    ▼                    ▼
┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐
│EmbeddingService  │  │FAISSVectorStore  │  │   LLMClient      │
├──────────────────┤  ├──────────────────┤  ├──────────────────┤
│- model: SentenceTransformer│- dimension: int  │- llm: BaseChatModel│
│- dimension: int  │  │- index: faiss.Index│- provider: str    │
│                  │  │- documents: List │  │- model: str      │
├──────────────────┤  ├──────────────────┤  ├──────────────────┤
│+ embed_text()    │  │+ add_documents() │  │+ generate()      │
│+ embed_batch()   │  │+ search()        │  │+ generate_stream()│
└──────────────────┘  │+ save()          │  └──────────────────┘
                      │+ load()          │
                      │+ clear()         │
                      └──────────────────┘
```

### 2.2 Document Processing Module

```
┌─────────────────────────────────────────────────────────────┐
│                      DocumentLoader                          │
├─────────────────────────────────────────────────────────────┤
│ - supported_extensions: Set[str] = {'.pdf', '.txt', '.docx'}│
├─────────────────────────────────────────────────────────────┤
│ + load_document(file_path: Path) -> Document                │
│ + load_directory(directory_path: Path) -> List[Document]    │
│ - _load_pdf(file_path: Path) -> Document                    │
│ - _load_txt(file_path: Path) -> Document                    │
│ - _load_docx(file_path: Path) -> Document                   │
└─────────────────────────────────────────────────────────────┘
                           │
                           │ extends
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                   EnhancedDocumentLoader                     │
├─────────────────────────────────────────────────────────────┤
│ - extract_images: bool = True                                │
│ - image_context_window: int = 500                            │
├─────────────────────────────────────────────────────────────┤
│ + load_pdf_with_images(file_path) -> (Document, List[Image])│
│ + load_document_enhanced(file_path) -> Dict                 │
│ - _extract_image_context(page_text, img_index) -> Tuple     │
│ - _extract_caption(context_after: str) -> Optional[str]     │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│                      DocumentChunker                         │
├─────────────────────────────────────────────────────────────┤
│ - chunk_size: int = 512                                      │
│ - chunk_overlap: int = 50                                    │
├─────────────────────────────────────────────────────────────┤
│ + chunk_document(document: Document) -> List[Document]      │
│ - _create_chunks(text: str) -> List[str]                    │
└─────────────────────────────────────────────────────────────┘
                           │
                           │ extends
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                  ContextAwareChunker                         │
├─────────────────────────────────────────────────────────────┤
│ - respect_boundaries: bool = True                            │
│ - add_context_prefix: bool = True                            │
│ - text_splitter: RecursiveCharacterTextSplitter             │
├─────────────────────────────────────────────────────────────┤
│ + chunk_document(document: Document) -> List[Document]      │
│ - _detect_headers(text: str) -> List[Dict]                  │
│ - _detect_sections(text, headers) -> List[Dict]             │
│ - _find_current_section(position: int) -> Dict              │
└─────────────────────────────────────────────────────────────┘
```

### 2.3 Caching Module

```
┌─────────────────────────────────────────────────────────────┐
│                      SemanticCache                           │
├─────────────────────────────────────────────────────────────┤
│ - embedding_service: EmbeddingService                        │
│ - redis_client: redis.Redis                                  │
│ - redis_url: str                                             │
│ - ttl: int = 3600                                            │
│ - similarity_threshold: float = 0.95                         │
│ - enabled: bool = True                                       │
├─────────────────────────────────────────────────────────────┤
│ + __init__(embedding_service, redis_url, ttl, threshold)    │
│ + get(query: str, context_hash: str) -> Optional[Dict]      │
│ + set(query: str, context_hash: str, response: Dict)        │
│ + clear() -> None                                            │
│ + get_stats() -> Dict                                        │
│ - _compute_similarity(emb1, emb2) -> float                  │
│ - _generate_cache_key(query_hash: str) -> str               │
└─────────────────────────────────────────────────────────────┘
                           │
                           │ uses
                           ▼
                    ┌─────────────┐
                    │    Redis    │
                    │  (External) │
                    └─────────────┘
```

### 2.4 Observability Module

```
┌─────────────────────────────────────────────────────────────┐
│                    PrometheusMetrics                         │
├─────────────────────────────────────────────────────────────┤
│ - query_total: Counter                                       │
│ - query_duration: Histogram                                  │
│ - retrieval_documents: Histogram                             │
│ - retrieval_similarity: Histogram                            │
│ - llm_tokens: Counter                                        │
│ - llm_duration: Histogram                                    │
│ - cache_operations: Counter                                  │
│ - cache_size: Gauge                                          │
│ - errors_total: Counter                                      │
│ - vector_store_size: Gauge                                   │
├─────────────────────────────────────────────────────────────┤
│ + track_query(status: str, cache_hit: bool)                 │
│ + track_query_duration(operation: str, duration: float)     │
│ + track_retrieval(num_docs: int, avg_sim: float)            │
│ + track_llm(model, duration, tokens)                        │
│ + track_cache(operation: str, result: str)                  │
│ + track_error(error_type: str, component: str)              │
│ + get_metrics() -> bytes                                     │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│                     LangfuseTracer                           │
├─────────────────────────────────────────────────────────────┤
│ - client: Langfuse                                           │
│ - enabled: bool                                              │
├─────────────────────────────────────────────────────────────┤
│ + trace_query(query: str, metadata: Dict)                   │
│ + trace_retrieval(trace_id, query, results, time)           │
│ + trace_llm_generation(trace_id, prompt, response, model)   │
│ + trace_cache_hit(trace_id, query, cache_hit)               │
│ + flush()                                                    │
└─────────────────────────────────────────────────────────────┘
```

---

## 3. Sequence Diagrams

### 3.1 Document Indexing Flow

```
User         API          DocumentLoader    Chunker    EmbeddingService    FAISS
 │            │                 │              │              │              │
 │ POST /index│                 │              │              │              │
 ├───────────>│                 │              │              │              │
 │            │ load_directory()│              │              │              │
 │            ├────────────────>│              │              │              │
 │            │                 │ Read files   │              │              │
 │            │                 ├──────────┐   │              │              │
 │            │                 │          │   │              │              │
 │            │<────────────────┤ Documents│   │              │              │
 │            │  List[Document] │<─────────┘   │              │              │
 │            │                 │              │              │              │
 │            │ chunk_document()│              │              │              │
 │            ├─────────────────┼─────────────>│              │              │
 │            │                 │              │ Split text   │              │
 │            │                 │              ├──────────┐   │              │
 │            │<────────────────┼──────────────┤ Chunks   │   │              │
 │            │                 │  List[Doc]   │<─────────┘   │              │
 │            │                 │              │              │              │
 │            │ embed_batch()   │              │              │              │
 │            ├─────────────────┼──────────────┼─────────────>│              │
 │            │                 │              │              │Generate      │
 │            │                 │              │              │embeddings    │
 │            │                 │              │              ├──────────┐   │
 │            │<────────────────┼──────────────┼──────────────┤Vectors   │   │
 │            │                 │              │   np.array   │<─────────┘   │
 │            │                 │              │              │              │
 │            │ add_documents() │              │              │              │
 │            ├─────────────────┼──────────────┼──────────────┼─────────────>│
 │            │                 │              │              │              │Store
 │            │                 │              │              │              │index
 │            │                 │              │              │              ├───┐
 │            │<────────────────┼──────────────┼──────────────┼──────────────┤OK │
 │            │                 │              │              │              │<──┘
 │            │ save()          │              │              │              │
 │            ├─────────────────┼──────────────┼──────────────┼─────────────>│
 │            │                 │              │              │              │Persist
 │<───────────┤                 │              │              │              │to disk
 │   200 OK   │                 │              │              │              │
 │ {stats}    │                 │              │              │              │
```

### 3.2 Query Processing Flow (Cache Miss)

```
User    API    SemanticCache  RAGPipeline  VectorStore  LLMClient  Prometheus
 │       │           │             │             │           │          │
 │POST /query        │             │             │           │          │
 ├──────>│           │             │             │           │          │
 │       │Check cache│             │             │           │          │
 │       ├──────────>│             │             │           │          │
 │       │           │Search similar│             │           │          │
 │       │           ├──────┐      │             │           │          │
 │       │<──────────┤ MISS │      │             │           │          │
 │       │    None   │<─────┘      │             │           │          │
 │       │           │             │             │           │          │
 │       │track_cache("miss")      │             │           │          │
 │       ├─────────────────────────┼─────────────┼───────────┼─────────>│
 │       │           │             │             │           │          │
 │       │query()    │             │             │           │          │
 │       ├───────────┼────────────>│             │           │          │
 │       │           │             │retrieve()   │           │          │
 │       │           │             ├────────────>│           │          │
 │       │           │             │             │Search     │          │
 │       │           │             │             ├───────┐   │          │
 │       │           │             │<────────────┤Results│   │          │
 │       │           │             │  List[Doc]  │<──────┘   │          │
 │       │           │             │             │           │          │
 │       │           │             │track_retrieval()         │          │
 │       │           │             ├─────────────┼───────────┼─────────>│
 │       │           │             │             │           │          │
 │       │           │             │generate()   │           │          │
 │       │           │             ├─────────────┼──────────>│          │
 │       │           │             │             │           │Call LLM  │
 │       │           │             │             │           ├──────┐   │
 │       │           │             │<────────────┼───────────┤Answer│   │
 │       │           │             │             │   str     │<─────┘   │
 │       │           │             │             │           │          │
 │       │           │             │track_llm()  │           │          │
 │       │           │             ├─────────────┼───────────┼─────────>│
 │       │           │             │             │           │          │
 │       │<──────────┼─────────────┤             │           │          │
 │       │   {answer, sources, confidence}       │           │          │
 │       │           │             │             │           │          │
 │       │cache.set()│             │             │           │          │
 │       ├──────────>│             │             │           │          │
 │       │           │Store result │             │           │          │
 │       │           ├──────┐      │             │           │          │
 │       │<──────────┤  OK  │      │             │           │          │
 │       │           │<─────┘      │             │           │          │
 │       │           │             │             │           │          │
 │       │track_query("success")   │             │           │          │
 │       ├─────────────────────────┼─────────────┼───────────┼─────────>│
 │<──────┤           │             │             │           │          │
 │200 OK │           │             │             │           │          │
 │{response}         │             │             │           │          │
```

### 3.3 Query Processing Flow (Cache Hit)

```
User    API    SemanticCache  Prometheus
 │       │           │             │
 │POST /query        │             │
 ├──────>│           │             │
 │       │Check cache│             │
 │       ├──────────>│             │
 │       │           │Search similar│
 │       │           │embeddings   │
 │       │           ├──────────┐  │
 │       │<──────────┤ HIT (0.97)  │
 │       │  {cached} │<─────────┘  │
 │       │           │             │
 │       │track_cache("hit")       │
 │       ├─────────────────────────>│
 │       │           │             │
 │       │track_query("success", cache_hit=True)
 │       ├─────────────────────────>│
 │<──────┤           │             │
 │200 OK │           │             │
 │{response} (0.02s) │             │
```

### 3.4 Streaming Query Flow

```
User    API         RAGPipeline    LLMClient
 │       │               │             │
 │POST /query/stream     │             │
 ├──────>│               │             │
 │       │check_greeting()│             │
 │       ├──────────────>│             │
 │       │<──────────────┤             │
 │       │   is_greeting=False         │
 │       │               │             │
 │       │retrieve_docs()│             │
 │       ├──────────────>│             │
 │       │<──────────────┤             │
 │       │  List[Document]│             │
 │       │               │             │
 │       │generate_stream()            │
 │       ├──────────────>│             │
 │       │               │stream()     │
 │       │               ├────────────>│
 │       │               │             │LLM
 │       │               │<────────────┤streaming
 │       │               │  token 1    │
 │<──────┤               │             │
 │{"type":"content","data":"Hello"}    │
 │       │               │<────────────┤
 │       │               │  token 2    │
 │<──────┤               │             │
 │{"type":"content","data":"!"}        │
 │       │               │<────────────┤
 │       │               │  token 3    │
 │<──────┤               │             │
 │{"type":"content","data":" I"}       │
 │  ...  │               │     ...     │
 │       │               │<────────────┤
 │       │               │  DONE       │
 │<──────┤               │             │
 │{"type":"sources","data":[...]}      │
 │<──────┤               │             │
 │{"type":"confidence","data":"high"}  │
 │<──────┤               │             │
 │{"type":"done"}        │             │
```

---

## 4. Data Models

### 4.1 API Request/Response Models

```python
# src/api/schemas/models.py

from pydantic import BaseModel, Field
from typing import List, Optional, Union

class QueryRequest(BaseModel):
    """Request model for query endpoint"""
    question: str = Field(..., min_length=1, description="User question")
    include_sources: bool = Field(default=True, description="Include source citations")
    top_k: Optional[int] = Field(default=None, ge=1, le=20, description="Number of documents to retrieve")

class Source(BaseModel):
    """Source citation information"""
    filename: str
    chunk_id: Union[str, int]
    similarity_score: float

    @field_validator('chunk_id')
    @classmethod
    def convert_chunk_id_to_str(cls, v):
        return str(v)

class QueryResponse(BaseModel):
    """Response model for query endpoint"""
    answer: str
    sources: List[Source]
    confidence: str  # "high", "medium", "low"
    num_sources: int

class HealthResponse(BaseModel):
    """Health check response"""
    status: str  # "healthy", "degraded", "unhealthy"
    vector_store_size: int
    embedding_model: str
    llm_model: str

class IndexStatus(BaseModel):
    """Indexing status information"""
    num_documents: int
    num_chunks: int
    embedding_dimension: int
```

### 4.2 Document Models

```python
# src/features/document_processing/models.py

from dataclasses import dataclass
from typing import Dict, Any, Optional

@dataclass
class Document:
    """Document container with content and metadata"""
    content: str
    metadata: Dict[str, Any]

@dataclass
class ImageContext:
    """Container for extracted image with context"""
    image_data: bytes
    image_format: str  # "PNG", "JPEG", etc.
    page_number: int
    context_before: str
    context_after: str
    caption: Optional[str] = None
```

### 4.3 Configuration Models

```python
# src/core/config/settings.py (excerpt)

from pydantic import BaseModel, Field
from typing import Dict, List, Optional

class LLMConfig(BaseModel):
    provider: str = "anthropic"
    model: str = "claude-3-5-sonnet-20241022"
    temperature: float = Field(default=0.3, ge=0.0, le=1.0)
    max_tokens: int = Field(default=2048, gt=0)

class RAGConfig(BaseModel):
    chunk_size: int = 512
    chunk_overlap: int = 50
    chunk_overlap_percentage: float = 10.0
    top_k: int = 5
    similarity_threshold: float = 0.3
    confidence_high_threshold: float = 0.55
    confidence_medium_threshold: float = 0.45

class CacheConfig(BaseModel):
    enabled: bool = True
    redis_url: str = "redis://localhost:6379"
    ttl: int = 3600
    similarity_threshold: float = 0.95
```

---

## 5. API Specifications

### 5.1 Endpoints

#### POST /query
**Description**: Standard query with JSON response

**Request**:
```json
{
  "question": "What is RAG?",
  "include_sources": true,
  "top_k": 5
}
```

**Response (200)**:
```json
{
  "answer": "RAG (Retrieval-Augmented Generation) is...",
  "sources": [
    {
      "filename": "rag_overview.txt",
      "chunk_id": "0",
      "similarity_score": 0.87
    }
  ],
  "confidence": "high",
  "num_sources": 4
}
```

**Error (400)**:
```json
{
  "detail": "Question too short"
}
```

#### POST /query/stream
**Description**: Streaming query with NDJSON response

**Request**: Same as /query

**Response (200)** - Newline-delimited JSON:
```ndjson
{"type":"cache_hit","data":false}
{"type":"content","data":"RAG"}
{"type":"content","data":" stands"}
{"type":"content","data":" for"}
...
{"type":"sources","data":[{...}]}
{"type":"confidence","data":"high"}
{"type":"done"}
```

#### GET /metrics
**Description**: Prometheus metrics

**Response (200)** - Plain text:
```
# HELP rag_queries_total Total number of queries
# TYPE rag_queries_total counter
rag_queries_total{status="success",cache_hit="false"} 42
...
```

---

## 6. Database Schema

### 6.1 FAISS Vector Store Structure

**Index File**: `data/vector_db/faiss_index.index`
- Binary FAISS index (Flat L2)
- Dimension: 384
- Vectors stored as float32

**Metadata File**: `data/vector_db/metadata.pkl`
```python
{
    "documents": [
        {
            "content": "Document chunk text...",
            "filename": "doc.pdf",
            "chunk_id": "0",
            "total_chunks": 10,
            "chunk_size": 512
        },
        ...
    ]
}
```

### 6.2 Redis Cache Schema

**Key Format**: `cache:{query_hash}`

**Value Structure** (JSON string):
```json
{
  "query_embedding": [0.123, -0.456, ...],  // 384-dim vector
  "response": {
    "answer": "The answer is...",
    "sources": [...],
    "confidence": "high",
    "num_sources": 5
  },
  "timestamp": 1704067200,
  "ttl": 3600
}
```

**Cache Lookup**:
1. Generate query embedding
2. Scan all cache keys
3. Compute cosine similarity
4. Return if similarity ≥ 0.95

---

## 7. Algorithms

### 7.1 Semantic Similarity Search

**Algorithm**: Cosine Similarity with FAISS

```python
def search(query_embedding: np.ndarray, top_k: int, threshold: float):
    """
    Vector similarity search algorithm

    Time Complexity: O(n * d) where n=num_docs, d=dimension
    Space Complexity: O(n * d)
    """
    # Normalize query vector
    query_norm = query_embedding / np.linalg.norm(query_embedding)

    # FAISS search (L2 distance)
    # Note: L2 distance = 2(1 - cosine_similarity) for normalized vectors
    distances, indices = index.search(query_norm.reshape(1, -1), top_k * 2)

    # Convert L2 distance to cosine similarity
    similarities = 1 - (distances**2) / 2

    # Filter by threshold
    results = []
    for idx, sim in zip(indices[0], similarities[0]):
        if sim >= threshold:
            results.append({
                "document": documents[idx],
                "similarity_score": float(sim)
            })

    return results[:top_k]
```

### 7.2 Context-Aware Chunking

**Algorithm**: Recursive Character Text Splitting with Semantic Boundaries

```python
def chunk_with_context(text: str, chunk_size: int, overlap: int):
    """
    Context-aware chunking algorithm

    Time Complexity: O(n) where n=text length
    Space Complexity: O(k) where k=number of chunks
    """
    # Priority separators (strong to weak boundaries)
    separators = [
        "\n\n\n",  # Multiple line breaks
        "\n\n",    # Paragraph break
        "\n",      # Line break
        ". ",      # Sentence end
        ", ",      # Clause
        " ",       # Word boundary
        ""         # Character (fallback)
    ]

    chunks = []
    current_chunk = ""

    # Recursive splitting
    def split_text(text, sep_index=0):
        if len(text) <= chunk_size:
            return [text]

        if sep_index >= len(separators):
            # Character-level split (fallback)
            return [text[i:i+chunk_size] for i in range(0, len(text), chunk_size - overlap)]

        separator = separators[sep_index]
        parts = text.split(separator)

        result = []
        current = ""

        for part in parts:
            if len(current) + len(part) + len(separator) <= chunk_size:
                current += part + separator
            else:
                if current:
                    result.append(current)
                if len(part) > chunk_size:
                    # Part too long, try next separator
                    result.extend(split_text(part, sep_index + 1))
                    current = ""
                else:
                    # Start new chunk with overlap
                    overlap_text = current[-overlap:] if len(current) > overlap else current
                    current = overlap_text + part + separator

        if current:
            result.append(current)

        return result

    return split_text(text)
```

### 7.3 Confidence Assessment

**Algorithm**: Weighted Confidence Calculation

```python
def assess_confidence(avg_similarity: float, num_docs: int, config: RAGConfig):
    """
    Confidence level calculation

    Factors:
    1. Average similarity score (0.0-1.0)
    2. Number of retrieved documents
    3. Configurable thresholds

    Returns: "high", "medium", or "low"
    """
    # Thresholds from config
    high_sim_threshold = config.confidence_high_threshold  # 0.55
    med_sim_threshold = config.confidence_medium_threshold  # 0.45
    min_sources_high = config.confidence_min_sources_high  # 3
    min_sources_medium = config.confidence_min_sources_medium  # 2

    # Decision tree
    if avg_similarity >= high_sim_threshold and num_docs >= min_sources_high:
        return "high"
    elif avg_similarity >= med_sim_threshold and num_docs >= min_sources_medium:
        return "medium"
    else:
        return "low"
```

### 7.4 Semantic Cache Lookup

**Algorithm**: Embedding Similarity-Based Cache

```python
def cache_get(query: str, context_hash: str):
    """
    Semantic cache lookup

    Time Complexity: O(n * d) where n=cache_entries, d=embedding_dim
    Space Complexity: O(1)
    """
    # Generate query embedding
    query_embedding = embedding_service.embed_text(query)

    # Get all cache keys for this context
    cache_keys = redis.keys(f"cache:{context_hash}:*")

    best_match = None
    best_similarity = -1.0

    # Linear scan of cached embeddings
    for key in cache_keys:
        cached_data = json.loads(redis.get(key))
        cached_embedding = np.array(cached_data["query_embedding"])

        # Cosine similarity
        similarity = np.dot(query_embedding, cached_embedding) / (
            np.linalg.norm(query_embedding) * np.linalg.norm(cached_embedding)
        )

        if similarity > best_similarity:
            best_similarity = similarity
            best_match = cached_data

    # Return if above threshold
    if best_similarity >= similarity_threshold:  # 0.95
        logger.info(f"Cache hit: similarity={best_similarity:.3f}")
        return best_match["response"]

    return None
```

---

## 8. Performance Characteristics

### 8.1 Time Complexity

| Operation | Complexity | Notes |
|-----------|------------|-------|
| Document Indexing | O(n * d) | n=chunks, d=embedding_dim |
| Vector Search | O(n * d) | Linear scan (Flat index) |
| Chunking | O(n) | n=document length |
| Cache Lookup | O(k * d) | k=cached_entries |
| LLM Generation | O(tokens) | Provider-dependent |

### 8.2 Space Complexity

| Component | Space | Notes |
|-----------|-------|-------|
| FAISS Index | O(n * d) | n=chunks, d=384 |
| Document Metadata | O(n * m) | m=avg_metadata_size |
| Embedding Model | ~90 MB | MiniLM-L6-v2 |
| Redis Cache | O(k * (d + r)) | k=entries, r=response_size |

### 8.3 Scalability Limits

**Current (Flat Index)**:
- Optimal: < 100K chunks
- Maximum: ~1M chunks
- Search time: Linear with dataset size

**Future (IVF Index)**:
- Optimal: 1M - 100M chunks
- Search time: Sub-linear with IVF clustering

---

## 9. Error Handling

### 9.1 Exception Hierarchy

```python
class RAGException(Exception):
    """Base exception for RAG system"""
    pass

class DocumentLoadError(RAGException):
    """Error loading document"""
    pass

class EmbeddingError(RAGException):
    """Error generating embeddings"""
    pass

class VectorStoreError(RAGException):
    """Error with vector store operations"""
    pass

class LLMError(RAGException):
    """Error calling LLM provider"""
    pass

class CacheError(RAGException):
    """Error with cache operations"""
    pass
```

### 9.2 Retry Logic

```python
from tenacity import retry, stop_after_attempt, wait_exponential

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    reraise=True
)
def call_llm_with_retry(prompt: str):
    """Retry LLM calls with exponential backoff"""
    return llm_client.generate(prompt)
```

---

## 10. Testing Strategy

### 10.1 Unit Tests

**Coverage Target**: 80%+

```python
# tests/unit/test_rag_pipeline.py
def test_greeting_detection():
    pipeline = RAGPipeline(...)
    assert pipeline._is_greeting("hi") == True
    assert pipeline._is_greeting("hello") == True
    assert pipeline._is_greeting("What is AI?") == False

def test_confidence_assessment():
    pipeline = RAGPipeline(...)
    assert pipeline._assess_confidence(0.6, 5) == "high"
    assert pipeline._assess_confidence(0.5, 3) == "medium"
    assert pipeline._assess_confidence(0.3, 1) == "low"
```

### 10.2 Integration Tests

See `tests/integration/test_end_to_end.py`

---

**Document Version**: 1.0
**Last Updated**: January 2026
**Status**: Production Ready
