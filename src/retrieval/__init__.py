"""
Retrieval Module - Advanced Retrieval Techniques

This module provides advanced retrieval strategies for the RAG system:
- Hybrid Search: Combines BM25 (keyword) and semantic (vector) search
- Re-ranking: Cross-encoder based re-ranking for improved precision
- Query Enhancement: Query expansion and HyDE (Hypothetical Document Embeddings)
"""

from .hybrid_search import HybridRetriever
from .reranker import CrossEncoderReranker
from .query_enhancer import QueryEnhancer

__all__ = [
    "HybridRetriever",
    "CrossEncoderReranker",
    "QueryEnhancer",
]
