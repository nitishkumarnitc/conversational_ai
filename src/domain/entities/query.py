"""
Query entity representing a user question/query.
"""
from dataclasses import dataclass, field
from typing import Optional, List
from datetime import datetime
from enum import Enum


class QueryType(Enum):
    """Types of queries the system can handle"""
    FACTUAL = "factual"  # Fact-based questions
    ANALYTICAL = "analytical"  # Analysis questions
    COMPARATIVE = "comparative"  # Comparison questions
    PROCEDURAL = "procedural"  # How-to questions
    GREETING = "greeting"  # Greetings/chitchat


@dataclass
class Query:
    """
    Query entity with validation and business rules.

    Represents a user's question to the RAG system.
    """
    text: str
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    query_type: QueryType = QueryType.FACTUAL
    created_at: datetime = field(default_factory=datetime.utcnow)
    metadata: dict = field(default_factory=dict)

    def __post_init__(self):
        """Validate query after initialization"""
        if not self.text or not self.text.strip():
            raise ValueError("Query text cannot be empty")

        if len(self.text) > 2000:
            raise ValueError("Query text exceeds maximum length of 2000 characters")

        # Auto-detect query type if not explicitly set
        if self.query_type == QueryType.FACTUAL:
            self.query_type = self._detect_query_type()

    def _detect_query_type(self) -> QueryType:
        """Detect query type from text patterns"""
        text_lower = self.text.lower().strip()

        # Check for greetings
        greetings = ['hello', 'hi', 'hey', 'greetings', 'good morning', 'good afternoon']
        if any(text_lower.startswith(g) for g in greetings):
            return QueryType.GREETING

        # Check for procedural questions
        if any(text_lower.startswith(w) for w in ['how to', 'how do', 'how can', 'steps to']):
            return QueryType.PROCEDURAL

        # Check for comparative questions
        if any(word in text_lower for word in ['compare', 'difference', 'versus', 'vs', 'better than']):
            return QueryType.COMPARATIVE

        # Check for analytical questions
        if any(text_lower.startswith(w) for w in ['why', 'explain', 'analyze', 'what caused']):
            return QueryType.ANALYTICAL

        return QueryType.FACTUAL

    def is_valid_for_rag(self) -> bool:
        """Check if query should be processed by RAG pipeline"""
        # Greetings shouldn't go through RAG
        return self.query_type != QueryType.GREETING

    def get_search_keywords(self) -> List[str]:
        """Extract keywords for search (basic implementation)"""
        # Remove common stop words
        stop_words = {'the', 'a', 'an', 'is', 'are', 'was', 'were', 'in', 'on', 'at', 'to', 'for'}
        words = self.text.lower().split()
        keywords = [w for w in words if w not in stop_words and len(w) > 2]
        return keywords

    def __repr__(self) -> str:
        preview = self.text[:50] + "..." if len(self.text) > 50 else self.text
        return f"Query(type={self.query_type.value}, text='{preview}')"
