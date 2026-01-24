"""
Cross-Encoder Re-Ranker for Improved Precision

This module implements cross-encoder re-ranking, which significantly improves
precision by re-scoring the top-k results from initial retrieval.

Research basis:
- Cross-encoders are more accurate than bi-encoders (separate query/doc encoding)
  because they can model interactions between query and document
- Typically improves precision by 30-50% over initial retrieval
- "Cross-encoders outperform bi-encoders by 10-15% in terms of nDCG@10"
  (Nogueira & Cho, 2019)

Architecture:
1. Fast bi-encoder retrieval gets top-20 candidates
2. Slower cross-encoder re-ranks to get best top-5
3. Best of both: speed + accuracy
"""

from typing import List, Dict, Tuple
import numpy as np
from sentence_transformers import CrossEncoder
from loguru import logger
import time


class CrossEncoderReranker:
    """
    Re-rank search results using a cross-encoder model.

    Cross-encoders process query and document together, allowing for
    better interaction modeling than bi-encoders (separate encoding).

    Default model: cross-encoder/ms-marco-MiniLM-L-6-v2
    - Trained on MS MARCO dataset (8.8M query-passage pairs)
    - Fast inference (~50ms for 20 pairs)
    - Good balance of speed and quality

    Args:
        model_name: HuggingFace cross-encoder model name
        batch_size: Batch size for re-ranking (default: 32)
        device: Device to run on ('cpu' or 'cuda')
    """

    def __init__(
        self,
        model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2",
        batch_size: int = 32,
        device: str = None,
    ):
        """Initialize cross-encoder re-ranker"""
        logger.info(f"Loading cross-encoder model: {model_name}")
        start_time = time.time()

        self.model = CrossEncoder(model_name, device=device)
        self.batch_size = batch_size

        load_time = time.time() - start_time
        logger.info(f"Cross-encoder loaded in {load_time:.2f}s")

    def rerank(
        self,
        query: str,
        documents: List[Dict],
        top_k: int = 5,
    ) -> List[Dict]:
        """
        Re-rank documents using cross-encoder.

        Args:
            query: Search query
            documents: List of documents to re-rank
                      Each doc should have 'document' and optional metadata
            top_k: Number of top results to return (default: 5)

        Returns:
            Re-ranked documents with updated scores
        """
        if not documents:
            logger.warning("No documents to re-rank")
            return []

        logger.info(f"Re-ranking {len(documents)} documents")
        start_time = time.time()

        # Prepare query-document pairs
        pairs = [[query, doc['document']] for doc in documents]

        # Get cross-encoder scores
        # Scores are relevance scores (higher = more relevant)
        scores = self.model.predict(pairs, batch_size=self.batch_size)

        # Combine documents with scores
        scored_docs = [
            {
                **doc,
                'rerank_score': float(score),
                'original_score': doc.get('similarity', 0.0),
            }
            for doc, score in zip(documents, scores)
        ]

        # Sort by cross-encoder score (descending)
        reranked = sorted(
            scored_docs,
            key=lambda x: x['rerank_score'],
            reverse=True
        )[:top_k]

        # Update similarity score to be the rerank score for consistency
        for doc in reranked:
            doc['similarity'] = doc['rerank_score']

        rerank_time = time.time() - start_time
        logger.info(
            f"Re-ranked {len(documents)} → {len(reranked)} documents "
            f"in {rerank_time:.3f}s ({len(documents)/rerank_time:.1f} docs/sec)"
        )

        # Log score distribution
        if reranked:
            scores_array = [doc['rerank_score'] for doc in reranked]
            logger.debug(
                f"Re-rank scores: min={min(scores_array):.3f}, "
                f"max={max(scores_array):.3f}, "
                f"mean={np.mean(scores_array):.3f}"
            )

        return reranked

    def rerank_with_comparison(
        self,
        query: str,
        documents: List[Dict],
        top_k: int = 5,
    ) -> Tuple[List[Dict], Dict]:
        """
        Re-rank and return comparison metrics.

        Args:
            query: Search query
            documents: Documents to re-rank
            top_k: Number of results to return

        Returns:
            Tuple of (reranked_docs, metrics_dict)
        """
        # Get original top-k
        original_top_k = documents[:top_k]

        # Rerank all documents
        reranked = self.rerank(query, documents, top_k)

        # Calculate overlap
        original_ids = {hash(doc['document']) for doc in original_top_k}
        reranked_ids = {hash(doc['document']) for doc in reranked}
        overlap = len(original_ids & reranked_ids)

        # Calculate score changes
        score_improvements = []
        for orig_doc in original_top_k:
            doc_hash = hash(orig_doc['document'])
            reranked_doc = next(
                (d for d in reranked if hash(d['document']) == doc_hash),
                None
            )
            if reranked_doc:
                improvement = reranked_doc['rerank_score'] - orig_doc.get('similarity', 0)
                score_improvements.append(improvement)

        metrics = {
            'overlap_count': overlap,
            'overlap_percentage': (overlap / top_k) * 100 if top_k > 0 else 0,
            'reranked': len(reranked),
            'avg_score_change': np.mean(score_improvements) if score_improvements else 0,
            'new_in_top_k': top_k - overlap,
        }

        logger.info(
            f"Re-ranking changed {metrics['new_in_top_k']}/{top_k} results "
            f"({metrics['overlap_percentage']:.1f}% overlap)"
        )

        return reranked, metrics


class EnsembleReranker:
    """
    Ensemble re-ranker combining multiple strategies.

    Combines:
    1. Original retrieval score (semantic/hybrid)
    2. Cross-encoder score
    3. Optional BM25 score

    Args:
        cross_encoder: CrossEncoderReranker instance
        weights: Dict of weights for each component
                 Example: {'retrieval': 0.3, 'cross_encoder': 0.7}
    """

    def __init__(
        self,
        cross_encoder: CrossEncoderReranker,
        weights: Dict[str, float] = None,
    ):
        """Initialize ensemble re-ranker"""
        self.cross_encoder = cross_encoder
        self.weights = weights or {
            'retrieval': 0.2,      # Original retrieval score
            'cross_encoder': 0.8,  # Cross-encoder gets most weight
        }

        # Validate weights
        total_weight = sum(self.weights.values())
        if not (0.99 <= total_weight <= 1.01):
            logger.warning(f"Weights sum to {total_weight}, normalizing to 1.0")
            self.weights = {k: v/total_weight for k, v in self.weights.items()}

        logger.info(f"Ensemble re-ranker initialized with weights: {self.weights}")

    def rerank(
        self,
        query: str,
        documents: List[Dict],
        top_k: int = 5,
    ) -> List[Dict]:
        """
        Re-rank using ensemble of scores.

        Args:
            query: Search query
            documents: Documents to re-rank
            top_k: Number of results to return

        Returns:
            Re-ranked documents with ensemble scores
        """
        # Get cross-encoder scores
        reranked = self.cross_encoder.rerank(query, documents, top_k=len(documents))

        # Normalize scores to [0, 1]
        def normalize_scores(docs, score_key):
            scores = [doc.get(score_key, 0) for doc in docs]
            if not scores or max(scores) == min(scores):
                return docs
            min_score, max_score = min(scores), max(scores)
            for doc in docs:
                if score_key in doc:
                    doc[f'{score_key}_norm'] = (
                        (doc[score_key] - min_score) / (max_score - min_score)
                    )
            return docs

        # Normalize all scores
        reranked = normalize_scores(reranked, 'original_score')
        reranked = normalize_scores(reranked, 'rerank_score')

        # Calculate ensemble score
        for doc in reranked:
            ensemble_score = (
                self.weights['retrieval'] * doc.get('original_score_norm', 0) +
                self.weights['cross_encoder'] * doc.get('rerank_score_norm', 0)
            )
            doc['ensemble_score'] = ensemble_score
            doc['similarity'] = ensemble_score  # For consistency

        # Sort by ensemble score
        reranked = sorted(
            reranked,
            key=lambda x: x['ensemble_score'],
            reverse=True
        )[:top_k]

        logger.info(f"Ensemble re-ranking complete, returned {len(reranked)} results")

        return reranked
