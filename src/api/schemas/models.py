"""
Pydantic models for API request/response validation.
"""
from typing import List, Dict, Optional, Union
from pydantic import BaseModel, Field, field_validator


class QueryRequest(BaseModel):
    """Request model for query endpoint"""
    question: str = Field(..., min_length=1, description="User question")
    include_sources: bool = Field(default=True, description="Include source citations")
    top_k: Optional[int] = Field(default=None, ge=1, le=20, description="Number of documents to retrieve")


class Source(BaseModel):
    """Source citation information"""
    filename: str
    chunk_id: Union[str, int]
    similarity_score: float

    @field_validator('chunk_id')
    @classmethod
    def convert_chunk_id_to_str(cls, v):
        """Convert chunk_id to string if it's an int"""
        return str(v)


class QueryResponse(BaseModel):
    """Response model for query endpoint"""
    answer: str
    sources: List[Source]
    confidence: str
    num_sources: int


class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    vector_store_size: int
    embedding_model: str
    llm_model: str
    llm_provider: str
    cache_enabled: bool


class IndexStatus(BaseModel):
    """Index status information"""
    num_documents: int
    num_chunks: int
    embedding_dimension: int
    last_indexed: Optional[str] = None
