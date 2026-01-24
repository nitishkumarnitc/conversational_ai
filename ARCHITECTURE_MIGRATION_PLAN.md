# Architecture Migration Plan - Hexagonal + Clean Architecture

## Executive Summary

This document outlines the migration from the current feature-based architecture to a **Hexagonal Architecture (Ports & Adapters)** combined with **Clean Architecture** principles, which are the 2025 industry standards for Python applications.

## Why This Migration?

### Current Issues
1. **RAG Pipeline Misplaced**: Located in `src/features/rag/` but it's actually a **USE CASE** (application logic), not a feature
2. **No Domain Layer**: Missing domain entities, value objects - only protocols exist
3. **No Application Layer**: No clear separation between business orchestration and infrastructure
4. **Unclear Boundaries**: "Features" are actually infrastructure adapters

### Target Architecture Benefits

**Hexagonal Architecture (Ports & Adapters)**:
- **Core Independence**: Business logic doesn't depend on frameworks or external services
- **Ports**: Interfaces defining what the application needs (EmbeddingPort, LLMPort, etc.)
- **Adapters**: Implementations connecting to external systems (OpenAI, FAISS, Redis)
- **Testability**: Can test with mock adapters

**Clean Architecture Layers**:
1. **Domain** (innermost): Pure business logic, entities, value objects, ports
2. **Application**: Use cases, orchestration, business workflows
3. **Infrastructure**: Adapters, external service implementations
4. **Presentation**: API, UI (outermost)

**Industry Alignment (2025)**:
- Used by: Google, Netflix, Uber, Spotify, modern Python microservices
- Matches: FastAPI patterns, Domain-Driven Design, SOLID principles
- Enables: Microservice migration, independent deployment, technology flexibility

## Current vs Target Structure

### Current Structure
```
src/
├── core/
│   ├── domain/protocols.py          # Interfaces
│   ├── config/settings.py
│   └── shared/logger.py
├── features/                         # ❌ Mix of use cases and infrastructure
│   ├── rag/pipeline.py              # ❌ USE CASE misplaced as feature
│   ├── embeddings/                  # ✓ Actually infrastructure
│   ├── vector_search/               # ✓ Actually infrastructure
│   ├── llm/                         # ✓ Actually infrastructure
│   └── caching/                     # ✓ Actually infrastructure
├── api/                             # ❌ Should be presentation layer
└── ui/                              # ❌ Should be presentation layer
```

### Target Structure (Hexagonal + Clean)
```
src/
├── domain/                          # DOMAIN LAYER (Core)
│   ├── entities/                    # Business entities with behavior
│   │   ├── document.py             # Document entity
│   │   ├── query.py                # Query entity
│   │   └── answer.py               # Answer entity
│   ├── value_objects/              # Immutable values
│   │   ├── embedding.py            # Embedding value object
│   │   └── chunk.py                # Chunk value object
│   └── ports/                      # Ports (what domain needs)
│       ├── embedding_port.py       # Embedding interface
│       ├── vector_store_port.py    # Vector store interface
│       ├── llm_port.py            # LLM interface
│       └── cache_port.py          # Cache interface
│
├── application/                    # APPLICATION LAYER (Use Cases)
│   ├── use_cases/                 # Business workflows
│   │   ├── query_documents.py     # ✅ RAG pipeline belongs HERE
│   │   ├── index_documents.py     # Document indexing use case
│   │   └── generate_questions.py  # Question generation use case
│   ├── services/                  # Domain services
│   │   ├── retrieval_service.py   # Retrieval orchestration
│   │   └── context_service.py     # Context management
│   └── dto/                       # Data Transfer Objects
│       ├── query_request.py
│       └── query_response.py
│
├── infrastructure/                 # INFRASTRUCTURE LAYER (Adapters)
│   ├── adapters/                  # Port implementations
│   │   ├── embeddings/
│   │   │   ├── sentence_transformer_adapter.py
│   │   │   └── openai_adapter.py
│   │   ├── vector_stores/
│   │   │   ├── faiss_adapter.py
│   │   │   └── pinecone_adapter.py
│   │   ├── llm/
│   │   │   ├── openai_adapter.py
│   │   │   ├── anthropic_adapter.py
│   │   │   └── ollama_adapter.py
│   │   └── cache/
│   │       └── redis_adapter.py
│   ├── document_processing/      # Document utilities
│   │   ├── loaders/
│   │   └── chunkers/
│   └── persistence/              # Data persistence
│
├── presentation/                  # PRESENTATION LAYER
│   ├── api/                      # REST API
│   │   ├── v1/endpoints/
│   │   ├── v1/schemas/
│   │   └── dependencies.py       # DI container
│   └── ui/                       # Web UI
│
├── shared/                       # Cross-cutting concerns
│   ├── config/
│   ├── logging/
│   └── exceptions/
│
└── integrations/                 # External integrations
    └── observability/
```

## Key Concepts Explained

### 1. Domain Layer
**What**: Pure business logic with zero external dependencies

**Components**:
- **Entities**: Objects with identity and behavior (Document, Query, Answer)
- **Value Objects**: Immutable data (Embedding, Chunk)
- **Ports**: Interfaces defining what domain needs from outside world

**Example**:
```python
# src/domain/entities/query.py
class Query:
    text: str
    query_type: QueryType

    def is_valid_for_rag(self) -> bool:
        return self.query_type != QueryType.GREETING
```

**Why**: Business rules are explicit, testable, and independent of frameworks

### 2. Application Layer
**What**: Orchestrates domain entities to fulfill use cases

**Components**:
- **Use Cases**: Single-purpose business workflows
- **Services**: Complex domain logic coordination
- **DTOs**: Data transfer between layers

**Example**:
```python
# src/application/use_cases/query_documents.py
class QueryDocumentsUseCase:
    def __init__(
        self,
        embedding_port: EmbeddingPort,
        vector_store_port: VectorStorePort,
        llm_port: LLMPort,
        cache_port: CachePort
    ):
        # Depends on PORTS (interfaces), not implementations
        self.embedding = embedding_port
        self.vector_store = vector_store_port
        self.llm = llm_port
        self.cache = cache_port

    def execute(self, query: Query) -> Answer:
        # 1. Check cache
        if cached := self.cache.get_cached_answer(query):
            return cached

        # 2. Embed query
        query_embedding = self.embedding.embed_text(query.text)

        # 3. Search vector store
        results = self.vector_store.search(query_embedding, top_k=5)

        # 4. Generate answer with LLM
        answer = self.llm.generate(
            prompt=self._build_prompt(query, results),
            system_prompt=SYSTEM_PROMPT
        )

        # 5. Cache and return
        self.cache.cache_answer(query, answer)
        return answer
```

**Why**:
- **RAG Pipeline = Use Case**: It orchestrates multiple ports to fulfill the "query documents" workflow
- **Testable**: Mock all ports (no real LLM/DB needed)
- **Clear**: Single responsibility - execute the RAG workflow
- **Flexible**: Swap any adapter without touching use case

### 3. Infrastructure Layer
**What**: Implementations of ports, connects to external systems

**Components**:
- **Adapters**: Implement port interfaces
- **External Services**: LLMs, databases, caches
- **Utilities**: Document processing, chunking

**Example**:
```python
# src/infrastructure/adapters/llm/openai_adapter.py
class OpenAIAdapter(LLMPort):  # Implements LLMPort
    def __init__(self, api_key: str, model: str):
        self.client = OpenAI(api_key=api_key)
        self._model = model

    def generate(self, prompt: str, system_prompt: str = None, **kwargs) -> str:
        # Adapts OpenAI API to our port interface
        response = self.client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
            ],
            **kwargs
        )
        return response.choices[0].message.content

    @property
    def model_name(self) -> str:
        return self._model

    @property
    def provider_name(self) -> str:
        return "openai"
```

**Why**:
- Can swap OpenAI → Anthropic without changing use case
- External API changes only affect adapter
- Easy to add new adapters (Cohere, local models, etc.)

### 4. Presentation Layer
**What**: User-facing interfaces (API, UI)

**Components**:
- **API Endpoints**: FastAPI routes
- **Schemas**: Pydantic request/response models
- **Dependencies**: Dependency injection container
- **UI**: Streamlit application

**Example**:
```python
# src/presentation/api/v1/endpoints/query.py
@router.post("/query")
async def query_documents(
    request: QueryRequest,
    use_case: QueryDocumentsUseCase = Depends(get_query_use_case)
):
    query = Query(text=request.query)
    answer = use_case.execute(query)
    return answer.to_dict()
```

**Why**:
- Clean separation from business logic
- Easy to add new interfaces (CLI, gRPC, etc.)
- API changes don't affect core business logic

## Migration Strategy

### Option 1: Full Migration (Recommended for Long-Term)
**Effort**: 2-3 days
**Complexity**: High
**Benefits**: Maximum architectural benefits, industry-standard structure

**Steps**:
1. Create domain entities (Document, Query, Answer) ✅ DONE
2. Create value objects (Embedding, Chunk) ✅ DONE
3. Create port interfaces ✅ DONE
4. Create application use cases (move RAG pipeline)
5. Create infrastructure adapters (rename features/)
6. Move API/UI to presentation/
7. Create dependency injection container
8. Update all imports
9. Comprehensive testing
10. Update documentation

### Option 2: Incremental Migration (Pragmatic)
**Effort**: Ongoing, spread over weeks
**Complexity**: Medium
**Benefits**: Gradual migration, always working system

**Steps**:
1. Keep current structure mostly intact
2. Add new domain/ and application/ layers alongside current code
3. Gradually migrate use cases one by one
4. Run both old and new code in parallel
5. Deprecate old code once new is tested
6. Complete migration over time

### Option 3: Hybrid Approach (Practical)
**Effort**: 1 day
**Complexity**: Low
**Benefits**: Quick wins, improved clarity

**Steps**:
1. Keep current feature structure
2. Add domain entities and ports (for documentation/clarity)
3. Move RAG pipeline to application/use_cases/
4. Rename features/ → infrastructure/adapters/
5. Document the intended architecture
6. Migrate incrementally when touching code

## Recommendation

**Start with Option 3 (Hybrid)**, then migrate to Option 1 over time:

1. **Immediate** (today):
   - Add domain entities/ports (already done ✅)
   - Move RAG pipeline to application/use_cases/
   - Rename features → infrastructure
   - Update imports
   - Test thoroughly

2. **Next sprint**:
   - Migrate one adapter at a time to use port interfaces
   - Add adapter factory/DI container
   - Refactor use cases to depend on ports

3. **Long-term**:
   - Complete full migration to Hexagonal Architecture
   - Add more use cases as system grows
   - Enjoy architectural benefits

## Testing Strategy

### Domain Layer Tests
```python
def test_query_detects_greeting():
    query = Query(text="Hello, how are you?")
    assert query.query_type == QueryType.GREETING
    assert not query.is_valid_for_rag()
```

### Application Layer Tests (with Mocks)
```python
def test_query_use_case():
    # Mock all ports
    mock_embedding = MockEmbeddingPort()
    mock_vector_store = MockVectorStorePort()
    mock_llm = MockLLMPort()
    mock_cache = MockCachePort()

    use_case = QueryDocumentsUseCase(
        embedding_port=mock_embedding,
        vector_store_port=mock_vector_store,
        llm_port=mock_llm,
        cache_port=mock_cache
    )

    query = Query(text="What is attention mechanism?")
    answer = use_case.execute(query)

    assert answer.is_reliable()
    # Test without real LLM/DB!
```

### Infrastructure Layer Tests
```python
def test_openai_adapter():
    adapter = OpenAIAdapter(api_key=test_key, model="gpt-4")
    assert adapter.provider_name == "openai"

    response = adapter.generate(
        prompt="Test prompt",
        system_prompt="Test system"
    )
    assert isinstance(response, str)
```

## Files Created (Progress)

✅ **Domain Layer**:
- `src/domain/entities/document.py` - Document entity with validation
- `src/domain/entities/query.py` - Query entity with type detection
- `src/domain/entities/answer.py` - Answer entity with confidence
- `src/domain/value_objects/embedding.py` - Immutable embedding
- `src/domain/value_objects/chunk.py` - Immutable chunk
- `src/domain/ports/embedding_port.py` - Embedding interface
- `src/domain/ports/vector_store_port.py` - Vector store interface
- `src/domain/ports/llm_port.py` - LLM interface
- `src/domain/ports/cache_port.py` - Cache interface

⏳ **Application Layer** (TODO):
- `src/application/use_cases/query_documents.py` - RAG use case
- `src/application/use_cases/index_documents.py` - Indexing use case
- `src/application/dto/` - Data transfer objects

⏳ **Infrastructure Layer** (TODO):
- Rename `features/` → `infrastructure/adapters/`
- Create adapter implementations of ports

⏳ **Presentation Layer** (TODO):
- Move `api/` → `presentation/api/`
- Move `ui/` → `presentation/ui/`

## Next Steps

1. **Review this plan** and decide on migration strategy
2. **Run tests** on created domain entities
3. **Choose Option 3** for quick practical wins, or **Option 1** for complete migration
4. **Complete migration** based on chosen option
5. **Update documentation** with new architecture

## Questions to Answer

1. **Timeline**: How quickly do you need this done?
2. **Risk tolerance**: Prefer safe incremental migration or fast complete rewrite?
3. **Team size**: Solo or team project? (affects migration approach)
4. **Production status**: Is this in production? (affects migration risk)

## References

- **Hexagonal Architecture**: Alistair Cockburn, 2005
- **Clean Architecture**: Robert C. Martin, 2017
- **Domain-Driven Design**: Eric Evans, 2003
- **FastAPI + Clean Architecture**: [Cosmic Python](https://www.cosmicpython.com/)
- **Python Ports & Adapters**: [Arquitetura Hexagonal](https://netflixtechblog.com/ready-for-changes-with-hexagonal-architecture-b315ec967749)
