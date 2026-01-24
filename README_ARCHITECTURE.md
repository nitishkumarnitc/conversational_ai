# Architecture Documentation

## Current Structure (After Reorganization)

This project follows **Hexagonal Architecture** (Ports & Adapters) with **Clean Architecture** principles and **simplified naming**.

```
src/
├── domain/                          # Domain Layer - Core Business Logic
│   ├── entities/                    # Business objects with identity
│   │   ├── document.py             # Document entity
│   │   ├── query.py                # Query entity with type detection
│   │   └── answer.py               # Answer entity with confidence
│   ├── values/                      # Immutable value objects
│   │   ├── embedding.py            # Embedding value
│   │   └── chunk.py                # Chunk value
│   └── interfaces/                  # External contracts (ports)
│       ├── embedding.py            # EmbeddingInterface
│       ├── vector_store.py         # VectorStoreInterface
│       ├── llm.py                  # LLMInterface
│       └── cache.py                # CacheInterface
│
├── application/                     # Application Layer - Use Cases
│   ├── use_cases/                  # Business workflows
│   │   └── rag/                    # RAG use case
│   │       └── pipeline.py         # Main RAG pipeline
│   ├── services/                   # Application services
│   └── dto/                        # Data transfer objects
│
├── infrastructure/                  # Infrastructure Layer - Adapters
│   ├── adapters/                   # Interface implementations
│   │   ├── embeddings/             # Embedding adapters
│   │   │   └── service.py          # Sentence transformers
│   │   ├── vector_stores/          # Vector store adapters
│   │   │   └── stores/faiss.py     # FAISS adapter
│   │   ├── llm/                    # LLM adapters
│   │   │   └── providers/client.py # OpenAI, Anthropic, Ollama
│   │   └── cache/                  # Cache adapters
│   │       └── caching/semantic_cache.py
│   ├── document_processing/        # Document utilities
│   │   ├── loaders/                # PDF, TXT, DOCX loaders
│   │   └── chunkers/               # Text chunking
│   ├── observability/              # Metrics and tracing
│   └── question_generation/        # Question generator
│
├── presentation/                    # Presentation Layer - User Interfaces
│   ├── api/                        # REST API
│   │   └── v1/
│   │       ├── main.py             # FastAPI application
│   │       ├── endpoints/          # API routes
│   │       └── schemas/            # Request/response models
│   └── ui/                         # Web UI
│       └── app.py                  # Streamlit application
│
├── shared/                          # Cross-cutting Concerns
│   ├── config/                     # Configuration
│   │   └── settings.py             # Pydantic settings
│   ├── logging/                    # Logging
│   │   └── logger.py               # Logger setup
│   └── exceptions/                 # Custom exceptions
│
└── evaluation/                      # Evaluation Framework
    └── evaluator.py                # RAG evaluation
```

## Architecture Principles

### 1. Dependency Rule
Dependencies point INWARD:
```
Presentation → Application → Domain ← Infrastructure
```
- **Domain** has NO external dependencies
- **Infrastructure** implements domain interfaces
- **Application** orchestrates domain logic
- **Presentation** provides user interfaces

### 2. Layer Responsibilities

**Domain Layer** (innermost):
- Pure business logic
- Entities with business rules
- Immutable value objects
- Interfaces defining external needs
- ZERO external dependencies

**Application Layer**:
- Use cases (business workflows)
- Application services
- Orchestrates domain and infrastructure
- RAG pipeline lives HERE

**Infrastructure Layer**:
- Implementations of domain interfaces
- External service adapters (OpenAI, FAISS, Redis)
- Document processing utilities
- Database/storage access

**Presentation Layer** (outermost):
- FastAPI REST API
- Streamlit web UI
- Request/response handling
- Delegates to application layer

### 3. Key Concepts

**Entities**: Business objects with identity
- `Document` - source documents
- `Query` - user questions
- `Answer` - system responses

**Values**: Immutable data objects
- `Embedding` - vector representations
- `Chunk` - document chunks

**Interfaces**: Contracts for external services
- `EmbeddingInterface` - embedding generation
- `VectorStoreInterface` - vector storage
- `LLMInterface` - language models
- `CacheInterface` - caching

**Use Cases**: Business workflows
- `RAGPipeline` - main query workflow (application/use_cases/rag/)

**Adapters**: Interface implementations
- `SentenceTransformerAdapter` - embeddings
- `FAISSAdapter` - vector storage
- `OpenAIAdapter` - LLM
- `RedisAdapter` - caching

## Migration Changes

### What Changed

1. **Renamed for Clarity**:
   - `ports/` → `interfaces/` (clearer)
   - `value_objects/` → `values/` (shorter)
   - `features/` → `infrastructure/adapters/` (accurate)

2. **Reorganized Layers**:
   - RAG pipeline: `features/rag/` → `application/use_cases/rag/`
   - Embeddings: `features/embeddings/` → `infrastructure/adapters/embeddings/`
   - Vector stores: `features/vector_search/` → `infrastructure/adapters/vector_stores/`
   - LLM: `features/llm/` → `infrastructure/adapters/llm/`
   - Cache: `features/caching/` → `infrastructure/adapters/cache/`

3. **Moved Utilities**:
   - Config: `core/config/` → `shared/config/`
   - Logger: `core/shared/` → `shared/logging/`
   - API: `api/` → `presentation/api/v1/`
   - UI: `ui/` → `presentation/ui/`

### Why These Changes?

**Problem**: RAG was in `features/rag/` - but it's a USE CASE, not infrastructure

**Solution**: Moved to `application/use_cases/rag/` where business workflows belong

**Benefits**:
- Clear separation of concerns
- Testable with mocks
- Easy to swap providers
- Industry-standard structure

## Running the Application

### Start Services
```bash
docker-compose up -d
```

### Check Health
```bash
curl http://localhost:8000/health
```

### Access UI
```
http://localhost:8501
```

## Development

### Adding a New Use Case
```python
# src/application/use_cases/my_use_case.py
from src.domain.interfaces.llm import LLMInterface

class MyUseCase:
    def __init__(self, llm: LLMInterface):
        self.llm = llm
    
    def execute(self, input_data):
        # Business logic here
        pass
```

### Adding a New Adapter
```python
# src/infrastructure/adapters/llm/cohere_adapter.py
from src.domain.interfaces.llm import LLMInterface

class CohereAdapter(LLMInterface):
    def generate(self, prompt: str, **kwargs) -> str:
        # Cohere implementation
        pass
```

## Testing

### Domain Layer (Unit Tests)
```python
from src.domain.entities.query import Query

def test_query_type_detection():
    query = Query(text="Hello")
    assert query.query_type == QueryType.GREETING
```

### Application Layer (Mock Tests)
```python
from src.application.use_cases.rag.pipeline import RAGPipeline

def test_rag_pipeline():
    mock_llm = MockLLM()
    mock_vector_store = MockVectorStore()
    
    pipeline = RAGPipeline(llm=mock_llm, vector_store=mock_vector_store)
    # Test without real dependencies
```

## Documentation

- `SIMPLIFIED_ARCHITECTURE.md` - Detailed architecture guide
- `ARCHITECTURE_MIGRATION_PLAN.md` - Migration details
- `docs/HLD.md` - High-level design
- `docs/LLD.md` - Low-level design

## Key Files

### Entry Points
- `src/presentation/api/v1/main.py` - API server
- `src/presentation/ui/app.py` - Web UI
- `scripts/init_index.py` - Document indexing

### Core Logic
- `src/domain/` - Business entities and interfaces
- `src/application/use_cases/rag/pipeline.py` - Main RAG workflow
- `src/infrastructure/adapters/` - External service implementations

### Configuration
- `.env` - Environment variables
- `src/shared/config/settings.py` - Settings management
- `docker-compose.yml` - Service orchestration
