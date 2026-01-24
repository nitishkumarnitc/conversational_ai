"""
Document entity representing a business document in the RAG system.
"""
from dataclasses import dataclass, field
from typing import Optional, Dict, Any
from datetime import datetime


@dataclass
class Document:
    """
    Document entity with business rules and behavior.

    Represents a source document that can be indexed and queried.
    """
    content: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    id: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.utcnow)

    def __post_init__(self):
        """Validate document after initialization"""
        if not self.content or not self.content.strip():
            raise ValueError("Document content cannot be empty")

        if len(self.content) > 10_000_000:  # 10MB text limit
            raise ValueError("Document content exceeds maximum size")

    @property
    def source(self) -> Optional[str]:
        """Get document source from metadata"""
        return self.metadata.get('source')

    @property
    def page(self) -> Optional[int]:
        """Get page number from metadata"""
        return self.metadata.get('page')

    @property
    def title(self) -> Optional[str]:
        """Get document title from metadata"""
        return self.metadata.get('title')

    def is_valid_for_indexing(self) -> bool:
        """Check if document meets indexing requirements"""
        return (
            len(self.content.strip()) >= 10 and  # Minimum content length
            self.source is not None  # Must have source
        )

    def __repr__(self) -> str:
        source_info = f" from {self.source}" if self.source else ""
        return f"Document({self.id}{source_info}, {len(self.content)} chars)"
