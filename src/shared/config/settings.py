"""
Configuration settings for the RAG application.
Loads environment variables and provides centralized config management.
"""
import os
from pathlib import Path
from typing import Optional, Dict, List
from pydantic import BaseModel, Field, ConfigDict
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Project root directory
# Path: src/shared/config/settings.py -> parent: config -> parent: shared -> parent: src -> parent: project_root
PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
DATA_DIR = PROJECT_ROOT / "data"
DOCUMENTS_DIR = DATA_DIR / "documents"
VECTOR_DB_DIR = DATA_DIR / "vector_db"


class LLMConfig(BaseModel):
    """LLM configuration settings"""
    provider: str = Field(default="anthropic", description="LLM provider: anthropic, openai, or ollama")
    model: str = Field(default="claude-3-5-sonnet-20241022", description="Model identifier")
    temperature: float = Field(default=0.3, ge=0.0, le=1.0)
    max_tokens: int = Field(default=2048, gt=0)
    base_url: Optional[str] = Field(default=None, description="Base URL for Ollama API")


class EmbeddingConfig(BaseModel):
    """Embedding model configuration"""

    model_config = {"protected_namespaces": ()}

    model_name: str = Field(
        default="sentence-transformers/all-MiniLM-L6-v2",
        description="Embedding model from sentence-transformers"
    )
    dimension: int = Field(default=384, description="Embedding vector dimension")


class VectorStoreConfig(BaseModel):
    """Vector store configuration"""
    provider: str = Field(
        default="faiss",
        description="Vector store provider: faiss, qdrant, pinecone, milvus"
    )

    # FAISS settings (local)
    faiss_index_path: str = Field(default=str(VECTOR_DB_DIR / "faiss_index.index"))

    # Qdrant settings
    qdrant_host: str = Field(default="localhost")
    qdrant_port: int = Field(default=6333)
    qdrant_collection: str = Field(default="rag_documents")
    qdrant_url: Optional[str] = Field(default=None, description="Qdrant Cloud URL")
    qdrant_api_key: Optional[str] = Field(default=None, description="Qdrant Cloud API key")
    qdrant_path: Optional[str] = Field(default=None, description="Local storage path for embedded Qdrant")

    # Pinecone settings
    pinecone_api_key: Optional[str] = Field(default=None, description="Pinecone API key")
    pinecone_environment: str = Field(default="us-east-1", description="Pinecone environment/region")
    pinecone_index: str = Field(default="rag-documents")
    pinecone_cloud: str = Field(default="aws", description="Cloud provider: aws, gcp, azure")

    # Milvus settings
    milvus_host: str = Field(default="localhost")
    milvus_port: int = Field(default=19530)
    milvus_collection: str = Field(default="rag_documents")
    milvus_user: str = Field(default="")
    milvus_password: str = Field(default="")
    milvus_index_type: str = Field(default="IVF_FLAT", description="Index type: IVF_FLAT, IVF_SQ8, HNSW, etc.")
    milvus_metric: str = Field(default="COSINE", description="Distance metric: COSINE, L2, IP")


class RAGConfig(BaseModel):
    """RAG pipeline configuration"""
    chunk_size: int = Field(default=512, gt=0, description="Document chunk size in characters")
    chunk_overlap: int = Field(default=50, ge=0, description="Overlap between chunks")
    chunk_overlap_percentage: float = Field(default=10.0, ge=0.0, le=50.0, description="Overlap as percentage of chunk size (10-20% recommended)")
    use_context_aware_chunking: bool = Field(default=True, description="Use context-aware chunking with semantic boundaries")
    min_chunk_size: int = Field(default=100, gt=0, description="Minimum chunk size for context-aware chunking")
    extract_pdf_images: bool = Field(default=True, description="Extract images from PDFs")
    perform_ocr: bool = Field(default=True, description="Perform OCR on extracted images")
    top_k: int = Field(default=5, gt=0, description="Number of documents to retrieve")
    similarity_threshold: float = Field(default=0.3, ge=0.0, le=1.0, description="Minimum similarity score for retrieval")
    confidence_high_threshold: float = Field(default=0.55, ge=0.0, le=1.0, description="Threshold for high confidence")
    confidence_medium_threshold: float = Field(default=0.45, ge=0.0, le=1.0, description="Threshold for medium confidence")
    confidence_min_sources_high: int = Field(default=3, ge=1, description="Minimum sources for high confidence")
    confidence_min_sources_medium: int = Field(default=2, ge=1, description="Minimum sources for medium confidence")
    rerank: bool = Field(default=False, description="Enable re-ranking of results")

    # Advanced RAG features (9.5/10 optimizations)
    enable_hybrid_search: bool = Field(default=False, description="Enable hybrid BM25 + semantic search with RRF fusion")
    enable_reranking: bool = Field(default=False, description="Enable cross-encoder re-ranking for improved precision")
    enable_query_enhancement: bool = Field(default=False, description="Enable query enhancement (HyDE, expansion, multi-query)")
    enable_context_management: bool = Field(default=True, description="Enable token counting and budget management (recommended)")


class APIConfig(BaseModel):
    """API server configuration"""
    host: str = Field(default="0.0.0.0")
    port: int = Field(default=8000, gt=0, lt=65536)
    reload: bool = Field(default=False)


class CacheConfig(BaseModel):
    """Cache configuration"""
    enabled: bool = Field(default=True, description="Enable semantic caching")
    redis_url: str = Field(default="redis://localhost:6379", description="Redis connection URL")
    ttl: int = Field(default=3600, description="Cache TTL in seconds (1 hour default)")
    similarity_threshold: float = Field(default=0.95, ge=0.0, le=1.0, description="Similarity threshold for cache hits")


class UIConfig(BaseModel):
    """UI configuration"""
    api_url: str = Field(default="http://localhost:8000", description="Backend API URL")
    streamlit_port: int = Field(default=8501, gt=0, lt=65536, description="Streamlit UI port")
    enable_streaming: bool = Field(default=True, description="Enable streaming responses")
    available_models: Dict[str, List[str]] = Field(
        default={
            "anthropic": ["claude-3-5-sonnet-20241022", "claude-3-opus-20240229", "claude-3-haiku-20240307"],
            "openai": ["gpt-4o", "gpt-4o-mini", "gpt-4-turbo", "gpt-3.5-turbo"],
            "ollama": ["llama3.2", "llama3.1", "phi3", "mistral", "qwen2.5"]
        },
        description="Available models per provider"
    )


class QuestionGeneratorConfig(BaseModel):
    """Question generator configuration"""
    max_question_length: int = Field(default=200, gt=0, description="Maximum character length for generated questions")


class ObservabilityConfig(BaseModel):
    """Observability and monitoring configuration"""
    enabled: bool = Field(default=False)
    langfuse_public_key: Optional[str] = None
    langfuse_secret_key: Optional[str] = None
    langfuse_host: str = Field(default="https://cloud.langfuse.com")


class Settings(BaseSettings):
    """Main application settings"""

    # API Keys
    anthropic_api_key: Optional[str] = Field(default=None, alias="ANTHROPIC_API_KEY")
    openai_api_key: Optional[str] = Field(default=None, alias="OPENAI_API_KEY")

    # Component configs
    llm: LLMConfig = Field(default_factory=LLMConfig)
    embedding: EmbeddingConfig = Field(default_factory=EmbeddingConfig)
    vector_store: VectorStoreConfig = Field(default_factory=VectorStoreConfig)
    rag: RAGConfig = Field(default_factory=RAGConfig)
    api: APIConfig = Field(default_factory=APIConfig)
    cache: CacheConfig = Field(default_factory=CacheConfig)
    ui: UIConfig = Field(default_factory=UIConfig)
    question_generator: QuestionGeneratorConfig = Field(default_factory=QuestionGeneratorConfig)
    observability: ObservabilityConfig = Field(default_factory=ObservabilityConfig)

    # Logging
    log_level: str = Field(default="INFO")

    model_config = ConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"  # Ignore extra environment variables
    )

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # Override from environment variables if present
        if os.getenv("LLM_PROVIDER"):
            self.llm.provider = os.getenv("LLM_PROVIDER")
        if os.getenv("LLM_MODEL"):
            self.llm.model = os.getenv("LLM_MODEL")
        if os.getenv("LLM_TEMPERATURE"):
            self.llm.temperature = float(os.getenv("LLM_TEMPERATURE"))
        if os.getenv("MAX_TOKENS"):
            self.llm.max_tokens = int(os.getenv("MAX_TOKENS"))
        if os.getenv("LLM_BASE_URL"):
            self.llm.base_url = os.getenv("LLM_BASE_URL")

        if os.getenv("EMBEDDING_MODEL"):
            self.embedding.model_name = os.getenv("EMBEDDING_MODEL")

        # Vector store configuration
        if os.getenv("VECTOR_STORE_PROVIDER"):
            self.vector_store.provider = os.getenv("VECTOR_STORE_PROVIDER")
        if os.getenv("QDRANT_HOST"):
            self.vector_store.qdrant_host = os.getenv("QDRANT_HOST")
        if os.getenv("QDRANT_PORT"):
            self.vector_store.qdrant_port = int(os.getenv("QDRANT_PORT"))
        if os.getenv("QDRANT_URL"):
            self.vector_store.qdrant_url = os.getenv("QDRANT_URL")
        if os.getenv("QDRANT_API_KEY"):
            self.vector_store.qdrant_api_key = os.getenv("QDRANT_API_KEY")
        if os.getenv("PINECONE_API_KEY"):
            self.vector_store.pinecone_api_key = os.getenv("PINECONE_API_KEY")
        if os.getenv("PINECONE_ENVIRONMENT"):
            self.vector_store.pinecone_environment = os.getenv("PINECONE_ENVIRONMENT")
        if os.getenv("MILVUS_HOST"):
            self.vector_store.milvus_host = os.getenv("MILVUS_HOST")
        if os.getenv("MILVUS_PORT"):
            self.vector_store.milvus_port = int(os.getenv("MILVUS_PORT"))

        if os.getenv("CHUNK_SIZE"):
            self.rag.chunk_size = int(os.getenv("CHUNK_SIZE"))
        if os.getenv("CHUNK_OVERLAP"):
            self.rag.chunk_overlap = int(os.getenv("CHUNK_OVERLAP"))
        if os.getenv("CHUNK_OVERLAP_PERCENTAGE"):
            self.rag.chunk_overlap_percentage = float(os.getenv("CHUNK_OVERLAP_PERCENTAGE"))
        if os.getenv("USE_CONTEXT_AWARE_CHUNKING"):
            self.rag.use_context_aware_chunking = os.getenv("USE_CONTEXT_AWARE_CHUNKING").lower() == "true"
        if os.getenv("MIN_CHUNK_SIZE"):
            self.rag.min_chunk_size = int(os.getenv("MIN_CHUNK_SIZE"))
        if os.getenv("EXTRACT_PDF_IMAGES"):
            self.rag.extract_pdf_images = os.getenv("EXTRACT_PDF_IMAGES").lower() == "true"
        if os.getenv("PERFORM_OCR"):
            self.rag.perform_ocr = os.getenv("PERFORM_OCR").lower() == "true"
        if os.getenv("TOP_K_RESULTS"):
            self.rag.top_k = int(os.getenv("TOP_K_RESULTS"))
        if os.getenv("SIMILARITY_THRESHOLD"):
            self.rag.similarity_threshold = float(os.getenv("SIMILARITY_THRESHOLD"))
        if os.getenv("CONFIDENCE_HIGH_THRESHOLD"):
            self.rag.confidence_high_threshold = float(os.getenv("CONFIDENCE_HIGH_THRESHOLD"))
        if os.getenv("CONFIDENCE_MEDIUM_THRESHOLD"):
            self.rag.confidence_medium_threshold = float(os.getenv("CONFIDENCE_MEDIUM_THRESHOLD"))
        if os.getenv("CONFIDENCE_MIN_SOURCES_HIGH"):
            self.rag.confidence_min_sources_high = int(os.getenv("CONFIDENCE_MIN_SOURCES_HIGH"))
        if os.getenv("CONFIDENCE_MIN_SOURCES_MEDIUM"):
            self.rag.confidence_min_sources_medium = int(os.getenv("CONFIDENCE_MIN_SOURCES_MEDIUM"))

        # Advanced RAG features
        if os.getenv("ENABLE_HYBRID_SEARCH"):
            self.rag.enable_hybrid_search = os.getenv("ENABLE_HYBRID_SEARCH").lower() == "true"
        if os.getenv("ENABLE_RERANKING"):
            self.rag.enable_reranking = os.getenv("ENABLE_RERANKING").lower() == "true"
        if os.getenv("ENABLE_QUERY_ENHANCEMENT"):
            self.rag.enable_query_enhancement = os.getenv("ENABLE_QUERY_ENHANCEMENT").lower() == "true"
        if os.getenv("ENABLE_CONTEXT_MANAGEMENT"):
            self.rag.enable_context_management = os.getenv("ENABLE_CONTEXT_MANAGEMENT").lower() == "true"

        if os.getenv("API_HOST"):
            self.api.host = os.getenv("API_HOST")
        if os.getenv("API_PORT"):
            self.api.port = int(os.getenv("API_PORT"))

        if os.getenv("CACHE_ENABLED"):
            self.cache.enabled = os.getenv("CACHE_ENABLED").lower() == "true"
        if os.getenv("REDIS_URL"):
            self.cache.redis_url = os.getenv("REDIS_URL")
        if os.getenv("CACHE_TTL"):
            self.cache.ttl = int(os.getenv("CACHE_TTL"))
        if os.getenv("CACHE_SIMILARITY_THRESHOLD"):
            self.cache.similarity_threshold = float(os.getenv("CACHE_SIMILARITY_THRESHOLD"))

        if os.getenv("API_URL"):
            self.ui.api_url = os.getenv("API_URL")
        if os.getenv("STREAMLIT_PORT"):
            self.ui.streamlit_port = int(os.getenv("STREAMLIT_PORT"))
        if os.getenv("ENABLE_STREAMING"):
            self.ui.enable_streaming = os.getenv("ENABLE_STREAMING").lower() == "true"

        if os.getenv("MAX_QUESTION_LENGTH"):
            self.question_generator.max_question_length = int(os.getenv("MAX_QUESTION_LENGTH"))

        if os.getenv("ENABLE_OBSERVABILITY"):
            self.observability.enabled = os.getenv("ENABLE_OBSERVABILITY").lower() == "true"
        if os.getenv("LANGFUSE_PUBLIC_KEY"):
            self.observability.langfuse_public_key = os.getenv("LANGFUSE_PUBLIC_KEY")
        if os.getenv("LANGFUSE_SECRET_KEY"):
            self.observability.langfuse_secret_key = os.getenv("LANGFUSE_SECRET_KEY")
        if os.getenv("LANGFUSE_HOST"):
            self.observability.langfuse_host = os.getenv("LANGFUSE_HOST")

    def validate_api_keys(self) -> None:
        """Validate that required API keys are present"""
        if self.llm.provider == "anthropic" and not self.anthropic_api_key:
            raise ValueError("ANTHROPIC_API_KEY is required when using Anthropic as LLM provider")
        if self.llm.provider == "openai" and not self.openai_api_key:
            raise ValueError("OPENAI_API_KEY is required when using OpenAI as LLM provider")
        # Ollama doesn't need API keys


# Global settings instance
settings = Settings()
