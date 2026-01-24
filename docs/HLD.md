# High-Level Design (HLD) - RAG Conversational AI System

## 1. System Overview

### 1.1 Purpose
A production-grade Retrieval-Augmented Generation (RAG) system that enables intelligent document question-answering with semantic search, caching, and comprehensive observability.

### 1.2 Key Features
- **Document Processing**: Multi-modal PDF support, context-aware chunking
- **Semantic Search**: FAISS vector store with sentence transformers
- **LLM Integration**: Support for Anthropic Claude, OpenAI, and Ollama
- **Caching**: Redis-based semantic caching for 250x faster responses
- **Streaming**: Real-time token streaming for better UX
- **Observability**: Prometheus metrics + LangFuse tracing
- **Scalability**: Docker Compose orchestration, horizontal scaling ready
- **Extensibility**: Feature-based plugin architecture for easy module addition

### 1.3 Architecture Style
The system follows **Clean Architecture** principles with a **Feature-Based Plugin System**:

- **Domain-Driven Design**: Core domain models and protocols define contracts
- **Dependency Inversion**: Features depend on abstractions (protocols), not implementations
- **Plugin Architecture**: New providers (LLM, embeddings, vector stores) can be added without modifying core code
- **Feature Isolation**: Each feature is self-contained with its own dependencies
- **Separation of Concerns**: Core, features, integrations, and API layers are cleanly separated

**Benefits**:
- Add new LLM providers by implementing the `LLMProvider` protocol
- Swap vector stores (e.g., FAISS, Pinecone, Weaviate) without code changes
- Extend functionality without modifying existing modules
- Clear ownership and testability of each component

---

## 2. Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                           USER INTERFACE                             │
│                                                                       │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │          Streamlit Web UI (Port 8501)                         │  │
│  │  - Model Selection                                            │  │
│  │  - Chat Interface                                             │  │
│  │  - Response Time Tracking                                     │  │
│  │  - Cache Statistics                                           │  │
│  └──────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────┘
                                    │
                                    │ HTTP/HTTPS
                                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│                        API GATEWAY LAYER                             │
│                                                                       │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │              FastAPI Server (Port 8000)                       │  │
│  │                                                                │  │
│  │  Endpoints:                                                    │  │
│  │  - POST /query          │  Standard query                     │  │
│  │  - POST /query/stream   │  Streaming query                    │  │
│  │  - POST /index          │  Trigger indexing                   │  │
│  │  - GET  /health         │  Health check                       │  │
│  │  - GET  /metrics        │  Prometheus metrics                 │  │
│  │  - GET  /cache/stats    │  Cache statistics                   │  │
│  └──────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────┘
                                    │
                    ┌───────────────┼───────────────┐
                    │               │               │
                    ▼               ▼               ▼
┌──────────────────────┐  ┌──────────────────┐  ┌──────────────────┐
│  CACHE LAYER         │  │  RAG PIPELINE    │  │ OBSERVABILITY    │
│                      │  │                  │  │                  │
│ ┌──────────────────┐ │  │ ┌──────────────┐ │  │ ┌──────────────┐ │
│ │ Redis Cache      │ │  │ │ Query        │ │  │ │ Prometheus   │ │
│ │ (Port 6379)      │ │  │ │ Processor    │ │  │ │ Metrics      │ │
│ │                  │ │  │ └──────────────┘ │  │ │ (Port 9090)  │ │
│ │ - Semantic       │ │  │        │         │  │ └──────────────┘ │
│ │   Similarity     │ │  │        ▼         │  │                  │
│ │ - TTL: 1 hour    │ │  │ ┌──────────────┐ │  │ ┌──────────────┐ │
│ │ - Threshold:     │ │  │ │ Retrieval    │ │  │ │ LangFuse     │ │
│ │   95%            │ │  │ │ Engine       │ │  │ │ Tracing      │ │
│ └──────────────────┘ │  │ └──────────────┘ │  │ │ (Cloud)      │ │
└──────────────────────┘  │        │         │  │ └──────────────┘ │
                          │        ▼         │  └──────────────────┘
                          │ ┌──────────────┐ │
                          │ │ Response     │ │
                          │ │ Generation   │ │
                          │ └──────────────┘ │
                          └──────────────────┘
                                    │
                    ┌───────────────┼───────────────┐
                    │               │               │
                    ▼               ▼               ▼
┌──────────────────────┐  ┌──────────────────┐  ┌──────────────────┐
│ DOCUMENT PROCESSING  │  │ VECTOR STORE     │  │ LLM PROVIDERS    │
│                      │  │                  │  │                  │
│ ┌──────────────────┐ │  │ ┌──────────────┐ │  │ ┌──────────────┐ │
│ │ Document Loader  │ │  │ │ FAISS Index  │ │  │ │ Anthropic    │ │
│ │ - PDF            │ │  │ │              │ │  │ │ Claude       │ │
│ │ - TXT            │ │  │ │ - 384 dims   │ │  │ └──────────────┘ │
│ │ - DOCX           │ │  │ │ - Flat index │ │  │                  │
│ │ - CSV            │ │  │ │ - 400 chunks │ │  │ ┌──────────────┐ │
│ └──────────────────┘ │  │ └──────────────┘ │  │ │ OpenAI GPT   │ │
│         │            │  │                  │  │ └──────────────┘ │
│         ▼            │  │ ┌──────────────┐ │  │                  │
│ ┌──────────────────┐ │  │ │ Embeddings   │ │  │ ┌──────────────┐ │
│ │ Context-Aware    │ │  │ │ Service      │ │  │ │ Ollama       │ │
│ │ Chunker          │ │  │ │              │ │  │ │ (Local)      │ │
│ │                  │ │  │ │ - Sentence   │ │  │ └──────────────┘ │
│ │ - Semantic       │ │  │ │   Transform. │ │  └──────────────────┘
│ │   boundaries     │ │  │ │ - MiniLM-L6  │ │
│ │ - 512 chars      │ │  │ └──────────────┘ │
│ │ - 10% overlap    │ │  │                  │
│ └──────────────────┘ │  └──────────────────┘
│         │            │
│         ▼            │
│ ┌──────────────────┐ │
│ │ Enhanced PDF     │ │
│ │ Loader           │ │
│ │ - Image extract  │ │
│ │ - OCR support    │ │
│ └──────────────────┘ │
└──────────────────────┘

┌─────────────────────────────────────────────────────────────────────┐
│                         DATA STORAGE                                 │
│                                                                       │
│  ┌────────────────┐  ┌────────────────┐  ┌────────────────────┐   │
│  │ Document Store │  │ Vector DB      │  │ Cache Store        │   │
│  │ ./data/docs/   │  │ ./data/vector/ │  │ Redis Memory       │   │
│  │                │  │                │  │                    │   │
│  │ - PDFs         │  │ - .faiss index │  │ - Query cache      │   │
│  │ - Text files   │  │ - Metadata     │  │ - Embeddings       │   │
│  └────────────────┘  └────────────────┘  └────────────────────┘   │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 3. Code Structure

### 3.1 Directory Layout

The codebase follows a **Feature-Based Architecture** with clear separation of concerns:

```
src/
├── core/                          # Core domain and shared components
│   ├── domain/                    # Domain models and protocols
│   │   └── protocols.py           # Abstract interfaces (EmbeddingProvider, VectorStore, LLMProvider, CacheBackend)
│   ├── shared/                    # Shared utilities
│   │   └── logger.py              # Centralized logging
│   └── config/                    # Configuration management
│       └── settings.py            # Pydantic settings (env variables)
│
├── features/                      # Feature modules (plugin architecture)
│   ├── document_processing/       # Document loading and parsing
│   │   ├── loader.py
│   │   ├── chunker.py
│   │   ├── context_aware_chunker.py
│   │   └── enhanced_loader.py
│   ├── embeddings/                # Embedding generation
│   │   ├── service.py
│   │   └── providers/             # Future: OpenAI embeddings, Cohere, etc.
│   ├── vector_search/             # Vector similarity search
│   │   ├── stores/                # Vector store implementations
│   │   │   ├── faiss.py
│   │   │   └── ...                # Future: pinecone.py, weaviate.py, qdrant.py
│   │   └── hybrid_search.py
│   ├── llm/                       # LLM interaction
│   │   └── providers/             # LLM provider plugins
│   │       └── client.py          # Supports OpenAI, Anthropic, Ollama
│   ├── rag/                       # RAG pipeline orchestration
│   │   └── pipeline.py
│   ├── caching/                   # Semantic caching
│   │   └── semantic_cache.py      # Redis-based implementation
│   └── question_generation/       # Dynamic question generation
│       └── generator.py
│
├── integrations/                  # External service integrations
│   └── observability/             # Metrics and tracing
│       ├── metrics.py             # Prometheus metrics
│       └── tracer.py              # LangFuse tracing
│
├── api/                           # FastAPI REST API
│   ├── main.py                    # API server and endpoints
│   ├── routes/                    # Route handlers (future separation)
│   └── schemas/                   # Request/response models
│       └── models.py
│
├── ui/                            # Streamlit web interface
│   └── app.py
│
└── evaluation/                    # Evaluation framework
    └── evaluator.py
```

### 3.2 Plugin Architecture

The system uses **Protocol-Based Plugins** for easy extensibility:

#### Adding a New Vector Store
```python
# src/features/vector_search/stores/pinecone_store.py
from src.core.domain.protocols import VectorStore

class PineconeVectorStore(VectorStore):
    def search(self, query_embedding, top_k=5, similarity_threshold=None):
        # Implementation using Pinecone SDK
        pass
```

#### Adding a New LLM Provider
```python
# src/features/llm/providers/cohere_client.py
from src.core.domain.protocols import LLMProvider

class CohereProvider(LLMProvider):
    def generate(self, prompt, system_prompt=None, temperature=0.7):
        # Implementation using Cohere SDK
        pass
```

#### Adding a New Feature
```bash
# Create feature directory
mkdir -p src/features/my_new_feature
touch src/features/my_new_feature/__init__.py

# Implement feature using existing patterns:
# - Import protocols from src/core/domain/protocols.py
# - Import logger from src/core/shared/logger.py
# - Import config from src/core/config/settings.py
```

**Benefits**:
- Add new capabilities without modifying existing code
- Plugin providers are wired via dependency injection
- Mock protocols for isolated unit testing
- Protocols define clear contracts and expected behavior

---

## 4. Component Architecture

### 4.1 Presentation Layer

**Streamlit Web UI**
- **Technology**: Streamlit 1.37+
- **Port**: 8501
- **Responsibilities**:
  - User interaction (chat interface)
  - Model selection (provider + model)
  - Real-time response streaming
  - Cache hit indicators
  - Response time tracking
  - Source citation display

### 4.2 API Layer

**FastAPI Server**
- **Technology**: FastAPI 0.111+
- **Port**: 8000
- **Features**:
  - RESTful endpoints
  - Async request handling
  - CORS support
  - Request validation (Pydantic)
  - Streaming responses
  - Health checks

**Key Endpoints**:
```
POST   /query          - Standard query (JSON response)
POST   /query/stream   - Streaming query (NDJSON)
POST   /index          - Trigger document indexing
GET    /health         - Service health check
GET    /status         - Indexing status
GET    /metrics        - Prometheus metrics
GET    /cache/stats    - Cache statistics
POST   /cache/clear    - Clear cache
```

### 3.3 RAG Pipeline

**Components**:

1. **Query Processor**
   - Greeting detection
   - Query validation
   - Intent classification

2. **Retrieval Engine**
   - Embedding generation (sentence-transformers)
   - Vector similarity search (FAISS)
   - Top-K retrieval (default: 5)
   - Similarity threshold: 0.3

3. **Response Generation**
   - LLM integration (Claude/GPT/Ollama)
   - Context assembly
   - Prompt engineering
   - Streaming support

4. **Post-Processing**
   - Source extraction
   - Confidence assessment
   - Response caching

### 4.4 Document Processing

**Document Loader**
- Supported formats: PDF, TXT, DOCX, CSV
- Multi-modal support (images from PDFs)
- Metadata extraction

**Context-Aware Chunker**
- Chunk size: 512 characters
- Overlap: 10% (50 chars)
- Semantic boundary detection
- Sentence/paragraph preservation
- Section header retention

**Enhanced PDF Loader**
- Image extraction
- OCR capability (Tesseract)
- Caption detection
- Context preservation

### 4.5 Vector Store

**FAISS Vector Store**
- **Index Type**: Flat (exact search)
- **Dimensions**: 384 (MiniLM-L6-v2)
- **Persistence**: Disk-based (`.faiss` + metadata)
- **Size**: ~400 chunks (expandable)

**Embedding Service**
- **Model**: sentence-transformers/all-MiniLM-L6-v2
- **Framework**: HuggingFace Transformers
- **Batch processing**: Supported
- **Caching**: Model cached in memory

### 4.6 Caching Layer

**Redis Semantic Cache**
- **Technology**: Redis 8.0 Alpine
- **Port**: 6379
- **Strategy**: Embedding similarity matching
- **Threshold**: 0.95 similarity
- **TTL**: 3600 seconds (1 hour)
- **Persistence**: AOF (Append-Only File)

**Features**:
- Query embedding similarity search
- Fast lookups (O(n) similarity comparison)
- Automatic expiration
- Statistics tracking

### 4.7 Observability

**Prometheus Metrics**
- **Port**: 9090 (when using Docker)
- **Metrics**:
  - `rag_queries_total` - Query counts
  - `rag_query_duration_seconds` - Latency histograms
  - `rag_cache_operations_total` - Cache performance
  - `rag_llm_tokens_total` - Token usage
  - `rag_errors_total` - Error tracking
  - 10+ additional metrics

**LangFuse Tracing**
- **Platform**: Cloud-based
- **Features**:
  - Distributed tracing
  - Token usage tracking
  - Cost analytics
  - Performance profiling

---

## 5. Data Flow

### 5.1 Indexing Flow

```
User triggers indexing
    │
    ▼
Load documents from ./data/documents/
    │
    ├─► PDF → Enhanced PDF Loader → Extract text + images
    ├─► TXT → Standard loader → Extract text
    └─► DOCX → Standard loader → Extract text
    │
    ▼
Context-Aware Chunker
    │
    ├─► Split on semantic boundaries
    ├─► 512 char chunks with 10% overlap
    └─► Preserve headers and context
    │
    ▼
Embedding Service (sentence-transformers)
    │
    ├─► Generate 384-dim vectors
    └─► Batch processing for efficiency
    │
    ▼
FAISS Vector Store
    │
    ├─► Add vectors to index
    ├─► Store metadata
    └─► Persist to disk
    │
    ▼
Return indexing statistics
```

### 5.2 Query Flow

```
User submits query
    │
    ▼
API receives request
    │
    ├─► Validate query (Pydantic)
    └─► Route to /query or /query/stream
    │
    ▼
Check if greeting/help
    │
    ├─► YES → Return greeting response (high confidence)
    └─► NO → Continue
    │
    ▼
Generate query embedding
    │
    ▼
Check Redis cache
    │
    ├─► Cache HIT (0.02s) → Return cached response
    └─► Cache MISS → Continue
    │
    ▼
FAISS vector search
    │
    ├─► Compute similarities
    ├─► Filter by threshold (>0.3)
    └─► Return top-K documents (5)
    │
    ▼
Build context from retrieved docs
    │
    ├─► Concatenate chunks
    └─► Add source attribution
    │
    ▼
Generate LLM prompt
    │
    ├─► System prompt (role definition)
    └─► Context + user question
    │
    ▼
LLM Generation
    │
    ├─► Call provider API (Claude/GPT/Ollama)
    ├─► Stream tokens (if streaming enabled)
    └─► Track metrics
    │
    ▼
Post-processing
    │
    ├─► Extract sources
    ├─► Calculate confidence (based on similarity)
    └─► Cache response (with query embedding)
    │
    ▼
Return to user
    │
    ├─► JSON (standard)
    └─► NDJSON stream (streaming)
```

---

## 6. Technology Stack

### 6.1 Core Technologies

| Layer | Technology | Version | Purpose |
|-------|-----------|---------|---------|
| API | FastAPI | 0.111+ | REST API framework |
| UI | Streamlit | 1.37+ | Web interface |
| LLM | OpenAI/Anthropic/Ollama | Latest | Text generation |
| Embeddings | Sentence Transformers | 3.0+ | Vector embeddings |
| Vector Store | FAISS | 1.8+ | Similarity search |
| Cache | Redis | 8.0 | Semantic caching |
| Metrics | Prometheus | Latest | Monitoring |
| Tracing | LangFuse | 2.35+ | Observability |
| Orchestration | Docker Compose | Latest | Container management |

### 5.2 Python Dependencies

**Core**:
- `fastapi>=0.111` - API framework
- `streamlit>=1.37` - Web UI
- `pydantic>=2.7` - Data validation

**LLM & AI**:
- `langchain==1.2.0` - LLM orchestration
- `langchain-anthropic>=0.3.0` - Claude integration
- `langchain-openai>=0.2.0` - GPT integration
- `langchain-ollama>=1.0.0` - Ollama integration
- `sentence-transformers>=3.0` - Embeddings

**Data & Storage**:
- `faiss-cpu>=1.8` - Vector search
- `redis>=5.0` - Caching
- `pypdf>=4.0` - PDF processing

**Observability**:
- `langfuse>=2.35` - Tracing
- `prometheus-client>=0.20` - Metrics
- `opentelemetry-api>=1.24` - Telemetry

---

## 7. Scalability & Performance

### 7.1 Horizontal Scaling

**API Servers**:
- Stateless design enables multiple replicas
- Load balancer distributes requests
- Session affinity not required

**Scaling Strategy**:
```yaml
# Kubernetes example
apiVersion: apps/v1
kind: Deployment
metadata:
  name: rag-api
spec:
  replicas: 3  # Scale to 3 instances
  template:
    spec:
      containers:
      - name: api
        image: rag-api:latest
        resources:
          requests:
            memory: "2Gi"
            cpu: "1000m"
          limits:
            memory: "4Gi"
            cpu: "2000m"
```

### 6.2 Caching Strategy

**Multi-Level Cache**:
1. **L1 - Redis Semantic Cache**: Query-level caching (95% similarity)
2. **L2 - Application Cache**: Model/embedding caching in memory
3. **L3 - CDN**: Static assets (when deployed)

**Performance Gains**:
- Cache hit: **0.02s** (250x faster)
- Cache miss: ~5s (full RAG pipeline)
- Hit rate: 40-60% typical workload

### 6.3 Database Optimization

**FAISS Index**:
- Current: Flat index (exact search)
- Future: IVF index for >1M vectors
- Quantization for memory efficiency

**Estimated Capacity**:
- 1M chunks: ~400 MB (with metadata)
- 10M chunks: ~4 GB
- Scales linearly

---

## 8. Security

### 8.1 Authentication & Authorization

**API Security**:
- API keys for LLM providers (env variables)
- HTTPS/TLS in production
- CORS configuration for web UI

**Future Enhancements**:
- OAuth 2.0 for user authentication
- JWT tokens for session management
- Role-based access control (RBAC)

### 7.2 Data Protection

**Secrets Management**:
- Environment variables (.env)
- Docker secrets (production)
- Encryption at rest for sensitive data

**Network Security**:
- Internal Docker network isolation
- Firewall rules for production
- Rate limiting on API endpoints

---

## 9. Deployment Architecture

### 9.1 Docker Compose (Development/Staging)

```yaml
Services:
  - redis (cache)
  - api (FastAPI)
  - ui (Streamlit)
  - prometheus (metrics)

Networks:
  - rag-network (bridge)

Volumes:
  - data (documents & vectors)
  - redis_data (persistence)
  - prometheus_data (metrics history)
```

### 8.2 Production Deployment (Future)

**Kubernetes Architecture**:
```
┌─────────────────────────────────────┐
│         Load Balancer (ALB)         │
└─────────────────────────────────────┘
                 │
    ┌────────────┼────────────┐
    │            │            │
    ▼            ▼            ▼
┌────────┐  ┌────────┐  ┌────────┐
│API Pod1│  │API Pod2│  │API Pod3│
└────────┘  └────────┘  └────────┘
    │            │            │
    └────────────┼────────────┘
                 │
    ┌────────────┼────────────┐
    │            │            │
    ▼            ▼            ▼
┌────────┐  ┌────────┐  ┌────────┐
│ Redis  │  │ FAISS  │  │Prometh.│
│Cluster │  │ Store  │  │        │
└────────┘  └────────┘  └────────┘
```

---

## 10. Monitoring & Alerting

### 10.1 Key Metrics

**Application Metrics**:
- Query throughput (req/sec)
- P95/P99 latency
- Cache hit rate
- Error rate

**Infrastructure Metrics**:
- CPU/Memory usage
- Network I/O
- Disk usage
- Container health

### 9.2 Alert Rules

**Critical Alerts**:
- Error rate > 5% for 5min
- P95 latency > 10s for 5min
- Service down

**Warning Alerts**:
- Cache hit rate < 20% for 10min
- Memory usage > 80%
- Disk usage > 85%

---

## 11. Future Enhancements

### 11.1 Short-term (Q1 2026)
- [ ] Grafana dashboards
- [ ] Kubernetes deployment manifests
- [ ] Multi-modal embeddings (CLIP)
- [ ] Advanced reranking

### 11.2 Long-term (Q2+ 2026)
- [ ] Vector database migration (Qdrant/Weaviate)
- [ ] Multi-tenancy support
- [ ] Advanced RAG (HyDE, query rewriting)
- [ ] Fine-tuned embeddings

---

## 11. Appendix

### 11.1 System Requirements

**Development**:
- Python 3.11+
- 8GB RAM minimum
- 20GB disk space
- Docker & Docker Compose

**Production**:
- 16GB RAM per instance
- 50GB disk space
- Multi-core CPU (4+ cores)
- Redis cluster

### 11.2 Configuration Files

- `.env` - Environment variables
- `docker-compose.yml` - Service orchestration
- `monitoring/prometheus.yml` - Metrics config
- `src/core/config/settings.py` - Application config

### 11.3 Contact & Support

- Repository: [GitHub URL]
- Documentation: `./docs/`
- Issues: GitHub Issues
- Observability Guide: `OBSERVABILITY_GUIDE.md`

---

**Document Version**: 1.0
**Last Updated**: January 2026
**Authors**: Development Team
