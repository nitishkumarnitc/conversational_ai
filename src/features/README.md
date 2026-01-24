# Features Directory

This directory contains self-contained feature modules following a plugin architecture.
Each feature is independent and can be easily added, removed, or replaced.

## Current Features

### 📄 Document Processing (`document_processing/`)
- Document loading (PDF, TXT, CSV)
- Chunking strategies
- Context-aware chunking
- Enhanced multi-modal loading

### 🔢 Embeddings (`embeddings/`)
- Embedding generation service
- **Plugin Point**: `providers/` - Add new embedding providers
  - Current: SentenceTransformers
  - Easy to add: OpenAI, Cohere, custom models

### 🔍 Vector Search (`vector_search/`)
- Vector similarity search
- Hybrid search (BM25 + semantic)
- Re-ranking
- Query enhancement
- **Plugin Point**: `stores/` - Add new vector stores
  - Current: FAISS
  - Easy to add: Pinecone, Weaviate, Qdrant, Milvus

### 🤖 LLM (`llm/`)
- LLM context management
- Token counting and budgeting
- **Plugin Point**: `providers/` - Add new LLM providers
  - Current: OpenAI, Anthropic, Ollama (in client.py)
  - Easy to add: Gemini, Mistral, custom models

### 🔗 RAG (`rag/`)
- RAG pipeline orchestration
- Retrieval and generation coordination

### 💾 Caching (`caching/`)
- Semantic caching
- **Plugin Point**: `backends/` - Add new cache backends
  - Current: Redis
  - Easy to add: Memcached, DynamoDB, in-memory

### ❓ Question Generation (`question_generation/`)
- Suggested question generation
- Dynamic question creation

## Adding a New Feature

### Step 1: Create Feature Directory
```bash
mkdir -p src/features/my_new_feature
touch src/features/my_new_feature/__init__.py
```

### Step 2: Implement Feature
```python
# src/features/my_new_feature/service.py
from src.core.shared.logger import get_logger

logger = get_logger(__name__)

class MyFeatureService:
    def __init__(self):
        logger.info("Initializing MyFeatureService")

    def do_something(self):
        # Your implementation
        pass
```

### Step 3: Add Tests
```python
# tests/features/test_my_new_feature.py
def test_my_feature():
    service = MyFeatureService()
    result = service.do_something()
    assert result is not None
```

### Step 4: Integrate in API (if needed)
```python
# src/api/routes/my_feature.py
from fastapi import APIRouter
from src.features.my_new_feature.service import MyFeatureService

router = APIRouter(prefix="/my-feature", tags=["My Feature"])

@router.get("/")
def get_feature():
    service = MyFeatureService()
    return service.do_something()
```

## Adding a New Provider/Plugin

### Example: Adding a New Embedding Provider

1. **Create provider file**:
```python
# src/features/embeddings/providers/openai_embeddings.py
from src.core.domain.protocols import EmbeddingProvider
import numpy as np
from openai import OpenAI

class OpenAIEmbeddingProvider(EmbeddingProvider):
    def __init__(self, model: str = "text-embedding-3-small"):
        self.client = OpenAI()
        self.model = model

    def embed_text(self, text: str) -> np.ndarray:
        response = self.client.embeddings.create(
            input=text,
            model=self.model
        )
        return np.array(response.data[0].embedding)

    def embed_batch(self, texts: List[str]) -> np.ndarray:
        response = self.client.embeddings.create(
            input=texts,
            model=self.model
        )
        return np.array([r.embedding for r in response.data])

    @property
    def dimension(self) -> int:
        return 1536  # text-embedding-3-small dimension
```

2. **Use it in your code**:
```python
from src.features.embeddings.providers.openai_embeddings import OpenAIEmbeddingProvider

# Easy to swap providers!
provider = OpenAIEmbeddingProvider()
embedding = provider.embed_text("Hello, world!")
```

## Best Practices

1. **Self-Contained**: Each feature should be independent
2. **Follow Protocols**: Implement abstract interfaces from `core/domain/protocols.py`
3. **Plugin Architecture**: Use `providers/` subdirectories for swappable components
4. **Clear Naming**: Use descriptive names for files and classes
5. **Documentation**: Add docstrings and comments
6. **Tests**: Write unit tests for each feature
7. **Logging**: Use `src.core.shared.logger` for consistent logging

## Feature Dependencies

Features can depend on each other, but avoid circular dependencies:
- ✅ `rag/` can depend on `embeddings/`, `vector_search/`, `llm/`
- ✅ `caching/` can be used by any feature
- ❌ Don't create circular dependencies (A → B → A)

## Migration from Old Structure

Old structure → New structure:
- `services/document/` → `features/document_processing/`
- `services/embedding/` → `features/embeddings/`
- `services/retrieval/` → `features/vector_search/`
- `services/llm/` → `features/llm/`
- `services/rag/` → `features/rag/`
- `services/cache/` → `features/caching/`
- `infrastructure/storage/` → `features/vector_search/stores/`
- `infrastructure/generators/` → `features/question_generation/`
