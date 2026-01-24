"""
Answer entity representing the RAG system's response.
"""
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from datetime import datetime
from enum import Enum


class ConfidenceLevel(Enum):
    """Confidence levels for answers"""
    HIGH = "high"  # >0.8 similarity, 3+ sources
    MEDIUM = "medium"  # 0.6-0.8 similarity, 2+ sources
    LOW = "low"  # <0.6 similarity or 1 source
    UNCERTAIN = "uncertain"  # No good sources found


@dataclass
class Source:
    """Source document reference"""
    document_id: str
    content: str
    page: Optional[int] = None
    similarity_score: float = 0.0
    source_file: Optional[str] = None

    def __repr__(self) -> str:
        page_info = f", page {self.page}" if self.page else ""
        return f"Source({self.source_file}{page_info}, score={self.similarity_score:.3f})"


@dataclass
class Answer:
    """
    Answer entity with sources and confidence.

    Represents the RAG system's response to a query.
    """
    query_text: str
    answer_text: str
    sources: List[Source] = field(default_factory=list)
    confidence: ConfidenceLevel = ConfidenceLevel.UNCERTAIN
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)
    cached: bool = False
    response_time_ms: Optional[float] = None

    def __post_init__(self):
        """Validate answer and compute confidence"""
        if not self.answer_text or not self.answer_text.strip():
            raise ValueError("Answer text cannot be empty")

        # Auto-compute confidence if not explicitly set
        if self.confidence == ConfidenceLevel.UNCERTAIN and self.sources:
            self.confidence = self._compute_confidence()

    def _compute_confidence(self) -> ConfidenceLevel:
        """Compute confidence based on sources"""
        if not self.sources:
            return ConfidenceLevel.UNCERTAIN

        avg_similarity = sum(s.similarity_score for s in self.sources) / len(self.sources)
        num_sources = len(self.sources)

        if avg_similarity >= 0.8 and num_sources >= 3:
            return ConfidenceLevel.HIGH
        elif avg_similarity >= 0.6 and num_sources >= 2:
            return ConfidenceLevel.MEDIUM
        elif avg_similarity >= 0.5:
            return ConfidenceLevel.LOW
        else:
            return ConfidenceLevel.UNCERTAIN

    @property
    def average_similarity(self) -> float:
        """Get average similarity score from sources"""
        if not self.sources:
            return 0.0
        return sum(s.similarity_score for s in self.sources) / len(self.sources)

    def is_reliable(self) -> bool:
        """Check if answer is reliable enough to present"""
        return self.confidence in [ConfidenceLevel.HIGH, ConfidenceLevel.MEDIUM]

    def get_unique_sources(self) -> List[str]:
        """Get list of unique source files"""
        sources = set()
        for source in self.sources:
            if source.source_file:
                sources.add(source.source_file)
        return sorted(list(sources))

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for API response"""
        return {
            "answer": self.answer_text,
            "confidence": self.confidence.value,
            "sources": [
                {
                    "content": s.content,
                    "page": s.page,
                    "source": s.source_file,
                    "similarity": round(s.similarity_score, 3)
                }
                for s in self.sources
            ],
            "cached": self.cached,
            "response_time_ms": self.response_time_ms,
            "average_similarity": round(self.average_similarity, 3)
        }

    def __repr__(self) -> str:
        return f"Answer(confidence={self.confidence.value}, sources={len(self.sources)}, cached={self.cached})"
