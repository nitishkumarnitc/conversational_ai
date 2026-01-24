"""
LangFuse integration for tracing and observability.
Tracks LLM calls, retrieval operations, and end-to-end pipeline execution.
"""
from typing import Optional, Dict, Any, List
from contextlib import contextmanager
import time
from langfuse import Langfuse
from langfuse.decorators import observe, langfuse_context
from src.shared.config.settings import settings
from src.shared.logging.logger import get_logger

logger = get_logger(__name__)


class LangfuseTracer:
    """Wrapper for LangFuse tracing functionality"""

    def __init__(self):
        self.enabled = settings.observability.enabled
        self.client: Optional[Langfuse] = None

        if self.enabled:
            try:
                if not settings.observability.langfuse_public_key or not settings.observability.langfuse_secret_key:
                    logger.warning("LangFuse keys not configured. Observability disabled.")
                    self.enabled = False
                else:
                    self.client = Langfuse(
                        public_key=settings.observability.langfuse_public_key,
                        secret_key=settings.observability.langfuse_secret_key,
                        host=settings.observability.langfuse_host
                    )
                    logger.info(f"LangFuse initialized with host: {settings.observability.langfuse_host}")
            except Exception as e:
                logger.error(f"Failed to initialize LangFuse: {e}")
                self.enabled = False

    @contextmanager
    def trace_query(self, query: str, metadata: Optional[Dict[str, Any]] = None):
        """Context manager for tracing a complete query"""
        if not self.enabled or not self.client:
            yield None
            return

        trace = self.client.trace(
            name="rag_query",
            input={"query": query},
            metadata=metadata or {}
        )

        try:
            yield trace
        finally:
            if trace:
                trace.update(status="completed")

    def trace_retrieval(
        self,
        trace_id: Optional[str],
        query: str,
        results: List[Dict[str, Any]],
        retrieval_time: float,
        metadata: Optional[Dict[str, Any]] = None
    ):
        """Trace document retrieval operation"""
        if not self.enabled or not self.client:
            return

        try:
            self.client.span(
                trace_id=trace_id,
                name="retrieval",
                input={"query": query},
                output={
                    "num_results": len(results),
                    "top_similarity": results[0]["similarity_score"] if results else 0.0,
                    "avg_similarity": sum(r["similarity_score"] for r in results) / len(results) if results else 0.0
                },
                metadata={
                    **(metadata or {}),
                    "retrieval_time_ms": retrieval_time * 1000,
                    "top_k": len(results)
                }
            )
        except Exception as e:
            logger.error(f"Failed to trace retrieval: {e}")

    def trace_llm_generation(
        self,
        trace_id: Optional[str],
        prompt: str,
        response: str,
        model: str,
        generation_time: float,
        token_count: Optional[int] = None,
        metadata: Optional[Dict[str, Any]] = None
    ):
        """Trace LLM generation operation"""
        if not self.enabled or not self.client:
            return

        try:
            self.client.generation(
                trace_id=trace_id,
                name="llm_generation",
                model=model,
                input=prompt,
                output=response,
                metadata={
                    **(metadata or {}),
                    "generation_time_ms": generation_time * 1000,
                    "token_count": token_count
                }
            )
        except Exception as e:
            logger.error(f"Failed to trace LLM generation: {e}")

    def trace_cache_hit(
        self,
        trace_id: Optional[str],
        query: str,
        cache_hit: bool,
        similarity_score: Optional[float] = None
    ):
        """Trace cache lookup operation"""
        if not self.enabled or not self.client:
            return

        try:
            self.client.span(
                trace_id=trace_id,
                name="cache_lookup",
                input={"query": query},
                output={"cache_hit": cache_hit},
                metadata={
                    "similarity_score": similarity_score
                }
            )
        except Exception as e:
            logger.error(f"Failed to trace cache operation: {e}")

    def flush(self):
        """Flush pending traces to LangFuse"""
        if self.enabled and self.client:
            try:
                self.client.flush()
            except Exception as e:
                logger.error(f"Failed to flush LangFuse traces: {e}")


# Global tracer instance
tracer = LangfuseTracer()


# Decorator for automatic function tracing
def trace_function(name: Optional[str] = None):
    """Decorator to trace function execution"""
    def decorator(func):
        if not tracer.enabled:
            return func

        return observe(name=name or func.__name__)(func)
    return decorator
