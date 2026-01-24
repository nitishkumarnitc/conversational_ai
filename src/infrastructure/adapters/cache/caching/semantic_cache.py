"""
Semantic caching system with similarity-based retrieval.

Caches query responses and retrieves them based on semantic similarity
to avoid redundant LLM calls for similar questions.
"""
import json
import hashlib
from typing import Optional, Dict, Any
import redis
from numpy import dot
from numpy.linalg import norm
from src.shared.config.settings import settings
from src.infrastructure.adapters.embeddings.service import EmbeddingService
from src.shared.logging.logger import get_logger

logger = get_logger(__name__)


class SemanticCache:
    """Semantic cache using Redis and embedding similarity"""

    def __init__(
        self,
        embedding_service: Optional[EmbeddingService] = None,
        redis_url: Optional[str] = None,
        ttl: Optional[int] = None,
        similarity_threshold: Optional[float] = None
    ):
        """
        Initialize semantic cache.

        Args:
            embedding_service: Service for generating query embeddings
            redis_url: Redis connection URL
            ttl: Cache TTL in seconds
            similarity_threshold: Minimum similarity for cache hit
        """
        self.embedding_service = embedding_service or EmbeddingService()
        self.redis_url = redis_url or settings.cache.redis_url
        self.ttl = ttl or settings.cache.ttl
        self.similarity_threshold = similarity_threshold or settings.cache.similarity_threshold
        self.enabled = settings.cache.enabled

        # Initialize Redis connection
        try:
            self.redis_client = redis.from_url(self.redis_url, decode_responses=True)
            self.redis_client.ping()
            logger.info(f"Connected to Redis at {self.redis_url}")
        except Exception as e:
            logger.warning(f"Could not connect to Redis: {e}. Caching disabled.")
            self.enabled = False
            self.redis_client = None

    def _get_cache_key(self, query: str, context_hash: str) -> str:
        """Generate cache key from query and context"""
        combined = f"{query}:{context_hash}"
        return f"semantic_cache:{hashlib.md5(combined.encode()).hexdigest()}"

    def _compute_similarity(self, embedding1, embedding2) -> float:
        """Compute cosine similarity between embeddings"""
        return float(dot(embedding1, embedding2) / (norm(embedding1) * norm(embedding2)))

    def get(self, query: str, context_hash: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve cached response if similar query exists.

        Args:
            query: User query
            context_hash: Hash of retrieval context

        Returns:
            Cached response if found, None otherwise
        """
        if not self.enabled or not self.redis_client:
            return None

        try:
            # Generate query embedding
            query_embedding = self.embedding_service.embed_text(query)

            # Get all cache keys with embeddings
            pattern = f"semantic_cache:*:embedding"
            cached_keys = self.redis_client.keys(pattern)

            best_match = None
            best_similarity = 0.0

            for key in cached_keys:
                try:
                    # Get cached embedding
                    cached_embedding_str = self.redis_client.get(key)
                    if not cached_embedding_str:
                        continue

                    cached_embedding = json.loads(cached_embedding_str)

                    # Compute similarity
                    similarity = self._compute_similarity(query_embedding, cached_embedding)

                    if similarity > best_similarity and similarity >= self.similarity_threshold:
                        best_similarity = similarity
                        # Extract base key
                        base_key = key.replace(":embedding", "")
                        best_match = base_key

                except Exception as e:
                    logger.debug(f"Error processing cache key {key}: {e}")
                    continue

            if best_match:
                # Retrieve cached response
                response_str = self.redis_client.get(best_match)
                if response_str:
                    logger.info(f"Cache hit! Similarity: {best_similarity:.4f}")
                    return json.loads(response_str)

            logger.debug("Cache miss")
            return None

        except Exception as e:
            logger.error(f"Error retrieving from cache: {e}")
            return None

    def set(self, query: str, context_hash: str, response: Dict[str, Any]):
        """
        Store query response in cache.

        Args:
            query: User query
            context_hash: Hash of retrieval context
            response: Response to cache
        """
        if not self.enabled or not self.redis_client:
            return

        try:
            # Generate query embedding
            query_embedding = self.embedding_service.embed_text(query)

            # Generate base key
            base_key = self._get_cache_key(query, context_hash)

            # Store response
            self.redis_client.setex(
                base_key,
                self.ttl,
                json.dumps(response)
            )

            # Store embedding separately for similarity search
            embedding_key = f"{base_key}:embedding"
            self.redis_client.setex(
                embedding_key,
                self.ttl,
                json.dumps(query_embedding.tolist())
            )

            logger.info(f"Cached response for query (TTL: {self.ttl}s)")

        except Exception as e:
            logger.error(f"Error storing in cache: {e}")

    def clear(self):
        """Clear all cache entries"""
        if not self.enabled or not self.redis_client:
            return

        try:
            pattern = "semantic_cache:*"
            keys = self.redis_client.keys(pattern)
            if keys:
                self.redis_client.delete(*keys)
                logger.info(f"Cleared {len(keys)} cache entries")
        except Exception as e:
            logger.error(f"Error clearing cache: {e}")

    def get_stats(self) -> Dict[str, int]:
        """Get cache statistics"""
        if not self.enabled or not self.redis_client:
            return {"enabled": False, "entries": 0}

        try:
            pattern = "semantic_cache:*"
            keys = self.redis_client.keys(pattern)
            # Divide by 2 because we store embedding + response
            entry_count = len([k for k in keys if ":embedding" not in k])
            return {
                "enabled": True,
                "entries": entry_count,
                "total_keys": len(keys)
            }
        except Exception as e:
            logger.error(f"Error getting cache stats: {e}")
            return {"enabled": False, "entries": 0, "error": str(e)}
