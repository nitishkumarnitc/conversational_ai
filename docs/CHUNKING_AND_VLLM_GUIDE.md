# Chunking Strategies & vLLM Integration Guide

## 📚 Current Chunking Implementation

### What You Have Now

**Location:** `src/features/document_processing/chunker.py`

**Currently Using:** ❌ **Basic RecursiveCharacterTextSplitter** (NOT context-aware)

```python
class DocumentChunker:
    def __init__(self, chunk_size=512, chunk_overlap=50):
        self.chunk_size = 512       # characters
        self.chunk_overlap = 50     # 10% overlap

    def chunk_document(self, document: Document):
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", ". ", " ", ""]  # Priority order
        )

        chunks = text_splitter.split_text(document.content)
```

**How it works:**
```
Document: "Python is great.\n\nIt has many features.\n\nVery popular."

Step 1: Try splitting on "\n\n" (paragraphs)
→ ["Python is great.", "It has many features.", "Very popular."]

Step 2: If chunk > 512 chars, try "\n" (newlines)
Step 3: If still > 512, try ". " (sentences)
Step 4: If still > 512, try " " (words)
Step 5: If still > 512, split by character

Result: Chunks respect semantic boundaries when possible
```

**Limitations:**
- ❌ Ignores document structure (headers, code blocks, lists)
- ❌ No special handling for different content types
- ❌ Splits based on character count, not semantic meaning
- ❌ May split in middle of code blocks or tables
- ❌ No preservation of section context

---

## 🎯 Context-Aware Chunking (Available but NOT Used)

### What You Already Have ✅

**Location:** `src/features/document_processing/context_aware_chunker.py`

**Status:** ⚠️ **Code exists but NOT integrated in production!**

```python
class ContextAwareChunker:
    """
    Advanced chunker that:
    - Respects paragraph boundaries
    - Splits on sentence boundaries
    - Maintains semantic coherence
    - Preserves section headers with content
    - Handles special content (code blocks, lists, tables)
    """
```

### Key Features

#### 1. **Section Detection** (Lines 44-81)

Detects different content types:
- **Code blocks:** ` ```python ... ``` ` or inline `` `code` ``
- **Lists:** Lines starting with `•`, `-`, `*`, or `1.`, `2.`
- **Headers:** Short lines (<100 chars), ALL CAPS, or ending with `:`
- **Paragraphs:** Regular text separated by `\n\n`

```python
# Example detection:
input_text = """
# Introduction

Python is a programming language.

## Features:
- Easy to learn
- Versatile
- Large community

```python
print("Hello World")
```
"""

# Detected sections:
[
    {"text": "# Introduction", "type": "header"},
    {"text": "Python is a programming language.", "type": "paragraph"},
    {"text": "## Features:", "type": "header"},
    {"text": "- Easy to learn\n- Versatile\n- Large community", "type": "list"},
    {"text": "```python\nprint(\"Hello World\")\n```", "type": "code"}
]
```

#### 2. **Special Content Handling** (Lines 88-107)

**Headers:**
- Keep with next chunk (provide context)
- Don't split if < chunk_size

**Code blocks:**
- NEVER split (preserve syntax)
- Allow up to 1.5× chunk_size to keep intact

**Lists:**
- Keep together if possible
- Preserve bullet structure

```python
# Example:
Header: "## Python Installation"
Paragraph: "To install Python, follow these steps..."

# Result: Header + Paragraph in same chunk
Chunk 1: """
## Python Installation

To install Python, follow these steps...
"""
```

#### 3. **Sentence-Aware Splitting** (Lines 109-154)

For regular text, splits on sentence boundaries:

```python
# Input (600 chars, exceeds 512 limit):
"Python is a high-level programming language. It was created by Guido van Rossum.
Python emphasizes code readability. It uses significant whitespace. Python is
dynamically typed. It supports multiple programming paradigms."

# Standard chunker would split at char 512 (mid-sentence):
Chunk 1: "Python is a high-level programming language. It was created by Guido
van Rossum. Python emphasizes code readability. It uses significant whitespace.
Python is dynami"  # ❌ BROKEN SENTENCE

# Context-aware splits on sentence boundary:
Chunk 1: "Python is a high-level programming language. It was created by Guido
van Rossum. Python emphasizes code readability. It uses significant whitespace."
# ✅ Complete sentences

Chunk 2 (with overlap): "It uses significant whitespace. Python is dynamically
typed. It supports multiple programming paradigms."
# ✅ Smooth transition
```

#### 4. **Smart Overlap** (Lines 171-186)

Takes last complete sentences that fit in overlap window:

```
Chunk 1: "Sentence A. Sentence B. Sentence C."
Overlap size: 50 chars

Chunk 2: "Sentence C. Sentence D."  # Sentence C repeated for context
```

---

## 🔄 Switching to Context-Aware Chunking

### Implementation (15 minutes)

#### **Step 1: Update Initialization Script** (5 min)

**File:** `scripts/init_index.py`

```python
# Before (current):
from src.document_processing.chunker import DocumentChunker

chunker = DocumentChunker(
    chunk_size=settings.rag.chunk_size,
    chunk_overlap=settings.rag.chunk_overlap
)

# After (context-aware):
from src.document_processing.context_aware_chunker import ContextAwareChunker

chunker = ContextAwareChunker(
    chunk_size=settings.rag.chunk_size,
    chunk_overlap=settings.rag.chunk_overlap,
    min_chunk_size=100  # Don't create tiny chunks
)
```

#### **Step 2: Update Configuration** (5 min)

**File:** `src/core/config/settings.py`

```python
class RAGConfig(BaseModel):
    # Chunking
    chunk_size: int = Field(default=512, gt=0)
    chunk_overlap: int = Field(default=50, ge=0)
    min_chunk_size: int = Field(default=100, gt=0)  # NEW

    use_context_aware_chunking: bool = Field(
        default=True,  # NEW
        description="Use context-aware chunking (respects semantic boundaries)"
    )
```

**File:** `.env`

```bash
# Chunking Configuration
CHUNK_SIZE=512
CHUNK_OVERLAP=50
MIN_CHUNK_SIZE=100
USE_CONTEXT_AWARE_CHUNKING=true
```

#### **Step 3: Conditional Chunker Selection** (5 min)

Make it configurable:

```python
# scripts/init_index.py or src/api/main.py initialization

from src.config.settings import settings

if settings.rag.use_context_aware_chunking:
    from src.document_processing.context_aware_chunker import ContextAwareChunker
    chunker = ContextAwareChunker(
        chunk_size=settings.rag.chunk_size,
        chunk_overlap=settings.rag.chunk_overlap,
        min_chunk_size=settings.rag.min_chunk_size
    )
    logger.info("Using context-aware chunking")
else:
    from src.document_processing.chunker import DocumentChunker
    chunker = DocumentChunker(
        chunk_size=settings.rag.chunk_size,
        chunk_overlap=settings.rag.chunk_overlap
    )
    logger.info("Using standard recursive chunking")
```

#### **Step 4: Re-index Documents**

After switching, re-index to use new chunking:

```bash
# Clear old index
docker-compose exec api python -c "from src.vector_store.faiss_store import FAISSVectorStore; FAISSVectorStore('data/vector_db').delete_all()"

# Re-index with context-aware chunks
docker-compose exec api python scripts/init_index.py
```

---

## 📊 Chunking Strategy Comparison

| Feature | RecursiveCharacterTextSplitter | ContextAwareChunker |
|---------|-------------------------------|---------------------|
| **Paragraph boundaries** | ✅ Yes | ✅ Yes |
| **Sentence boundaries** | ✅ Yes (as separator) | ✅ Yes (primary) |
| **Code block detection** | ❌ No | ✅ Yes |
| **List handling** | ❌ No | ✅ Yes |
| **Header preservation** | ❌ No | ✅ Yes |
| **Table handling** | ❌ No | ⚠️ Partial |
| **Semantic coherence** | ⚠️ Basic | ✅ Strong |
| **Speed** | ⚡ Faster | ⚡ Slightly slower |
| **Chunk quality** | 7/10 | 9/10 |
| **Best for** | General text | Technical docs, code, structured content |

---

## 🚀 Advanced Chunking Strategies

### 1. **Semantic Chunking with Embeddings**

Split based on semantic similarity, not just structure.

**Concept:**
```
1. Embed each sentence
2. Calculate similarity between consecutive sentences
3. Split when similarity drops (topic change)

Example:
Sentence 1: "Python is a programming language"
Sentence 2: "It was created in 1991"  → Similarity: 0.85 (same topic)
Sentence 3: "JavaScript is also popular"  → Similarity: 0.45 (NEW TOPIC!)
                                            ↑ SPLIT HERE
```

**Implementation:**

```python
# File: src/features/document_processing/semantic_chunker.py

from typing import List
import numpy as np
from src.embeddings.embedding_service import EmbeddingService

class SemanticChunker:
    """
    Chunk based on semantic similarity between sentences.

    Advantages:
    - Perfect topic boundaries
    - Semantically coherent chunks
    - No mid-topic splits

    Disadvantages:
    - Requires embedding every sentence (slow)
    - Variable chunk sizes
    """

    def __init__(
        self,
        embedding_service: EmbeddingService,
        similarity_threshold: float = 0.5,
        min_chunk_size: int = 100,
        max_chunk_size: int = 1000
    ):
        self.embedding_service = embedding_service
        self.similarity_threshold = similarity_threshold
        self.min_chunk_size = min_chunk_size
        self.max_chunk_size = max_chunk_size

    def chunk_document(self, document: Document) -> List[Document]:
        """Chunk document based on semantic similarity"""

        # Split into sentences
        sentences = self._split_sentences(document.content)

        # Embed all sentences
        embeddings = [
            self.embedding_service.embed_text(sent)
            for sent in sentences
        ]

        # Calculate similarity between consecutive sentences
        similarities = []
        for i in range(len(embeddings) - 1):
            sim = self._cosine_similarity(embeddings[i], embeddings[i+1])
            similarities.append(sim)

        # Find split points (where similarity drops below threshold)
        split_indices = [0]
        for i, sim in enumerate(similarities):
            if sim < self.similarity_threshold:
                split_indices.append(i + 1)
        split_indices.append(len(sentences))

        # Create chunks
        chunks = []
        for i in range(len(split_indices) - 1):
            start = split_indices[i]
            end = split_indices[i + 1]

            chunk_text = " ".join(sentences[start:end])

            # Enforce size constraints
            if len(chunk_text) < self.min_chunk_size:
                # Merge with next chunk
                continue
            elif len(chunk_text) > self.max_chunk_size:
                # Further split by size
                sub_chunks = self._split_by_size(chunk_text)
                chunks.extend(sub_chunks)
            else:
                chunks.append(Document(
                    content=chunk_text,
                    metadata={
                        **document.metadata,
                        'chunk_method': 'semantic',
                        'semantic_boundary': True
                    }
                ))

        return chunks

    def _cosine_similarity(self, a: np.ndarray, b: np.ndarray) -> float:
        """Calculate cosine similarity"""
        return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))

    def _split_sentences(self, text: str) -> List[str]:
        """Split text into sentences"""
        import re
        sentences = re.split(r'(?<=[.!?])\s+', text)
        return [s.strip() for s in sentences if s.strip()]

    def _split_by_size(self, text: str) -> List[Document]:
        """Fallback: split long chunk by size"""
        # Use standard chunker as fallback
        from src.document_processing.chunker import DocumentChunker
        chunker = DocumentChunker(
            chunk_size=self.max_chunk_size,
            chunk_overlap=50
        )
        return chunker.chunk_document(Document(content=text, metadata={}))
```

**When to use:**
- High-quality document collections (research papers, books)
- When accuracy > speed
- When you have GPU for fast embedding

**Trade-offs:**
- **Pros:** Best semantic coherence
- **Cons:** Slow (must embed every sentence), variable chunk sizes

---

### 2. **LLM-Based Chunking**

Use LLM to identify logical sections.

**Concept:**
```
Ask LLM: "Split this document into logical sections"

LLM response:
Section 1 (lines 1-15): Introduction to Python
Section 2 (lines 16-45): Basic syntax
Section 3 (lines 46-78): Advanced features
```

**Implementation:**

```python
class LLMChunker:
    """Use LLM to identify logical document sections"""

    def __init__(self, llm_client: LLMClient):
        self.llm = llm_client

    def chunk_document(self, document: Document) -> List[Document]:
        """Chunk using LLM to identify sections"""

        prompt = f"""Analyze this document and identify logical sections.
For each section, provide:
1. Start line number
2. End line number
3. Section title/topic

Document:
{document.content}

Output format (JSON):
[
    {{"start": 1, "end": 15, "title": "Introduction"}},
    {{"start": 16, "end": 45, "title": "Main Content"}},
    ...
]"""

        response = self.llm.generate(prompt)
        sections = json.loads(response)

        # Create chunks based on LLM-identified sections
        lines = document.content.split('\n')
        chunks = []

        for section in sections:
            chunk_lines = lines[section['start']-1:section['end']]
            chunk_text = '\n'.join(chunk_lines)

            chunks.append(Document(
                content=chunk_text,
                metadata={
                    **document.metadata,
                    'section_title': section['title'],
                    'chunk_method': 'llm_based'
                }
            ))

        return chunks
```

**When to use:**
- Small number of long documents
- When you need human-quality sectioning
- Budget allows ($0.01-0.05 per document)

**Trade-offs:**
- **Pros:** Human-quality sectioning, understands context
- **Cons:** Expensive, slow, requires API calls

---

### 3. **Hybrid Chunking** (Recommended)

Combine multiple strategies for best results.

```python
class HybridChunker:
    """
    Combine context-aware + semantic chunking

    1. Use context-aware for structure (code, lists, headers)
    2. Use semantic for paragraphs (topic boundaries)
    3. Best of both worlds
    """

    def __init__(
        self,
        embedding_service: EmbeddingService,
        chunk_size: int = 512
    ):
        self.context_aware = ContextAwareChunker(chunk_size=chunk_size)
        self.semantic = SemanticChunker(embedding_service)

    def chunk_document(self, document: Document) -> List[Document]:
        # Step 1: Context-aware to identify structure
        sections = self.context_aware._split_into_sections(document.content)

        chunks = []
        for section in sections:
            # Step 2: Use appropriate strategy per section type
            if section['type'] in ['code', 'list', 'header']:
                # Keep structured content intact
                chunk = self.context_aware._chunk_section(section, document.metadata)
                chunks.extend(chunk)

            elif section['type'] == 'paragraph':
                # Use semantic chunking for paragraphs
                para_doc = Document(content=section['text'], metadata=document.metadata)
                semantic_chunks = self.semantic.chunk_document(para_doc)
                chunks.extend(semantic_chunks)

        return chunks
```

---

## 🚀 vLLM Integration

### What is vLLM?

**vLLM** = Fast, production-ready LLM inference server

**Key Features:**
- **Fast:** PagedAttention for 24x throughput vs HuggingFace
- **Efficient:** Dynamic batching, memory optimization
- **Compatible:** OpenAI-compatible API
- **Free:** Self-hosted, no API costs
- **Supports:** Llama, Mistral, Qwen, Yi, many more

**When to use:**
- High query volume (>1000/day)
- Cost-sensitive (avoid $0.002/query)
- Need low latency (<100ms)
- Privacy-sensitive (keep data in-house)

---

## 📦 vLLM Setup & Integration

### Architecture

```
┌─────────────────────────────────────────────────────────┐
│  Your RAG Application                                   │
│  ┌───────────────────────────────────────────────────┐ │
│  │  LLMClient (OpenAI-compatible interface)          │ │
│  └────────────────┬──────────────────────────────────┘ │
│                   │ HTTP Request                        │
└───────────────────┼─────────────────────────────────────┘
                    │
                    ▼
┌─────────────────────────────────────────────────────────┐
│  vLLM Server (GPU)                                      │
│  ┌───────────────────────────────────────────────────┐ │
│  │  OpenAI-Compatible API (/v1/chat/completions)    │ │
│  └────────────────┬──────────────────────────────────┘ │
│                   │                                      │
│  ┌────────────────▼──────────────────────────────────┐ │
│  │  vLLM Engine                                      │ │
│  │  • PagedAttention                                 │ │
│  │  • Dynamic batching                               │ │
│  │  • KV cache management                            │ │
│  └────────────────┬──────────────────────────────────┘ │
│                   │                                      │
│  ┌────────────────▼──────────────────────────────────┐ │
│  │  Model (Llama-3.1-8B, Mistral-7B, etc.)          │ │
│  └───────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────┘
```

---

### Installation & Deployment

#### **Option 1: Docker Compose** (Recommended)

**File:** `docker-compose.yml`

```yaml
version: '3.8'

services:
  # Existing services (api, ui, redis)...

  # NEW: vLLM service
  vllm:
    image: vllm/vllm-openai:latest
    container_name: vllm-server
    ports:
      - "8001:8000"  # vLLM API
    environment:
      # Model configuration
      - VLLM_MODEL=meta-llama/Llama-3.1-8B-Instruct  # Or any HuggingFace model
      - VLLM_TENSOR_PARALLEL_SIZE=1  # Number of GPUs
      - VLLM_MAX_MODEL_LEN=8192      # Context window
      - VLLM_GPU_MEMORY_UTILIZATION=0.9

      # Performance tuning
      - VLLM_ENABLE_PREFIX_CACHING=true
      - VLLM_MAX_NUM_SEQS=256  # Batch size

      # HuggingFace token (for gated models)
      - HF_TOKEN=${HUGGINGFACE_TOKEN}

    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1  # Number of GPUs
              capabilities: [gpu]

    volumes:
      - vllm_cache:/root/.cache/huggingface  # Cache downloaded models

    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3

volumes:
  vllm_cache:
```

**Start:**
```bash
docker-compose up -d vllm
```

---

#### **Option 2: Direct Installation**

**Requirements:**
- NVIDIA GPU (8GB+ VRAM for 7B models, 16GB+ for 13B)
- CUDA 11.8+
- Python 3.8+

**Install:**
```bash
pip install vllm
```

**Run Server:**
```bash
python -m vllm.entrypoints.openai.api_server \
    --model meta-llama/Llama-3.1-8B-Instruct \
    --port 8001 \
    --tensor-parallel-size 1 \
    --max-model-len 8192 \
    --gpu-memory-utilization 0.9
```

---

### Integration with Your RAG System

#### **Step 1: Update LLM Client** (Already compatible!)

Good news: Your `LLMClient` already supports vLLM via OpenAI-compatible interface!

**File:** `src/features/llm/providers/client.py`

vLLM uses OpenAI API format, so just point to vLLM server:

```python
# Your existing code already works!
llm = create_llm(
    provider="openai",  # vLLM is OpenAI-compatible
    model="meta-llama/Llama-3.1-8B-Instruct",  # Model on vLLM server
    temperature=0.3,
    max_tokens=2048,
    base_url="http://vllm:8000/v1"  # Point to vLLM instead of OpenAI
)
```

**No code changes needed!** Just configuration.

---

#### **Step 2: Update Configuration**

**File:** `src/core/config/settings.py`

```python
class LLMConfig(BaseModel):
    provider: str = Field(default="openai")
    model: str = Field(default="meta-llama/Llama-3.1-8B-Instruct")
    base_url: Optional[str] = Field(
        default="http://vllm:8000/v1",  # vLLM server
        description="Base URL for LLM API (for vLLM or local servers)"
    )
    temperature: float = Field(default=0.3, ge=0.0, le=1.0)
    max_tokens: int = Field(default=2048, gt=0)
```

**File:** `.env`

```bash
# LLM Configuration - vLLM
LLM_PROVIDER=openai  # vLLM is OpenAI-compatible
LLM_MODEL=meta-llama/Llama-3.1-8B-Instruct
LLM_BASE_URL=http://vllm:8000/v1
LLM_TEMPERATURE=0.3
LLM_MAX_TOKENS=2048

# No API key needed for local vLLM!
# OPENAI_API_KEY=  # Leave empty
```

---

#### **Step 3: Update LLM Factory**

**File:** `src/features/llm/providers/client.py`

Add explicit vLLM provider (optional, for clarity):

```python
def create_llm(provider: Optional[str] = None, **kwargs) -> BaseChatModel:
    provider = provider or settings.llm.provider

    # ... existing anthropic, openai, ollama code ...

    elif provider == "vllm":
        # vLLM uses OpenAI-compatible API
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            model=model,
            openai_api_key="EMPTY",  # vLLM doesn't need key
            openai_api_base=settings.llm.base_url or "http://vllm:8000/v1",
            temperature=temperature,
            max_tokens=max_tokens
        )

    else:
        raise ValueError(f"Unsupported provider: {provider}")
```

**Usage:**
```bash
# .env
LLM_PROVIDER=vllm
LLM_MODEL=meta-llama/Llama-3.1-8B-Instruct
LLM_BASE_URL=http://vllm:8000/v1
```

---

### Model Recommendations

| Model | Size | VRAM | Speed | Quality | Best For |
|-------|------|------|-------|---------|----------|
| **Llama-3.1-8B-Instruct** | 8B | 10GB | ⚡⚡⚡ | ⭐⭐⭐⭐ | General RAG |
| **Mistral-7B-Instruct-v0.3** | 7B | 9GB | ⚡⚡⚡ | ⭐⭐⭐⭐ | Fast responses |
| **Qwen2-7B-Instruct** | 7B | 9GB | ⚡⚡⚡ | ⭐⭐⭐⭐⭐ | Multilingual |
| **Llama-3.1-70B-Instruct** | 70B | 80GB | ⚡⚡ | ⭐⭐⭐⭐⭐ | High accuracy |
| **Mixtral-8x7B-Instruct** | 47B | 50GB | ⚡⚡ | ⭐⭐⭐⭐⭐ | Best quality |

**Recommended for most:** Llama-3.1-8B-Instruct
- Good quality
- Fits on single consumer GPU (RTX 3090, 4090)
- Fast enough for production

---

### Performance Comparison

| Setup | Throughput | Latency | Cost (1M tokens) |
|-------|-----------|---------|------------------|
| **OpenAI GPT-4o** | N/A | ~1000ms | $5.00 |
| **Claude Sonnet** | N/A | ~800ms | $3.00 |
| **Ollama (CPU)** | 5 tok/s | ~3000ms | $0 |
| **vLLM (1× RTX 4090)** | 50-100 tok/s | ~200ms | $0 |
| **vLLM (4× A100)** | 500+ tok/s | ~50ms | $0 |

**Cost Savings:**
- 1000 queries/day × $0.002/query = $60/month (OpenAI)
- vLLM: $0/month + GPU rental (~$500/month for RTX 4090)
- Break-even: ~8,000 queries/month

---

### Testing vLLM

```bash
# Check vLLM health
curl http://localhost:8001/health

# Test generation
curl http://localhost:8001/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "meta-llama/Llama-3.1-8B-Instruct",
    "messages": [
      {"role": "user", "content": "What is Python?"}
    ],
    "max_tokens": 100
  }'

# Test with your RAG system
docker-compose exec api python -c "
from src.rag.llm_client import create_llm

llm = create_llm(provider='vllm')
response = llm.generate('What is Python?')
print(response)
"
```

---

## 🎯 Summary & Recommendations

### Chunking

**Current:** Basic RecursiveCharacterTextSplitter ❌
**Available:** Context-aware chunking (not used) ⚠️

**Recommendation:**
1. **Today:** Switch to `ContextAwareChunker` (15 min, huge quality boost)
2. **Next week:** Experiment with semantic chunking (if you have GPU)
3. **Future:** Implement hybrid chunking for production

**Quick Win:**
```python
# Change this one line in scripts/init_index.py:
from src.document_processing.context_aware_chunker import ContextAwareChunker
chunker = ContextAwareChunker(chunk_size=512, chunk_overlap=50)
# Then re-index
```

---

### vLLM

**When to use:**
- ✅ High volume (>1000 queries/day)
- ✅ Cost-sensitive
- ✅ Need sub-200ms latency
- ✅ Privacy requirements (data stays local)
- ✅ Have GPU access

**When to skip:**
- ❌ Low volume (<100 queries/day) - APIs are cheaper
- ❌ No GPU - Use Ollama on CPU instead
- ❌ Need GPT-4/Claude quality - vLLM models are good but not GPT-4 level

**Quick Setup:**
```bash
# 1. Add to docker-compose.yml (see above)
# 2. Update .env:
LLM_PROVIDER=openai  # vLLM is compatible
LLM_BASE_URL=http://vllm:8000/v1
LLM_MODEL=meta-llama/Llama-3.1-8B-Instruct
# 3. Start
docker-compose up -d vllm
# 4. Test
curl http://localhost:8001/health
```

**No code changes needed - your system already supports it!**

---

## 📚 Further Reading

- [vLLM Documentation](https://docs.vllm.ai/)
- [LangChain Text Splitters](https://python.langchain.com/docs/modules/data_connection/document_transformers/)
- [Chunking Strategies Paper](https://arxiv.org/abs/2312.06648)
- [HuggingFace Model Hub](https://huggingface.co/models?pipeline_tag=text-generation)

---

**Files Created:**
- `docs/CHUNKING_AND_VLLM_GUIDE.md` - This comprehensive guide