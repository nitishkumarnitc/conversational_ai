"""
Prometheus metrics for monitoring application performance.
Tracks query latency, cache hit rates, token usage, and error rates.
"""
from prometheus_client import Counter, Histogram, Gauge, generate_latest, REGISTRY
from typing import Optional
import time
from functools import wraps
from src.shared.logging.logger import get_logger

logger = get_logger(__name__)


class PrometheusMetrics:
    """Prometheus metrics collector for RAG application"""

    def __init__(self):
        # Query metrics
        self.query_total = Counter(
            'rag_queries_total',
            'Total number of queries processed',
            ['status', 'cache_hit']
        )

        self.query_duration = Histogram(
            'rag_query_duration_seconds',
            'Query processing duration in seconds',
            ['operation'],
            buckets=(0.01, 0.05, 0.1, 0.5, 1.0, 2.0, 5.0, 10.0)
        )

        # Retrieval metrics
        self.retrieval_documents = Histogram(
            'rag_retrieval_documents',
            'Number of documents retrieved',
            buckets=(1, 3, 5, 10, 20, 50)
        )

        self.retrieval_similarity = Histogram(
            'rag_retrieval_similarity_score',
            'Average similarity score of retrieved documents',
            buckets=(0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0)
        )

        # LLM metrics
        self.llm_tokens = Counter(
            'rag_llm_tokens_total',
            'Total number of tokens processed',
            ['type']  # prompt, completion
        )

        self.llm_duration = Histogram(
            'rag_llm_duration_seconds',
            'LLM generation duration in seconds',
            ['model'],
            buckets=(0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 30.0)
        )

        # Cache metrics
        self.cache_operations = Counter(
            'rag_cache_operations_total',
            'Total cache operations',
            ['operation', 'result']  # get/set, hit/miss
        )

        self.cache_size = Gauge(
            'rag_cache_entries',
            'Number of entries in cache'
        )

        # Error metrics
        self.errors_total = Counter(
            'rag_errors_total',
            'Total number of errors',
            ['error_type', 'component']
        )

        # System metrics
        self.vector_store_size = Gauge(
            'rag_vector_store_documents',
            'Number of documents in vector store'
        )

        logger.info("Prometheus metrics initialized")

    def track_query(self, status: str = "success", cache_hit: bool = False):
        """Track a query execution"""
        self.query_total.labels(
            status=status,
            cache_hit="true" if cache_hit else "false"
        ).inc()

    def track_query_duration(self, operation: str, duration: float):
        """Track query operation duration"""
        self.query_duration.labels(operation=operation).observe(duration)

    def track_retrieval(self, num_docs: int, avg_similarity: float):
        """Track retrieval metrics"""
        self.retrieval_documents.observe(num_docs)
        self.retrieval_similarity.observe(avg_similarity)

    def track_llm(self, model: str, duration: float, prompt_tokens: int = 0, completion_tokens: int = 0):
        """Track LLM generation metrics"""
        self.llm_duration.labels(model=model).observe(duration)
        if prompt_tokens > 0:
            self.llm_tokens.labels(type="prompt").inc(prompt_tokens)
        if completion_tokens > 0:
            self.llm_tokens.labels(type="completion").inc(completion_tokens)

    def track_cache(self, operation: str, result: str):
        """Track cache operations"""
        self.cache_operations.labels(operation=operation, result=result).inc()

    def track_error(self, error_type: str, component: str):
        """Track an error occurrence"""
        self.errors_total.labels(error_type=error_type, component=component).inc()

    def update_cache_size(self, size: int):
        """Update cache size gauge"""
        self.cache_size.set(size)

    def update_vector_store_size(self, size: int):
        """Update vector store size gauge"""
        self.vector_store_size.set(size)

    def get_metrics(self) -> bytes:
        """Get current metrics in Prometheus format"""
        return generate_latest(REGISTRY)

    def time_operation(self, operation: str):
        """Context manager to time an operation"""
        class Timer:
            def __init__(self, metrics_obj, op_name):
                self.metrics = metrics_obj
                self.operation = op_name
                self.start_time = None

            def __enter__(self):
                self.start_time = time.time()
                return self

            def __exit__(self, exc_type, exc_val, exc_tb):
                duration = time.time() - self.start_time
                self.metrics.track_query_duration(self.operation, duration)

        return Timer(self, operation)


# Global metrics instance
metrics = PrometheusMetrics()


def track_time(operation: str):
    """Decorator to track function execution time"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                duration = time.time() - start_time
                metrics.track_query_duration(operation, duration)
                return result
            except Exception as e:
                duration = time.time() - start_time
                metrics.track_query_duration(operation, duration)
                metrics.track_error(type(e).__name__, operation)
                raise
        return wrapper
    return decorator
