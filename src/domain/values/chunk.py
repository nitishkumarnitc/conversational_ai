"""
Chunk value object (immutable).
"""
from dataclasses import dataclass
from typing import Optional, Dict, Any


@dataclass(frozen=True)
class Chunk:
    """
    Immutable chunk value object.

    Represents a piece of text extracted from a document.
    """
    text: str
    source: str
    chunk_index: int
    start_char: int = 0
    end_char: int = 0
    page: Optional[int] = None
    metadata: tuple = ()  # Tuple for immutability

    def __post_init__(self):
        """Validate chunk after initialization"""
        if not self.text or not self.text.strip():
            raise ValueError("Chunk text cannot be empty")

        if self.chunk_index < 0:
            raise ValueError("Chunk index must be non-negative")

        if self.end_char > 0 and self.start_char >= self.end_char:
            raise ValueError("start_char must be less than end_char")

    @property
    def length(self) -> int:
        """Get chunk text length"""
        return len(self.text)

    @property
    def word_count(self) -> int:
        """Get approximate word count"""
        return len(self.text.split())

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'text': self.text,
            'source': self.source,
            'chunk_index': self.chunk_index,
            'page': self.page,
            'length': self.length,
            'metadata': dict(self.metadata) if self.metadata else {}
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Chunk":
        """Create chunk from dictionary"""
        metadata_dict = data.get('metadata', {})
        metadata_tuple = tuple(metadata_dict.items()) if metadata_dict else ()

        return cls(
            text=data['text'],
            source=data['source'],
            chunk_index=data['chunk_index'],
            start_char=data.get('start_char', 0),
            end_char=data.get('end_char', 0),
            page=data.get('page'),
            metadata=metadata_tuple
        )

    def __repr__(self) -> str:
        preview = self.text[:50] + "..." if len(self.text) > 50 else self.text
        return f"Chunk(#{self.chunk_index}, source='{self.source}', text='{preview}')"
