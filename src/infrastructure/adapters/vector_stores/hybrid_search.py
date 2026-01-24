"""
Hybrid Search - BM25 + Semantic Retrieval with RRF Fusion

This module implements hybrid search combining:
1. BM25 (keyword-based) retrieval for exact matches
2. Semantic (vector) retrieval for conceptual matches
3. Reciprocal Rank Fusion (RRF) for score combination

Research basis:
- "Reciprocal Rank Fusion outperforms the individual rank and individual
  score based algorithms, and outperforms the state-of-the-art
  metasearch algorithms - CombMNZ and Borda Count" (Cormack et al., 2009)
- Hybrid search typically improves recall by 20-40% over semantic-only
"""

from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
import numpy as np
from rank_bm25 import BM25Okapi
from loguru import logger


@dataclass
class SearchResult:
    """Result from hybrid search"""
    document: str
    score: float
    metadata: Dict
    source: str  # 'bm25', 'semantic', or 'hybrid'
    bm25_score: float = 0.0
    semantic_score: float = 0.0
    rank: int = 0


class HybridRetriever:
    """
    Hybrid retriever combining BM25 and semantic search.

    Uses Reciprocal Rank Fusion (RRF) to combine rankings from both methods.
    RRF formula: score(d) = Σ 1 / (k + rank(d))
    where k is a constant (typically 60) and rank(d) is the rank of document d.

    Args:
        vector_store: Vector store for semantic search
        documents: List of documents for BM25 indexing
        alpha: Weight for semantic scores (0-1). Default 0.7
               alpha=0.7 means 70% semantic, 30% BM25
        k: RRF constant, typically 60 (default)
    """

    def __init__(
        self,
        vector_store,
        documents: List[Dict],
        alpha: float = 0.7,
        rrf_k: int = 60,
    ):
        """Initialize hybrid retriever"""
        self.vector_store = vector_store
        self.alpha = alpha
        self.rrf_k = rrf_k

        # Build BM25 index
        logger.info(f"Building BM25 index for {len(documents)} documents")
        self.documents = documents
        self.bm25_corpus = [doc['document'].split() for doc in documents]
        self.bm25 = BM25Okapi(self.bm25_corpus)
        logger.info("BM25 index built successfully")

    def _reciprocal_rank_fusion(
        self,
        bm25_results: List[Tuple[int, float]],
        semantic_results: List[Dict],
        top_k: int
    ) -> List[SearchResult]:
        """
        Combine BM25 and semantic results using Reciprocal Rank Fusion.

        Args:
            bm25_results: List of (doc_index, score) from BM25
            semantic_results: List of results from vector store
            top_k: Number of results to return

        Returns:
            Fused and ranked results
        """
        # Create mapping: doc_id -> (bm25_rank, bm25_score)
        bm25_ranks = {
            idx: (rank + 1, score)
            for rank, (idx, score) in enumerate(bm25_results)
        }

        # Create mapping: doc_id -> (semantic_rank, semantic_score)
        # Match documents by content hash for alignment
        semantic_ranks = {}
        for rank, result in enumerate(semantic_results):
            doc_hash = hash(result['document'])
            semantic_ranks[doc_hash] = (rank + 1, result['similarity'])

        # Match our indexed documents with semantic results
        doc_to_hash = {i: hash(doc['document']) for i, doc in enumerate(self.documents)}

        # Calculate RRF scores
        rrf_scores = {}

        # Add BM25 contributions
        for doc_idx, (bm25_rank, bm25_score) in bm25_ranks.items():
            rrf_score = 1.0 / (self.rrf_k + bm25_rank)
            rrf_scores[doc_idx] = {
                'rrf': rrf_score,
                'bm25_score': bm25_score,
                'bm25_rank': bm25_rank,
                'semantic_score': 0.0,
                'semantic_rank': float('inf'),
                'source': 'bm25'
            }

        # Add semantic contributions
        for doc_idx, doc_hash in doc_to_hash.items():
            if doc_hash in semantic_ranks:
                sem_rank, sem_score = semantic_ranks[doc_hash]
                rrf_score = 1.0 / (self.rrf_k + sem_rank)

                if doc_idx in rrf_scores:
                    # Document appeared in both - update scores
                    rrf_scores[doc_idx]['rrf'] += rrf_score
                    rrf_scores[doc_idx]['semantic_score'] = sem_score
                    rrf_scores[doc_idx]['semantic_rank'] = sem_rank
                    rrf_scores[doc_idx]['source'] = 'hybrid'
                else:
                    # Document only in semantic results
                    rrf_scores[doc_idx] = {
                        'rrf': rrf_score,
                        'bm25_score': 0.0,
                        'bm25_rank': float('inf'),
                        'semantic_score': sem_score,
                        'semantic_rank': sem_rank,
                        'source': 'semantic'
                    }

        # Sort by RRF score and create results
        sorted_docs = sorted(
            rrf_scores.items(),
            key=lambda x: x[1]['rrf'],
            reverse=True
        )[:top_k]

        results = []
        for rank, (doc_idx, scores) in enumerate(sorted_docs):
            doc = self.documents[doc_idx]
            result = SearchResult(
                document=doc['document'],
                score=scores['rrf'],
                metadata=doc.get('metadata', {}),
                source=scores['source'],
                bm25_score=scores['bm25_score'],
                semantic_score=scores['semantic_score'],
                rank=rank + 1
            )
            results.append(result)

        return results

    def search(
        self,
        query: str,
        top_k: int = 5,
        similarity_threshold: float = 0.3
    ) -> List[Dict]:
        """
        Perform hybrid search combining BM25 and semantic search.

        Args:
            query: Search query
            top_k: Number of results to return (default: 5)
            similarity_threshold: Minimum similarity for semantic results

        Returns:
            List of search results with combined scores
        """
        logger.info(f"Hybrid search for query: '{query[:50]}...'")

        # 1. BM25 search (keyword-based)
        tokenized_query = query.split()
        bm25_scores = self.bm25.get_scores(tokenized_query)

        # Get top 20 BM25 results for fusion (more candidates = better fusion)
        bm25_top_indices = np.argsort(bm25_scores)[::-1][:20]
        bm25_results = [
            (idx, bm25_scores[idx])
            for idx in bm25_top_indices
            if bm25_scores[idx] > 0  # Filter zero scores
        ]

        logger.info(f"BM25 found {len(bm25_results)} relevant documents")

        # 2. Semantic search (vector-based)
        semantic_results = self.vector_store.search(
            query,
            top_k=20,  # Get more for fusion
            similarity_threshold=similarity_threshold
        )

        logger.info(f"Semantic search found {len(semantic_results)} relevant documents")

        # 3. Fuse results using RRF
        if not bm25_results and not semantic_results:
            logger.warning("No results from either BM25 or semantic search")
            return []

        fused_results = self._reciprocal_rank_fusion(
            bm25_results,
            semantic_results,
            top_k
        )

        # Convert to dict format for compatibility
        output_results = []
        for result in fused_results:
            output_results.append({
                'document': result.document,
                'similarity': result.score,  # RRF score
                'metadata': result.metadata,
                'source': result.source,
                'bm25_score': result.bm25_score,
                'semantic_score': result.semantic_score,
            })

        logger.info(
            f"Hybrid search returned {len(output_results)} results "
            f"(BM25: {sum(1 for r in fused_results if r.source == 'bm25')}, "
            f"Semantic: {sum(1 for r in fused_results if r.source == 'semantic')}, "
            f"Hybrid: {sum(1 for r in fused_results if r.source == 'hybrid')})"
        )

        return output_results

    def update_index(self, new_documents: List[Dict]):
        """
        Update BM25 index with new documents.

        Args:
            new_documents: List of new documents to add
        """
        logger.info(f"Updating BM25 index with {len(new_documents)} new documents")
        self.documents.extend(new_documents)
        self.bm25_corpus.extend([doc['document'].split() for doc in new_documents])
        self.bm25 = BM25Okapi(self.bm25_corpus)
        logger.info("BM25 index updated successfully")

    def get_stats(self) -> Dict:
        """Get statistics about the hybrid retriever"""
        return {
            'num_documents': len(self.documents),
            'alpha': self.alpha,
            'rrf_k': self.rrf_k,
            'avg_doc_length': np.mean([len(doc.split()) for doc in self.bm25_corpus])
        }
