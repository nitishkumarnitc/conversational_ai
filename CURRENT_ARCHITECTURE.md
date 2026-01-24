# Current Architecture - Hexagonal with Simplified Naming

## Actual Directory Structure

Based on the current codebase (no empty directories shown):

```
src/
├── domain/                                    # Core Business Logic
│   ├── entities/
│   │   ├── answer.py                         # Answer entity with confidence scoring
│   │   ├── document.py                       # Document entity with validation
│   │   └── query.py                          # Query entity with type detection
│   ├── values/
│   │   ├── chunk.py                          # Immutable document chunk
│   │   └── embedding.py                      # Immutable vector embedding
│   └── interfaces/
│       ├── cache.py                          # CacheInterface
│       ├── embedding.py                      # EmbeddingInterface
│       ├── llm.py                            # LLMInterface
│       ├── protocols.py                      # Legacy protocols (kept for compatibility)
│       └── vector_store.py                   # VectorStoreInterface
│
├── application/                               # Business Workflows
│   └── use_cases/
│       └── rag/
│           └── pipeline.py                   # Main RAG pipeline (THE use case)
│
├── infrastructure/                            # External Services & Adapters
│   ├── adapters/
│   │   ├── embeddings/
│   │   │   └── service.py                    # Sentence transformer adapter
│   │   ├── vector_stores/
│   │   │   ├── stores/
│   │   │   │   └── faiss.py                  # FAISS vector store adapter
│   │   │   ├── hybrid_search.py              # BM25 + semantic hybrid search
│   │   │   ├── query_enhancer.py             # Query enhancement (HyDE, multi-query)
│   │   │   └── reranker.py                   # Cross-encoder reranking
│   │   ├── llm/
│   │   │   ├── providers/
│   │   │   │   └── client.py                 # OpenAI, Anthropic, Ollama adapters
│   │   │   └── context_manager.py            # Token counting & context management
│   │   └── cache/
│   │       └── caching/
│   │           └── semantic_cache.py         # Redis semantic cache
│   │
│   ├── document_processing/
│   │   └── loaders/
│   │       ├── loader.py                     # Multi-format document loader
│   │       ├── chunker.py                    # Basic text chunker
│   │       ├── context_aware_chunker.py      # Semantic boundary chunker
│   │       └── enhanced_loader.py            # Enhanced PDF with images
│   │
│   ├── observability/
│   │   ├── metrics.py                        # Prometheus metrics
│   │   └── tracer.py                         # Langfuse tracing
│   │
│   └── question_generation/
│       └── generator.py                      # Dynamic question generator
│
├── presentation/                              # User Interfaces
│   ├── api/
│   │   └── v1/
│   │       ├── main.py                       # FastAPI application
│   │       └── schemas/
│   │           └── models.py                 # Pydantic request/response models
│   └── ui/
│       ├── app.py                            # Streamlit main app
│       └── pages/
│           └── metrics.py                    # Metrics dashboard page
│
├── shared/                                    # Cross-cutting Concerns
│   ├── config/
│   │   └── settings.py                       # Pydantic settings from env
│   └── logging/
│       └── logger.py                         # Loguru logger setup
│
├── evaluation/                                # RAG Evaluation Framework
│   ├── metrics.py                            # Custom evaluation metrics
│   ├── ragas_evaluator.py                    # RAGAS framework integration
│   ├── runner.py                             # Evaluation runner
│   └── validators.py                         # Response validators
│
└── [Legacy - to be removed]
    ├── api/                                  # Old API (duplicate of presentation/api)
    │   ├── main.py
    │   └── schemas/models.py
    ├── ui/                                   # Old UI (duplicate of presentation/ui)
    │   ├── app.py
    │   └── pages/metrics.py
    ├── core/                                 # Old core (partially moved)
    │   ├── config/settings.py
    │   └── shared/logger.py
    └── integrations/                         # Old integrations (duplicate)
        └── observability/
            ├── metrics.py
            └── tracer.py
```

## What Actually Works

### Core Components (✅ Ready)

**Domain Layer**:
- ✅ 3 entities with business logic
- ✅ 2 value objects (immutable)
- ✅ 4 interfaces for external services

**Application Layer**:
- ✅ RAG Pipeline use case (main workflow)

**Infrastructure Layer**:
- ✅ Embedding adapter (sentence-transformers)
- ✅ Vector store adapter (FAISS)
- ✅ LLM adapters (OpenAI, Anthropic, Ollama)
- ✅ Cache adapter (Redis semantic cache)
- ✅ Document processing (PDF, TXT, DOCX, CSV)
- ✅ Advanced retrieval (hybrid search, reranking, query enhancement)
- ✅ Observability (Prometheus + Langfuse)

**Presentation Layer**:
- ✅ FastAPI REST API
- ✅ Streamlit Web UI

### Main Entry Points

1. **API Server**: `src/presentation/api/v1/main.py`
   - FastAPI application
   - Endpoints: /query, /query/stream, /index, /health, /metrics, /cache/stats

2. **Web UI**: `src/presentation/ui/app.py`
   - Streamlit application
   - Interactive chat interface

3. **Indexing Script**: `scripts/init_index.py`
   - Index documents into FAISS vector store

4. **Evaluation**: `scripts/run_evaluation.py`
   - Run RAG evaluation with RAGAS

## Architecture Layers Explained

### 1. Domain Layer (Pure Business Logic)

**Purpose**: Core business rules with ZERO external dependencies

**Components**:
- **Entities**: Business objects with identity and behavior
  - `Document`: Represents source documents with validation
  - `Query`: User questions with type detection (factual, greeting, analytical)
  - `Answer`: System responses with confidence scoring

- **Values**: Immutable data objects
  - `Embedding`: Vector representation (frozen dataclass)
  - `Chunk`: Document chunk (frozen dataclass)

- **Interfaces**: Contracts for external services
  - `EmbeddingInterface`: Defines how to generate embeddings
  - `VectorStoreInterface`: Defines how to store/search vectors
  - `LLMInterface`: Defines how to generate text
  - `CacheInterface`: Defines how to cache results

**Key Principle**: Domain layer knows WHAT the system needs, but not HOW it's implemented.

### 2. Application Layer (Use Cases)

**Purpose**: Orchestrate domain and infrastructure to fulfill business workflows

**Main Use Case**:
```python
# src/application/use_cases/rag/pipeline.py
class RAGPipeline:
    """
    THE main business workflow.
    Orchestrates: embedding → vector search → LLM generation → caching
    """
    def __init__(self, embedding_service, vector_store, llm_client, cache):
        # Depends on infrastructure adapters
        pass

    def query(self, query: str) -> dict:
        # 1. Check cache
        # 2. Generate embedding
        # 3. Search vector store
        # 4. Build context
        # 5. Generate answer with LLM
        # 6. Cache result
        pass
```

**Why RAG is here**: It's a business workflow that orchestrates multiple infrastructure services.

### 3. Infrastructure Layer (Adapters)

**Purpose**: Implement domain interfaces using specific technologies

**Key Adapters**:

**Embeddings**:
- `service.py`: Sentence transformers (all-MiniLM-L6-v2, 384 dims)

**Vector Stores**:
- `faiss.py`: FAISS flat index for exact similarity search
- `hybrid_search.py`: BM25 + semantic with RRF fusion
- `reranker.py`: Cross-encoder re-ranking for precision
- `query_enhancer.py`: HyDE, expansion, multi-query

**LLM**:
- `client.py`: Multi-provider support (OpenAI, Anthropic, Ollama)
- `context_manager.py`: Token counting & budget management

**Cache**:
- `semantic_cache.py`: Redis-based semantic caching (0.85 threshold)

**Document Processing**:
- `loader.py`: PDF, TXT, DOCX, CSV support
- `chunker.py`: Basic text splitting
- `context_aware_chunker.py`: Semantic boundary detection
- `enhanced_loader.py`: PDF with images & OCR

### 4. Presentation Layer (User Interfaces)

**Purpose**: Provide interfaces for users to interact with the system

**FastAPI** (`presentation/api/v1/main.py`):
- RESTful endpoints
- Streaming support
- CORS enabled
- Health checks

**Streamlit** (`presentation/ui/app.py`):
- Chat interface
- Model selection
- Cache statistics
- Response timing

## Dependency Flow

```
Presentation Layer (API, UI)
       ↓ depends on
Application Layer (RAG Pipeline)
       ↓ depends on
Domain Layer (Interfaces)
       ↑ implemented by
Infrastructure Layer (Adapters)
```

**Key Rule**: Dependencies point INWARD
- Domain has ZERO dependencies (pure business logic)
- Infrastructure implements domain interfaces
- Application orchestrates both
- Presentation just calls application

## Import Paths

### Current (Correct)
```python
# Domain
from src.domain.entities.query import Query
from src.domain.values.embedding import Embedding
from src.domain.interfaces.llm import LLMInterface

# Application
from src.application.use_cases.rag.pipeline import RAGPipeline

# Infrastructure
from src.infrastructure.adapters.embeddings.service import EmbeddingService
from src.infrastructure.adapters.vector_stores.stores.faiss import FAISSVectorStore
from src.infrastructure.adapters.llm.providers.client import get_llm_client

# Presentation
from src.presentation.api.v1.main import app

# Shared
from src.shared.config.settings import settings
from src.shared.logging.logger import get_logger
```

## Cleanup Needed

### Duplicate Files (Should Remove)
```
src/api/           → Use src/presentation/api/v1/ instead
src/ui/            → Use src/presentation/ui/ instead
src/core/          → Use src/shared/ instead
src/integrations/  → Use src/infrastructure/observability/ instead
```

These are legacy directories that still exist but should be removed after verifying all imports point to new locations.

## Running the System

### Start Docker Services
```bash
docker-compose up -d
```

Services:
- API: http://localhost:8000
- UI: http://localhost:8501
- Redis: localhost:6379
- Postgres: localhost:5432
- ClickHouse: localhost:8123
- Prometheus: localhost:9090
- Langfuse: cloud-based

### Index Documents
```bash
python scripts/init_index.py
```

### Check Health
```bash
curl http://localhost:8000/health
```

### Query via API
```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"query": "What is attention mechanism?"}'
```

## Configuration

All configuration via environment variables (`.env` file):

**Critical Settings**:
- `LLM_PROVIDER`: openai | anthropic | ollama
- `LLM_MODEL`: gpt-4.1-mini | claude-3-5-sonnet-20241022 | llama3.2
- `CACHE_SIMILARITY_THRESHOLD`: 0.85 (lower = more cache hits)
- `EMBEDDING_MODEL`: all-MiniLM-L6-v2
- `VECTOR_STORE_PATH`: data/vector_db/faiss_index

## Key Features

1. **Multi-Provider LLM**: OpenAI, Anthropic, Ollama support
2. **Semantic Caching**: 12-64x speedup on similar queries
3. **Advanced Retrieval**: Hybrid search, re-ranking, query enhancement
4. **Streaming**: Real-time token streaming
5. **Observability**: Prometheus metrics + Langfuse tracing
6. **Multi-Format**: PDF, TXT, DOCX, CSV support
7. **Context-Aware Chunking**: Semantic boundary detection

## Next Steps

### Immediate Cleanup
1. Remove duplicate directories (`api/`, `ui/`, `core/`, `integrations/`)
2. Verify all imports use new paths
3. Remove empty `__init__.py`-only directories

### Future Enhancements
1. Add more use cases (IndexDocumentsUseCase, GenerateQuestionsUseCase)
2. Create proper adapter factories with dependency injection
3. Add comprehensive unit tests with mocks
4. Add integration tests
5. Create adapters for other providers (Pinecone, Cohere, etc.)

## Documentation Files

- **This file** (`CURRENT_ARCHITECTURE.md`) - Actual current state
- `SIMPLIFIED_ARCHITECTURE.md` - Comprehensive architecture guide
- `ARCHITECTURE_MIGRATION_PLAN.md` - Migration history
- `docs/HLD.md` - High-level design
- `docs/LLD.md` - Low-level design
