# Conversational AI Assistant - RAG Document Q&A

A production-ready conversational AI system that answers questions about document collections using Retrieval-Augmented Generation (RAG). Built with engineering best practices, comprehensive testing, and full observability.

## Quick Start

### Option 1: Using Ollama (Free, Local, Recommended for Testing)

```bash
# 1. Install Ollama (macOS/Linux)
curl -fsSL https://ollama.com/install.sh | sh

# 2. Start Ollama and pull a model
ollama serve  # Keep this running in one terminal
ollama pull llama3.2  # In another terminal

# 3. Set up the project
cp .env.example .env
# The .env is already configured for Ollama with llama3.2

# 4. Install dependencies (Python 3.11 required)
./setup_python311.sh  # Automated setup with Python 3.11

# OR manually:
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 5. Index documents
python scripts/init_index.py

# 6. Test the system
python test_rag_quick.py

# See OLLAMA_SETUP.md for detailed instructions
```

### Option 2: Using Docker (Recommended for Production)

```bash
# 1. Clone and navigate to the project
cd conversational_ai

# 2. Set up environment variables
cp .env.example .env
# Edit .env and choose your LLM provider:
# - For Ollama: LLM_PROVIDER=ollama (default)
# - For Claude: LLM_PROVIDER=anthropic (add ANTHROPIC_API_KEY)
# - For OpenAI: LLM_PROVIDER=openai (add OPENAI_API_KEY)

# 3. Add documents to data/documents/
# (Sample PDFs included: Attention Is All You Need, BERT paper)

# 4. Start everything with docker-compose
docker-compose up

# 5. Access the application
# - Web UI: http://localhost:8501
# - API: http://localhost:8000
# - API Docs: http://localhost:8000/docs
```

### Local Development

```bash
# 1. Create virtual environment
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Set up environment
cp .env.example .env
# Edit .env and add your API key

# 4. Index documents
python scripts/init_index.py

# 5. Run locally (starts both API and UI)
./scripts/run_local.sh
```

## Requirements

### Python Version
**Python 3.11 is required** for this project. The project uses:
- Pydantic 2.x with specific configuration patterns
- LangChain with ollama support
- Type hints and features available in Python 3.11+

**Setup with correct Python version:**
```bash
# Automated (recommended)
./setup_python311.sh

# Manual
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Verify installation
./verify_install.sh
```

**Note**: If your system default is Python 3.13 or other versions, the setup script will automatically use Python 3.11 for the virtual environment.

## Architecture Overview

```
┌─────────────────────────────────────────────────────────┐
│                    User Interface                        │
│              (Streamlit Web UI + FastAPI)               │
└─────────────────────────────────────────────────────────┘
                          │
┌─────────────────────────────────────────────────────────┐
│                  RAG Pipeline Service                    │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐ │
│  │   Document   │  │   Retrieval  │  │   Response   │ │
│  │  Processing  │→ │    Engine    │→ │  Generation  │ │
│  └──────────────┘  └──────────────┘  └──────────────┘ │
└─────────────────────────────────────────────────────────┘
           │                  │                  │
    ┌──────────────┐   ┌──────────┐     ┌──────────────┐
    │   Chunking   │   │  FAISS   │     │   Claude    │
    │   Service    │   │  Vector  │     │   3.5 API   │
    └──────────────┘   │   Store  │     └──────────────┘
                       └──────────┘
```

## RAG/LLM Design Decisions

### Document Chunking Strategy

**Approach**: RecursiveCharacterTextSplitter from LangChain

**Configuration**:
- **Chunk Size**: 512 characters
- **Overlap**: 50 characters (10%)
- **Separators**: `["\n\n", "\n", ". ", " ", ""]`

**Rationale**:
- 512 characters provides sufficient context while staying within embedding model limits
- 10% overlap ensures important information at chunk boundaries isn't lost
- Hierarchical separators (paragraphs → sentences → words) preserve semantic meaning
- RecursiveCharacterTextSplitter is smarter than simple character splitting

### Embedding Model Selection

**Model**: `sentence-transformers/all-MiniLM-L6-v2`

**Specifications**:
- **Dimensions**: 384
- **Max Sequence Length**: 256 tokens
- **Performance**: ~30ms per batch on CPU

**Why This Model**:
- ✅ **Cost**: Completely free, runs locally, no API costs
- ✅ **Performance**: Excellent balance of speed and quality
- ✅ **Size**: Compact 384-dim embeddings (vs 1536 for OpenAI)
- ✅ **Domain Fit**: General purpose, works well for technical documents
- ✅ **Latency**: Fast enough for real-time queries
- ✅ **Offline**: No external dependencies once downloaded

**Alternatives Considered**:
- OpenAI text-embedding-3-small: Better quality but costs money, requires API
- all-mpnet-base-v2: Higher quality (768-dim) but slower, larger storage

### LLM Selection

**Framework**: LangChain (unified interface for all providers)

**Primary Model**: Claude 3.5 Sonnet (`claude-3-5-sonnet-20241022`)

**Alternative**: Ollama (Open Source) - **Recommended for Testing**

**Configuration**:
- **Temperature**: 0.3 (factual, grounded responses)
- **Max Tokens**: 2048
- **Context Window**: 200k tokens (Claude), varies by model (Ollama)

**Why LangChain**:
- ✅ **Unified Interface**: Same code works with all providers
- ✅ **Easy Switching**: Change provider in .env, no code changes
- ✅ **Built-in Features**: Retry logic, error handling, prompt templates
- ✅ **Ecosystem**: Access to chains, agents, tools
- ✅ **Future-proof**: Easy to add new providers

**Why Claude**:
- ✅ **Instruction Following**: Superior at staying grounded in provided context
- ✅ **Context Window**: 200k tokens handles large document contexts
- ✅ **Safety**: Built-in guardrails reduce hallucinations
- ✅ **Accuracy**: Excellent at factual QA tasks
- ✅ **Citation**: Better at citing sources from context

**Why Ollama** (for development/testing):
- ✅ **Free**: No API costs whatsoever
- ✅ **Privacy**: Runs completely locally
- ✅ **Offline**: Works without internet after model download
- ✅ **Fast Setup**: Models like llama3.2, phi3, mistral
- ✅ **Configurable**: Easy to switch between models

**Supported Providers** (via LangChain):
- `anthropic`: Claude 3.5 Sonnet, Claude Opus
- `openai`: GPT-4, GPT-3.5-turbo, GPT-4o
- `ollama`: llama3.2, phi3, mistral, qwen2.5 (local, free)

**Temperature Choice**:
- 0.3 keeps responses factual and consistent
- Low enough to prevent hallucination
- High enough to generate natural language

### Retrieval Approach

**Strategy**: Top-K with Similarity Threshold

**Configuration**:
- **Top-K**: 5 documents
- **Similarity Threshold**: 0.3 (cosine similarity, tuned for sentence-transformers)
- **Re-ranking**: Disabled (can be enabled for production)

**How It Works**:
1. **Query Embedding**: Convert user query to 384-dim vector
2. **FAISS Search**: Fast approximate nearest neighbor search
3. **Filtering**: Remove results below 0.3 similarity threshold
4. **Ranking**: Sort by similarity score (highest first)

**Why This Approach**:
- Top-5 provides enough context without overwhelming the LLM
- 0.3 threshold is tuned for sentence-transformers (0.4-0.6 is good similarity)
- FAISS IndexFlatL2 gives exact search (good for <1M vectors)
- Can scale to IndexIVFFlat or HNSW for larger datasets

**Future Enhancements**:
- Cross-encoder re-ranking for better relevance
- Hybrid search (keyword + semantic)
- MMR (Maximal Marginal Relevance) for diversity

### Prompt Engineering

**System Prompt**:
```
You are a helpful AI assistant that answers questions based on the provided context.

Responsibilities:
1. Answer using ONLY the information in the context
2. If insufficient information, say so clearly
3. Cite specific parts of the context
4. Be concise and accurate
5. If ambiguous, ask for clarification
6. Never make up information
```

**Context Assembly**:
```
[Source 1: filename.pdf, Chunk 0]
<chunk text>

[Source 2: filename.pdf, Chunk 3]
<chunk text>

Question: <user query>

Answer (be specific and cite sources):
```

**Design Rationale**:
- Clear role definition prevents off-topic responses
- Explicit "ONLY use context" reduces hallucination
- Source attribution enables verification
- Structured format helps LLM understand task

### Context Management

**Token Counting**: Using `tiktoken` (cl100k_base) for accurate token counts

**Context Window Strategy**:
- **Budget**: 200k tokens available, use conservatively
- **Allocation**:
  - System prompt: ~200 tokens
  - Retrieved context: ~5k tokens (5 chunks × ~1k each)
  - Query: ~100 tokens
  - Response: 2048 tokens
- **Total**: ~7.5k tokens (well within limits)

**Truncation Strategy** (if needed):
- Truncate individual chunks to max 1000 tokens
- Prioritize highest-similarity chunks
- Always preserve source attribution

**Why This Works**:
- Conservative allocation leaves room for long documents
- Prioritization ensures quality over quantity
- No truncation needed for typical use cases

### Guardrails & Quality Controls

**Input Validation**:
- ✅ Minimum query length (3 characters)
- ✅ Non-empty query check
- ✅ Sanitization of special characters

**Retrieval Quality**:
- ✅ Similarity threshold filtering (0.7)
- ✅ Minimum document count check
- ✅ Empty result handling with helpful message

**Response Quality**:
- ✅ Confidence scoring based on retrieval metrics
  - High: avg similarity ≥ 0.85, ≥3 docs
  - Medium: avg similarity ≥ 0.7, ≥2 docs
  - Low: below medium thresholds
- ✅ Source attribution (always included)
- ✅ Fallback responses for edge cases

**Safety**:
- ✅ Explicit "no hallucination" instructions
- ✅ Low temperature (0.3) for factual consistency
- ✅ Context-only responses enforced

**Error Handling**:
- ✅ Graceful degradation on API failures
- ✅ Informative error messages
- ✅ Logging for debugging

## Engineering Practices

### Project Structure

```
conversational_ai/
├── src/
│   ├── api/              # FastAPI backend
│   ├── config/           # Configuration management
│   ├── document_processing/  # Loaders & chunking
│   ├── embeddings/       # Embedding service
│   ├── rag/              # RAG pipeline & LLM
│   ├── ui/               # Streamlit frontend
│   ├── utils/            # Logging, helpers
│   └── vector_store/     # FAISS implementation
├── tests/
│   ├── unit/             # Unit tests
│   └── integration/      # Integration tests
├── data/
│   ├── documents/        # Input documents
│   └── vector_db/        # FAISS index storage
├── scripts/              # Utility scripts
├── logs/                 # Application logs
├── docker-compose.yml    # Docker orchestration
├── Dockerfile           # Container definition
└── requirements.txt     # Python dependencies
```

### Testing Philosophy

**Unit Tests** (`tests/unit/`):
- Test individual components in isolation
- Mock external dependencies (LLM APIs, file I/O)
- Fast execution (<1s per test)
- Cover core logic: chunking, embeddings, vector store

**Integration Tests** (`tests/integration/`):
- Test component interactions
- Use real embeddings (cached)
- Validate end-to-end flows
- Can be slower (marked with `@pytest.mark.slow`)

**Run Tests**:
```bash
# All tests
pytest

# Unit tests only
pytest tests/unit/

# With coverage
pytest --cov=src tests/
```

**Coverage Philosophy**:
- Aim for 70%+ coverage on critical paths
- 100% coverage is not the goal
- Test what matters: retrieval accuracy, error handling, edge cases

### Containerization

**Docker Setup**:
- Multi-stage build for smaller images
- Separate services for API and UI
- Volume mounts for data persistence
- Health checks for reliability
- Network isolation for security

**docker-compose.yml**:
- API service on port 8000
- UI service on port 8501
- Shared volume for data
- Environment variable injection
- Automatic restart policies

### Secrets Management

**Secure Practices**:
- ✅ `.env` file for local development (gitignored)
- ✅ `.env.example` template with no secrets
- ✅ Environment variables in Docker
- ✅ No hardcoded API keys
- ✅ Pydantic settings validation

**Production Recommendations**:
- Use AWS Secrets Manager / GCP Secret Manager
- Kubernetes secrets for K8s deployments
- Rotate keys regularly
- Use least-privilege IAM roles

### Code Quality

**Style**:
- PEP 8 compliant
- Type hints throughout
- Docstrings for all public functions
- Comments explain "why", not "what"

**Structure**:
- Single Responsibility Principle
- Dependency injection for testability
- Configuration separated from code
- Modular, reusable components

**Error Handling**:
- Try-except blocks with specific exceptions
- Informative error messages
- Logging at appropriate levels
- Graceful degradation

### Observability

**Logging** (Loguru):
- Structured logging with JSON support
- Log levels: DEBUG, INFO, WARNING, ERROR
- Rotation: 500MB per file, 10 days retention
- Stdout for containers, file for local

**Metrics** (Ready to integrate):
- Prometheus client included
- Custom metrics for:
  - Query latency
  - Retrieval quality
  - LLM token usage
  - Error rates

**Tracing** (LangFuse):
- Full LLM call tracing
- Token usage tracking
- Cost monitoring
- Performance analytics

**Enable Observability**:
```bash
# In .env
ENABLE_OBSERVABILITY=true
LANGFUSE_PUBLIC_KEY=pk-...
LANGFUSE_SECRET_KEY=sk-...
```

### Branching Strategy

**Git-Flow Inspired**:
- `main`: Production-ready code
- `develop`: Integration branch
- `feature/*`: New features
- `bugfix/*`: Bug fixes
- `hotfix/*`: Emergency fixes

**Commit Messages**:
- Format: `<type>: <description>`
- Types: feat, fix, docs, refactor, test, chore
- Examples:
  - `feat: Add PDF document loader`
  - `fix: Handle empty query edge case`
  - `docs: Update README with deployment guide`

### CI/CD Ready

**GitHub Actions** (ready to add):
```yaml
# .github/workflows/ci.yml
- Lint with ruff
- Run tests with pytest
- Build Docker image
- Security scan with Trivy
- Deploy to staging
```

**Pre-commit Hooks** (recommended):
```bash
pip install pre-commit
pre-commit install
```

## AI-Assisted Development Workflow

### Tools Used

**Primary**: Claude Code (this project)

**Workflow**:
1. **Architecture Planning**: Used Claude to design system architecture, evaluate trade-offs
2. **Code Generation**: Generated boilerplate, API endpoints, test scaffolding
3. **Best Practices**: Ensured PEP 8, type hints, docstrings throughout
4. **Documentation**: Generated comprehensive docstrings and README sections
5. **Review & Refine**: Iteratively improved code quality and structure

### Making It Repeatable

**Patterns Established**:
- Consistent module structure across components
- Standardized error handling patterns
- Uniform logging approach
- Configuration-driven behavior

**Documentation**:
- Inline comments explain complex logic
- Docstrings document all public APIs
- Type hints make interfaces clear
- README provides full context

**Testing**:
- Test patterns are consistent
- Fixtures are reusable
- Mocking strategies are standard

**Result**: Any developer (human or AI) can:
- Understand the codebase quickly
- Add new features following established patterns
- Maintain consistency across changes
- Debug issues with comprehensive logging

## Dataset

**Included Documents**:
- "Attention Is All You Need" (Transformer paper)
- "BERT: Pre-training of Deep Bidirectional Transformers"

**Why These**:
- Rich technical content
- Well-structured PDFs
- Interesting for demos
- Publicly available

**Add Your Own**:
```bash
# Just drop files into data/documents/
cp your-document.pdf data/documents/
python scripts/init_index.py
```

**Supported Formats**:
- PDF (.pdf)
- Text (.txt)
- Word (.docx)

## What I'd Do Differently With More Time

### Short Term (1-2 weeks)

1. **Hybrid Search**: Combine semantic + keyword search (BM25)
2. **Re-ranking**: Add cross-encoder for better relevance
3. **Query Analysis**: Parse user intent before retrieval
4. **Caching**: Redis cache for frequent queries
5. **Evaluation**: Build evaluation dataset

### Medium Term (1-2 months)

1. **Multi-modal Support**: Handle images, tables, charts
2. **Conversation Memory**: Multi-turn conversations
3. **Advanced Chunking**: Semantic chunking
4. **User Feedback Loop**: Thumbs up/down on answers
5. **A/B Testing**: Compare prompt strategies

### Long Term (3+ months)

1. **Fine-tuned Embeddings**: Domain-specific embeddings
2. **Agent Framework**: Use LangGraph for complex workflows
3. **Knowledge Graph**: Build entity relationships
4. **Active Learning**: Auto-identify knowledge gaps
5. **Multi-tenancy**: Support multiple document collections

## License

MIT License

---

Built with ❤️ using Claude Code and modern AI engineering practices.
