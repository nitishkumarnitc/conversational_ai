"""
Custom Metrics for RAG Evaluation

Additional metrics beyond RAGAS for comprehensive assessment:
1. Retrieval Quality: Precision, Recall, MRR
2. Latency: Response time, TTFB
3. Cost: Token usage, API costs
4. User Experience: Confidence distribution
"""

from typing import List, Dict, Optional
from dataclasses import dataclass, asdict
import numpy as np
from loguru import logger
import time


@dataclass
class RetrievalMetrics:
    """Metrics for retrieval quality"""
    precision_at_k: float
    recall_at_k: Optional[float]
    mrr: float  # Mean Reciprocal Rank
    avg_similarity: float
    num_results: int


@dataclass
class LatencyMetrics:
    """Latency and performance metrics"""
    total_time: float
    retrieval_time: float
    generation_time: float
    ttfb: Optional[float]  # Time to first byte (streaming)


@dataclass
class CostMetrics:
    """Cost tracking metrics"""
    input_tokens: int
    output_tokens: int
    total_tokens: int
    estimated_cost_usd: float


class CustomMetrics:
    """
    Custom metrics calculator for RAG evaluation.

    Provides metrics complementary to RAGAS:
    - Retrieval quality (precision, recall, MRR)
    - Performance (latency, throughput)
    - Cost (token usage, API costs)
    """

    # Pricing per 1M tokens (as of 2024)
    PRICING = {
        'gpt-4o': {'input': 2.50, 'output': 10.00},
        'gpt-4o-mini': {'input': 0.15, 'output': 0.60},
        'gpt-4-turbo': {'input': 10.00, 'output': 30.00},
        'claude-3-5-sonnet-20241022': {'input': 3.00, 'output': 15.00},
        'claude-3-opus-20240229': {'input': 15.00, 'output': 75.00},
        'claude-3-haiku-20240307': {'input': 0.25, 'output': 1.25},
    }

    def __init__(self):
        """Initialize custom metrics calculator"""
        logger.info("Custom metrics calculator initialized")

    def calculate_retrieval_metrics(
        self,
        retrieved_docs: List[Dict],
        relevant_docs: Optional[List[str]] = None,
        top_k: int = 5
    ) -> RetrievalMetrics:
        """
        Calculate retrieval quality metrics.

        Args:
            retrieved_docs: List of retrieved documents with similarity scores
            relevant_docs: Optional list of known relevant doc IDs for recall
            top_k: Number of results to consider

        Returns:
            RetrievalMetrics with quality scores
        """
        if not retrieved_docs:
            return RetrievalMetrics(
                precision_at_k=0.0,
                recall_at_k=None,
                mrr=0.0,
                avg_similarity=0.0,
                num_results=0
            )

        top_docs = retrieved_docs[:top_k]

        # Average similarity score (proxy for precision)
        similarities = [doc.get('similarity', 0) for doc in top_docs]
        avg_similarity = np.mean(similarities) if similarities else 0.0

        # Precision@K: Assume docs above similarity threshold are relevant
        threshold = 0.5
        relevant_count = sum(1 for sim in similarities if sim >= threshold)
        precision_at_k = relevant_count / len(top_docs) if top_docs else 0.0

        # Recall@K: Only if ground truth provided
        recall_at_k = None
        if relevant_docs:
            retrieved_ids = {self._doc_id(doc) for doc in top_docs}
            relevant_ids = set(relevant_docs)
            recall_at_k = len(retrieved_ids & relevant_ids) / len(relevant_ids) if relevant_ids else 0.0

        # Mean Reciprocal Rank: Position of first relevant doc
        mrr = 0.0
        for rank, doc in enumerate(top_docs, 1):
            if doc.get('similarity', 0) >= threshold:
                mrr = 1.0 / rank
                break

        logger.debug(
            f"Retrieval metrics: P@{top_k}={precision_at_k:.3f}, "
            f"MRR={mrr:.3f}, avg_sim={avg_similarity:.3f}"
        )

        return RetrievalMetrics(
            precision_at_k=precision_at_k,
            recall_at_k=recall_at_k,
            mrr=mrr,
            avg_similarity=avg_similarity,
            num_results=len(retrieved_docs)
        )

    def _doc_id(self, doc: Dict) -> str:
        """Generate ID for document"""
        metadata = doc.get('metadata', {})
        return f"{metadata.get('source', 'unknown')}_{metadata.get('chunk_id', 0)}"

    def calculate_latency_metrics(
        self,
        start_time: float,
        retrieval_end_time: Optional[float] = None,
        generation_end_time: Optional[float] = None,
        ttfb: Optional[float] = None
    ) -> LatencyMetrics:
        """
        Calculate latency metrics.

        Args:
            start_time: Query start timestamp
            retrieval_end_time: When retrieval completed
            generation_end_time: When generation completed
            ttfb: Time to first byte (streaming)

        Returns:
            LatencyMetrics
        """
        total_time = time.time() - start_time

        retrieval_time = 0.0
        if retrieval_end_time:
            retrieval_time = retrieval_end_time - start_time

        generation_time = 0.0
        if generation_end_time and retrieval_end_time:
            generation_time = generation_end_time - retrieval_end_time

        return LatencyMetrics(
            total_time=total_time,
            retrieval_time=retrieval_time,
            generation_time=generation_time,
            ttfb=ttfb
        )

    def calculate_cost_metrics(
        self,
        model_name: str,
        input_tokens: int,
        output_tokens: int
    ) -> CostMetrics:
        """
        Calculate cost metrics.

        Args:
            model_name: Model used for generation
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens

        Returns:
            CostMetrics with cost estimation
        """
        total_tokens = input_tokens + output_tokens

        # Get pricing (fallback to gpt-4o-mini)
        pricing = self.PRICING.get(model_name)
        if not pricing:
            # Try partial match
            for model_prefix, price in self.PRICING.items():
                if model_name.startswith(model_prefix):
                    pricing = price
                    break

        if not pricing:
            logger.warning(f"Unknown model {model_name}, using gpt-4o-mini pricing")
            pricing = self.PRICING['gpt-4o-mini']

        # Calculate cost
        input_cost = (input_tokens / 1_000_000) * pricing['input']
        output_cost = (output_tokens / 1_000_000) * pricing['output']
        total_cost = input_cost + output_cost

        return CostMetrics(
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=total_tokens,
            estimated_cost_usd=total_cost
        )

    def calculate_confidence_distribution(
        self,
        results: List[Dict]
    ) -> Dict:
        """
        Analyze confidence score distribution across queries.

        Args:
            results: List of query results with confidence levels

        Returns:
            Dict with distribution statistics
        """
        if not results:
            return {
                'high': 0,
                'medium': 0,
                'low': 0,
                'high_pct': 0.0,
                'avg_similarity': 0.0
            }

        confidence_counts = {'high': 0, 'medium': 0, 'low': 0}

        for result in results:
            confidence = result.get('confidence', 'low')
            confidence_counts[confidence] = confidence_counts.get(confidence, 0) + 1

        total = len(results)

        # Calculate average similarity
        similarities = [
            result.get('avg_similarity', 0)
            for result in results
        ]
        avg_similarity = np.mean(similarities) if similarities else 0.0

        return {
            **confidence_counts,
            'high_pct': (confidence_counts['high'] / total * 100) if total > 0 else 0,
            'medium_pct': (confidence_counts['medium'] / total * 100) if total > 0 else 0,
            'low_pct': (confidence_counts['low'] / total * 100) if total > 0 else 0,
            'avg_similarity': avg_similarity,
            'total_queries': total
        }

    def aggregate_metrics(
        self,
        retrieval_metrics: List[RetrievalMetrics],
        latency_metrics: List[LatencyMetrics],
        cost_metrics: List[CostMetrics]
    ) -> Dict:
        """
        Aggregate metrics across multiple queries.

        Args:
            retrieval_metrics: List of retrieval metrics
            latency_metrics: List of latency metrics
            cost_metrics: List of cost metrics

        Returns:
            Dict with aggregated statistics
        """
        # Retrieval aggregates
        avg_precision = np.mean([m.precision_at_k for m in retrieval_metrics])
        avg_mrr = np.mean([m.mrr for m in retrieval_metrics])
        avg_similarity = np.mean([m.avg_similarity for m in retrieval_metrics])

        recall_values = [m.recall_at_k for m in retrieval_metrics if m.recall_at_k is not None]
        avg_recall = np.mean(recall_values) if recall_values else None

        # Latency aggregates
        avg_total_time = np.mean([m.total_time for m in latency_metrics])
        avg_retrieval_time = np.mean([m.retrieval_time for m in latency_metrics])
        avg_generation_time = np.mean([m.generation_time for m in latency_metrics])
        p95_latency = np.percentile([m.total_time for m in latency_metrics], 95) if latency_metrics else 0

        # Cost aggregates
        total_input_tokens = sum(m.input_tokens for m in cost_metrics)
        total_output_tokens = sum(m.output_tokens for m in cost_metrics)
        total_cost = sum(m.estimated_cost_usd for m in cost_metrics)

        return {
            'retrieval': {
                'avg_precision_at_k': avg_precision,
                'avg_recall_at_k': avg_recall,
                'avg_mrr': avg_mrr,
                'avg_similarity': avg_similarity,
            },
            'latency': {
                'avg_total_time': avg_total_time,
                'avg_retrieval_time': avg_retrieval_time,
                'avg_generation_time': avg_generation_time,
                'p95_latency': p95_latency,
            },
            'cost': {
                'total_input_tokens': total_input_tokens,
                'total_output_tokens': total_output_tokens,
                'total_tokens': total_input_tokens + total_output_tokens,
                'total_cost_usd': total_cost,
                'cost_per_query': total_cost / len(cost_metrics) if cost_metrics else 0,
            },
            'num_queries': len(latency_metrics)
        }
