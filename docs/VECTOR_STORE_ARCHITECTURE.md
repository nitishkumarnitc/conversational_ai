# Vector Store Architecture

## Overview

The vector store system uses a **plugin architecture** with a factory pattern, allowing seamless switching between different vector database implementations.

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                         RAG Pipeline                             │
│                   (application/use_cases)                        │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         │ Uses VectorStore interface
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                    VectorStore (Protocol)                        │
│                 (domain/interfaces/protocols.py)                 │
│                                                                   │
│  Methods:                                                        │
│    - add_documents(embeddings, metadata)                        │
│    - search(query_embedding, top_k, threshold)                  │
│    - save(path) / load(path)                                    │
│    - clear()                                                     │
│    - size property                                               │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         │ Implemented by
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                   Vector Store Factory                           │
│         (infrastructure/adapters/vector_stores/factory.py)       │
│                                                                   │
│  create_vector_store(type, **config) → VectorStore              │
│                                                                   │
│  Reads from: settings.vector_store.provider                     │
└────────────────────────┬────────────────────────────────────────┘
                         │
        ┌────────────────┼────────────────┬────────────────┐
        │                │                │                │
        ▼                ▼                ▼                ▼
┌──────────────┐ ┌──────────────┐ ┌──────────────┐ ┌──────────────┐
│    FAISS     │ │   Qdrant     │ │  Pinecone    │ │   Milvus     │
│ VectorStore  │ │ VectorStore  │ │ VectorStore  │ │ VectorStore  │
├──────────────┤ ├──────────────┤ ├──────────────┤ ├──────────────┤
│              │ │              │ │              │ │              │
│  Local       │ │ Local/Cloud  │ │ Cloud Only   │ │ Self-hosted  │
│  In-memory   │ │ HTTP API     │ │ Managed      │ │ Distributed  │
│  Fast        │ │ Filtering    │ │ Serverless   │ │ Scalable     │
│              │ │              │ │              │ │              │
│  Max: ~1M    │ │ Max: ~10M    │ │ Unlimited    │ │ Billions     │
└──────────────┘ └──────────────┘ └──────────────┘ └──────────────┘
        │                │                │                │
        └────────────────┴────────────────┴────────────────┘
                         │
                         ▼
            Stores embedding vectors + metadata
```

## Configuration Flow

```
.env file
    ↓
VECTOR_STORE_PROVIDER=qdrant
QDRANT_HOST=localhost
QDRANT_PORT=6333
    ↓
settings.py (VectorStoreConfig)
    ↓
Loads configuration into Settings object
    ↓
factory.py reads settings.vector_store
    ↓
Creates appropriate VectorStore instance
    ↓
Returns to RAG Pipeline
    ↓
RAG Pipeline uses VectorStore interface
```

## Data Flow

```
1. Document Ingestion:
   ┌──────────────┐
   │  Documents   │
   │ (PDF, DOCX)  │
   └──────┬───────┘
          │
          ▼
   ┌──────────────┐
   │   Chunker    │  → Splits into chunks
   └──────┬───────┘
          │
          ▼
   ┌──────────────┐
   │  Embedding   │  → Generate embeddings
   │   Service    │     (sentence-transformers)
   └──────┬───────┘
          │
          ▼
   ┌──────────────┐
   │ VectorStore  │  → Store vectors + metadata
   │   (FAISS/    │
   │   Qdrant/    │
   │   etc.)      │
   └──────────────┘

2. Query Processing:
   ┌──────────────┐
   │ User Query   │
   └──────┬───────┘
          │
          ▼
   ┌──────────────┐
   │  Embedding   │  → Embed query
   │   Service    │
   └──────┬───────┘
          │
          ▼
   ┌──────────────┐
   │ VectorStore  │  → Search similar vectors
   │   .search()  │
   └──────┬───────┘
          │
          ▼
   ┌──────────────┐
   │  Retrieved   │  → Return top-k documents
   │  Documents   │
   └──────┬───────┘
          │
          ▼
   ┌──────────────┐
   │     LLM      │  → Generate answer
   └──────┬───────┘
          │
          ▼
   ┌──────────────┐
   │   Response   │
   └──────────────┘
```

## Deployment Scenarios

### Scenario 1: Local Development
```
┌─────────────────────────────────────┐
│        Developer Machine             │
│  ┌────────────────────────────────┐ │
│  │  Docker Compose                │ │
│  │  ┌──────┐  ┌──────┐  ┌──────┐ │ │
│  │  │ API  │  │Redis │  │FAISS │ │ │
│  │  └──────┘  └──────┘  └──────┘ │ │
│  │  (All in-memory/local)        │ │
│  └────────────────────────────────┘ │
└─────────────────────────────────────┘
```

### Scenario 2: Small Production (Qdrant)
```
┌─────────────────────────────────────┐
│        Cloud Server                  │
│  ┌────────────────────────────────┐ │
│  │  Docker Compose                │ │
│  │  ┌──────┐  ┌──────┐  ┌──────┐ │ │
│  │  │ API  │  │Redis │  │Qdrant│ │ │
│  │  └──────┘  └──────┘  └──┬───┘ │ │
│  │                         │     │ │
│  │                    ┌────▼───┐ │ │
│  │                    │ Volume │ │ │
│  │                    └────────┘ │ │
│  └────────────────────────────────┘ │
└─────────────────────────────────────┘
```

### Scenario 3: Managed Cloud (Pinecone)
```
┌──────────────────┐           ┌─────────────────┐
│  Your Server     │           │  Pinecone Cloud │
│  ┌────────────┐  │   API     │  ┌────────────┐ │
│  │    API     │──┼───────────┼─▶│   Index    │ │
│  └────────────┘  │  Calls    │  │ (Managed)  │ │
│  ┌────────────┐  │           │  └────────────┘ │
│  │   Redis    │  │           │  Auto-scaling   │
│  └────────────┘  │           │  Multi-AZ       │
└──────────────────┘           └─────────────────┘
```

### Scenario 4: Large Scale (Milvus Cluster)
```
┌─────────────────────────────────────────────────┐
│               Production Cluster                 │
│  ┌────────────┐    ┌─────────────────────────┐ │
│  │  API (3x)  │───▶│  Milvus Cluster         │ │
│  └────────────┘    │  ┌──────┐  ┌──────┐     │ │
│  ┌────────────┐    │  │Node 1│  │Node 2│ ... │ │
│  │ Redis (HA) │    │  └───┬──┘  └───┬──┘     │ │
│  └────────────┘    │      │         │        │ │
│                    │  ┌───▼─────────▼───┐    │ │
│                    │  │  Shared Storage  │    │ │
│                    │  │  (MinIO/S3)      │    │ │
│                    │  └──────────────────┘    │ │
│                    └─────────────────────────┘ │
│                                                 │
│  Handles: Billions of vectors, GPU accel      │
└─────────────────────────────────────────────────┘
```

## Implementation Details

### Interface Contract
All vector stores must implement:

```python
class VectorStore(ABC):
    @abstractmethod
    def add_documents(self, embeddings: np.ndarray, metadata: List[Dict])
    
    @abstractmethod
    def search(self, query_embedding: np.ndarray, top_k: int, threshold: float)
    
    @abstractmethod
    def save(self, path: str)
    
    @abstractmethod
    def load(self, path: str)
    
    @abstractmethod
    def clear(self)
    
    @property
    @abstractmethod
    def size(self) -> int
```

### Factory Pattern
```python
def create_vector_store(store_type: str, **config) -> VectorStore:
    if store_type == "faiss":
        return FAISSVectorStore(...)
    elif store_type == "qdrant":
        return QdrantVectorStore(...)
    elif store_type == "pinecone":
        return PineconeVectorStore(...)
    elif store_type == "milvus":
        return MilvusVectorStore(...)
```

### Configuration Hierarchy
```
Environment Variables (.env)
    ↓
Settings (Pydantic validation)
    ↓
VectorStoreConfig
    ↓
Factory (creates instance)
    ↓
VectorStore (used by RAG pipeline)
```

## Scalability Path

```
Start:  FAISS (< 100K vectors)
  ↓
Grow:   Qdrant Local (100K - 1M vectors)
  ↓
Scale:  Qdrant Cloud or Pinecone (1M - 10M vectors)
  ↓
Massive: Milvus Cluster (10M+ vectors, billions)
```

## Benefits of This Architecture

1. **Loose Coupling**: RAG pipeline doesn't depend on specific vector DB
2. **Easy Testing**: Mock VectorStore for unit tests
3. **Gradual Migration**: Start local, move to cloud when needed
4. **Cost Optimization**: Choose based on scale and budget
5. **Future-Proof**: Add new vector stores without changing RAG code

## Key Design Principles

1. **Interface Segregation**: Single, focused interface
2. **Dependency Inversion**: Depend on abstractions, not implementations
3. **Open/Closed**: Open for extension (new stores), closed for modification
4. **Single Responsibility**: Each store handles its own client logic
5. **Factory Pattern**: Centralized creation logic
