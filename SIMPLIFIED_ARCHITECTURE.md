# Simplified Architecture - Clean & Clear Structure

## Overview

This codebase follows **Hexagonal Architecture** (Ports & Adapters) combined with **Clean Architecture** principles, using **simplified, intuitive naming** instead of Domain-Driven Design jargon.

## Directory Structure

```
src/
├── domain/                          # Core Business Logic (No External Dependencies)
│   ├── entities/                    # Business objects with identity
│   │   ├── document.py             # Document with validation rules
│   │   ├── query.py                # Query with type detection
│   │   └── answer.py               # Answer with confidence scoring
│   │
│   ├── values/                      # Immutable data (formerly "value_objects")
│   │   ├── embedding.py            # Vector embeddings
│   │   └── chunk.py                # Document chunks
│   │
│   └── interfaces/                  # External contracts (formerly "ports")
│       ├── embedding.py            # EmbeddingInterface
│       ├── vector_store.py         # VectorStoreInterface
│       ├── llm.py                  # LLMInterface
│       └── cache.py                # CacheInterface
│
├── application/                     # Business Workflows
│   ├── use_cases/                  # User stories / workflows
│   │   ├── query_documents.py     # RAG pipeline (main use case)
│   │   ├── index_documents.py     # Document indexing
│   │   └── generate_questions.py  # Question generation
│   │
│   ├── services/                   # Domain services
│   │   ├── retrieval_service.py
│   │   └── context_service.py
│   │
│   └── dto/                        # Data Transfer Objects
│       ├── query_request.py
│       └── query_response.py
│
├── infrastructure/                  # External Services & Adapters
│   ├── adapters/                   # Interface implementations
│   │   ├── embeddings/
│   │   │   ├── sentence_transformer.py  # Implements EmbeddingInterface
│   │   │   └── openai_embeddings.py
│   │   │
│   │   ├── vector_stores/
│   │   │   ├── faiss_adapter.py         # Implements VectorStoreInterface
│   │   │   ├── pinecone_adapter.py
│   │   │   └── qdrant_adapter.py
│   │   │
│   │   ├── llm/
│   │   │   ├── openai_adapter.py        # Implements LLMInterface
│   │   │   ├── anthropic_adapter.py
│   │   │   └── ollama_adapter.py
│   │   │
│   │   └── cache/
│   │       ├── redis_adapter.py         # Implements CacheInterface
│   │       └── memory_adapter.py
│   │
│   ├── document_processing/        # Document utilities
│   │   ├── loaders/
│   │   │   ├── pdf_loader.py
│   │   │   ├── txt_loader.py
│   │   │   └── docx_loader.py
│   │   └── chunkers/
│   │       ├── basic_chunker.py
│   │       └── context_aware_chunker.py
│   │
│   └── persistence/                # Data storage
│       └── vector_db/
│
├── presentation/                    # User Interfaces
│   ├── api/                        # REST API (FastAPI)
│   │   ├── v1/
│   │   │   ├── endpoints/
│   │   │   │   ├── query.py
│   │   │   │   ├── index.py
│   │   │   │   └── health.py
│   │   │   └── schemas/
│   │   │       ├── query_schema.py
│   │   │       └── response_schema.py
│   │   └── dependencies.py         # Dependency injection
│   │
│   └── ui/                         # Web UI (Streamlit)
│       └── app.py
│
├── shared/                          # Cross-cutting concerns
│   ├── config/                     # Configuration
│   │   └── settings.py
│   ├── logging/                    # Logging
│   │   └── logger.py
│   └── exceptions/                 # Custom exceptions
│       └── domain_exceptions.py
│
└── integrations/                    # External integrations
    └── observability/
        ├── metrics.py              # Prometheus
        └── tracing.py              # Langfuse
```

## Key Concepts (Simplified Explanations)

### 1. Domain Layer

**What**: Core business logic with ZERO external dependencies.

**Components**:

#### Entities
Objects with **identity** that can change over time.

```python
# src/domain/entities/document.py
class Document:
    """Has an ID - same document even if content changes"""
    id: str
    content: str

    def is_valid_for_indexing(self) -> bool:
        """Business rule: minimum 10 chars, must have source"""
        return len(self.content) >= 10 and self.source is not None
```

#### Values (Immutable Data)
Data defined by its **value**, not identity. Cannot change.

```python
# src/domain/values/embedding.py
@dataclass(frozen=True)  # Immutable
class Embedding:
    """Same values = same embedding. Cannot modify."""
    vector: tuple        # Tuple is immutable
    dimension: int

    def cosine_similarity(self, other: Embedding) -> float:
        """Values can have methods"""
        pass
```

#### Interfaces (External Contracts)
Define **what** the domain needs from the outside world, not **how**.

```python
# src/domain/interfaces/llm.py
class LLMInterface(ABC):
    """What we need from any LLM provider"""

    @abstractmethod
    def generate(self, prompt: str, system_prompt: str) -> str:
        """Any LLM must be able to generate text"""
        pass
```

### 2. Application Layer

**What**: Orchestrates domain objects to fulfill business workflows.

#### Use Cases
Single-purpose business workflows (user stories).

```python
# src/application/use_cases/query_documents.py
class QueryDocumentsUseCase:
    """
    USE CASE: As a user, I want to query documents and get answers.
    This is where the RAG pipeline logic lives!
    """

    def __init__(
        self,
        embedding: EmbeddingInterface,      # Depends on interface
        vector_store: VectorStoreInterface, # Not specific implementation
        llm: LLMInterface,
        cache: CacheInterface
    ):
        self.embedding = embedding
        self.vector_store = vector_store
        self.llm = llm
        self.cache = cache

    def execute(self, query: Query) -> Answer:
        """Execute RAG workflow"""
        # 1. Check cache
        if cached := self.cache.get_cached_answer(query):
            return cached

        # 2. Embed query
        query_embedding = self.embedding.embed_text(query.text)

        # 3. Search
        chunks = self.vector_store.search(query_embedding, top_k=5)

        # 4. Generate answer
        answer_text = self.llm.generate(
            prompt=self._build_prompt(query, chunks),
            system_prompt=SYSTEM_PROMPT
        )

        # 5. Create answer entity
        answer = Answer(
            query_text=query.text,
            answer_text=answer_text,
            sources=chunks
        )

        # 6. Cache
        self.cache.cache_answer(query, answer)

        return answer
```

**Why this is powerful**:
- Can test with mocks (no real LLM/DB)
- Swap OpenAI → Anthropic without changing this code
- Business logic is explicit and clear

### 3. Infrastructure Layer

**What**: Implementations of interfaces. Connects to external systems.

#### Adapters
Implement the domain interfaces for specific technologies.

```python
# src/infrastructure/adapters/llm/openai_adapter.py
class OpenAIAdapter(LLMInterface):
    """Adapts OpenAI API to our LLMInterface"""

    def __init__(self, api_key: str, model: str):
        self.client = OpenAI(api_key=api_key)
        self._model = model

    def generate(self, prompt: str, system_prompt: str, **kwargs) -> str:
        """Implements LLMInterface using OpenAI"""
        response = self.client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
            ]
        )
        return response.choices[0].message.content

    @property
    def model_name(self) -> str:
        return self._model

    @property
    def provider_name(self) -> str:
        return "openai"
```

**Easy to swap**:
```python
# Change from OpenAI to Anthropic - just change the adapter!
# Use case code stays exactly the same

# OpenAI
llm = OpenAIAdapter(api_key=key, model="gpt-4")

# Anthropic
llm = AnthropicAdapter(api_key=key, model="claude-3-5-sonnet")

# Same use case works with both!
use_case = QueryDocumentsUseCase(llm=llm, ...)
```

### 4. Presentation Layer

**What**: User-facing interfaces (API, UI).

```python
# src/presentation/api/v1/endpoints/query.py
@router.post("/query")
async def query_documents(
    request: QueryRequest,
    use_case: QueryDocumentsUseCase = Depends(get_query_use_case)
):
    """API endpoint - just delegates to use case"""

    # Convert API request to domain entity
    query = Query(text=request.query)

    # Execute use case (all business logic is there)
    answer = use_case.execute(query)

    # Convert domain entity to API response
    return answer.to_dict()
```

## Dependency Flow (The Key Rule)

```
┌─────────────────────────────────────┐
│  Presentation (API, UI)              │
│  ├─ FastAPI endpoints                │
│  └─ Streamlit UI                     │
└───────────────┬─────────────────────┘
                │ depends on
                ▼
┌─────────────────────────────────────┐
│  Application (Use Cases)             │
│  ├─ QueryDocumentsUseCase ← RAG!    │
│  ├─ IndexDocumentsUseCase            │
│  └─ GenerateQuestionsUseCase         │
└───────────────┬─────────────────────┘
                │ depends on
                ▼
┌─────────────────────────────────────┐
│  Domain (Core Logic)                 │
│  ├─ Entities (Document, Query)       │
│  ├─ Values (Embedding, Chunk)        │
│  └─ Interfaces (LLM, VectorStore)    │ ←── NO DEPENDENCIES!
└─────────────────────────────────────┘
                ▲ implements
                │
┌─────────────────────────────────────┐
│  Infrastructure (Adapters)           │
│  ├─ OpenAIAdapter                    │
│  ├─ FAISSAdapter                     │
│  └─ RedisAdapter                     │
└─────────────────────────────────────┘
```

**The Rule**: Dependencies point INWARD
- Presentation → Application → Domain ← Infrastructure
- Domain has NO dependencies (pure business logic)
- Infrastructure implements domain interfaces

## Benefits in Practice

### 1. Easy Testing
```python
# Test use case WITHOUT real LLM or database!
def test_query_use_case():
    # Create mock implementations
    mock_llm = MockLLM(response="Test answer")
    mock_vector_store = MockVectorStore()
    mock_embedding = MockEmbedding()
    mock_cache = MockCache()

    # Create use case with mocks
    use_case = QueryDocumentsUseCase(
        llm=mock_llm,
        vector_store=mock_vector_store,
        embedding=mock_embedding,
        cache=mock_cache
    )

    # Test business logic
    query = Query(text="What is AI?")
    answer = use_case.execute(query)

    assert answer.answer_text == "Test answer"
    # No API calls! No database! No costs!
```

### 2. Easy Provider Switching
```python
# Switch LLM providers by just changing the adapter
# No code changes in use cases!

# Development: Use Ollama (free, local)
llm = OllamaAdapter(model="llama3.2")

# Production: Use OpenAI
llm = OpenAIAdapter(api_key=key, model="gpt-4")

# Same use case works with both
use_case = QueryDocumentsUseCase(llm=llm, ...)
```

### 3. Easy to Add New Features
```python
# Add new use case: Generate questions from documents
class GenerateQuestionsUseCase:
    def __init__(
        self,
        llm: LLMInterface,
        vector_store: VectorStoreInterface
    ):
        self.llm = llm
        self.vector_store = vector_store

    def execute(self, document: Document) -> List[str]:
        chunks = self.vector_store.get_document_chunks(document.id)
        context = " ".join([c.text for c in chunks[:5]])

        questions = self.llm.generate(
            prompt=f"Generate 5 questions about:\n{context}",
            system_prompt="You are a question generator."
        )

        return questions.split("\n")
```

## Migration from Current Structure

### Current (Confusing)
```
src/features/
├── rag/pipeline.py              ← USE CASE in wrong place
├── embeddings/service.py        ← Infrastructure adapter
├── vector_search/stores/faiss.py ← Infrastructure adapter
└── llm/providers/client.py      ← Infrastructure adapter
```

### Target (Clear)
```
src/
├── domain/
│   ├── entities/
│   ├── values/
│   └── interfaces/
│
├── application/
│   └── use_cases/
│       └── query_documents.py   ← RAG pipeline HERE ✓
│
└── infrastructure/
    └── adapters/
        ├── embeddings/          ← Moved from features/
        ├── vector_stores/       ← Moved from features/
        └── llm/                 ← Moved from features/
```

## Quick Reference

| Old Name | New Name | Why? |
|----------|----------|------|
| `ports/` | `interfaces/` | Clearer - everyone knows what an interface is |
| `value_objects/` | `values/` | Shorter, still clear |
| `features/` | `infrastructure/adapters/` | Accurate - these are adapters, not features |
| `EmbeddingPort` | `EmbeddingInterface` | Clearer |
| `RAG Pipeline` location | `application/use_cases/` | Correct layer - it's a use case |

## Key Takeaways

1. **Domain** = Pure business logic (entities, values, interfaces)
2. **Application** = Business workflows (use cases) - **RAG lives here!**
3. **Infrastructure** = External services (adapters for OpenAI, FAISS, Redis)
4. **Presentation** = User interfaces (API, UI)

5. **Entities** = Business objects with identity (can change)
6. **Values** = Immutable data (defined by value)
7. **Interfaces** = Contracts for external services

8. **Dependencies flow inward** (Presentation → Application → Domain ← Infrastructure)
9. **Domain has ZERO dependencies** (pure business logic)
10. **Easy to test, swap providers, add features**

## Next Steps

1. ✅ Domain layer created (entities, values, interfaces)
2. ⏳ Create use cases (move RAG pipeline)
3. ⏳ Move features/ to infrastructure/adapters/
4. ⏳ Move api/ to presentation/api/
5. ⏳ Update all imports
6. ⏳ Test thoroughly
7. ⏳ Deploy!
