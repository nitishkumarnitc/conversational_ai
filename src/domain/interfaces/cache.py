"""
Cache Interface - Defines what the domain needs from caching.
"""
from abc import ABC, abstractmethod
from typing import Optional, Any
from src.domain.entities.query import Query
from src.domain.entities.answer import Answer


class CacheInterface(ABC):
    """
    Interface (interface) for caching.

    This defines what the domain layer needs from cache systems,
    without depending on specific implementations (Redis, Memcached, in-memory, etc.)
    """

    @abstractmethod
    def get_cached_answer(self, query: Query) -> Optional[Answer]:
        """
        Get cached answer for a query.

        Uses semantic similarity to find similar cached queries.

        Args:
            query: The user query

        Returns:
            Cached Answer if found, None otherwise
        """
        pass

    @abstractmethod
    def cache_answer(self, query: Query, answer: Answer, ttl: int = 3600):
        """
        Cache an answer for a query.

        Args:
            query: The user query
            answer: The generated answer
            ttl: Time to live in seconds
        """
        pass

    @abstractmethod
    def clear(self):
        """Clear entire cache"""
        pass

    @abstractmethod
    def get_stats(self) -> dict:
        """
        Get cache statistics.

        Returns:
            Dictionary with cache metrics (hits, misses, size, etc.)
        """
        pass
