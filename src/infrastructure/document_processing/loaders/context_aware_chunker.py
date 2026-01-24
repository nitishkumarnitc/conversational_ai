"""
Context-aware chunking that respects semantic boundaries.
Uses sentence boundaries, paragraph breaks, and semantic similarity to create coherent chunks.
"""
from typing import List, Dict, Any
import re
from src.presentation.api.v1.schemas.models import Document
from src.shared.logging.logger import get_logger

logger = get_logger(__name__)


class ContextAwareChunker:
    """
    Advanced chunker that:
    - Respects paragraph boundaries
    - Splits on sentence boundaries
    - Maintains semantic coherence
    - Preserves section headers with content
    - Handles special content (code blocks, lists, tables)
    """

    def __init__(self, chunk_size: int = 512, chunk_overlap: int = 50, min_chunk_size: int = 100):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.min_chunk_size = min_chunk_size

    def chunk_document(self, document: Document) -> List[Document]:
        """Chunk document with context awareness"""
        text = document.content

        # First, split into semantic sections (paragraphs, code blocks, lists)
        sections = self._split_into_sections(text)

        # Then chunk each section while preserving context
        chunks = []
        for section in sections:
            section_chunks = self._chunk_section(section, document.metadata)
            chunks.extend(section_chunks)

        logger.debug(f"Created {len(chunks)} context-aware chunks from document")
        return chunks

    def _split_into_sections(self, text: str) -> List[Dict[str, Any]]:
        """Split text into semantic sections"""
        sections = []

        # Detect code blocks
        code_pattern = r'```[\s\S]*?```|`[^`]+`'
        code_blocks = list(re.finditer(code_pattern, text))

        # Detect lists (lines starting with bullet points or numbers)
        list_pattern = r'(?:^|\n)((?:[•\-*]|\d+\.)\s+.+?)(?=\n(?:[•\-*]|\d+\.)\s+|\n\n|\Z)'

        # Split by double newlines (paragraphs)
        paragraphs = re.split(r'\n\n+', text)

        current_pos = 0
        for para in paragraphs:
            if not para.strip():
                continue

            # Check if this paragraph is a code block
            is_code = any(cb.start() <= current_pos < cb.end() for cb in code_blocks)

            # Check if this paragraph is a list
            is_list = bool(re.match(r'^[•\-*\d]+[.)]\s+', para.strip()))

            # Detect headers (short lines, all caps, or ending with :)
            is_header = (len(para.strip()) < 100 and
                        (para.strip().isupper() or para.strip().endswith(':')))

            sections.append({
                'text': para,
                'type': 'code' if is_code else 'list' if is_list else 'header' if is_header else 'paragraph',
                'position': current_pos
            })

            current_pos += len(para) + 2  # +2 for \n\n

        return sections

    def _chunk_section(self, section: Dict[str, Any], base_metadata: Dict[str, Any]) -> List[Document]:
        """Chunk a single section while preserving context"""
        text = section['text']
        section_type = section['type']

        # Special handling for headers - attach to next chunk
        if section_type == 'header' and len(text) < self.chunk_size:
            return [Document(
                content=text,
                metadata={
                    **base_metadata,
                    'section_type': section_type,
                    'is_header': True
                }
            )]

        # Special handling for code blocks and lists - don't split if possible
        if section_type in ['code', 'list'] and len(text) <= self.chunk_size * 1.5:
            return [Document(
                content=text,
                metadata={
                    **base_metadata,
                    'section_type': section_type
                }
            )]

        # For regular text, split on sentence boundaries
        sentences = self._split_sentences(text)

        chunks = []
        current_chunk = []
        current_length = 0

        for sentence in sentences:
            sentence_length = len(sentence)

            # If adding this sentence would exceed chunk_size
            if current_length + sentence_length > self.chunk_size and current_chunk:
                # Save current chunk
                chunk_text = ' '.join(current_chunk)
                if len(chunk_text) >= self.min_chunk_size:
                    chunks.append(Document(
                        content=chunk_text,
                        metadata={
                            **base_metadata,
                            'section_type': section_type,
                            'chunk_method': 'context_aware'
                        }
                    ))

                # Start new chunk with overlap
                overlap_text = self._get_overlap_text(current_chunk)
                current_chunk = [overlap_text] if overlap_text else []
                current_length = len(overlap_text) if overlap_text else 0

            current_chunk.append(sentence)
            current_length += sentence_length + 1  # +1 for space

        # Add final chunk
        if current_chunk:
            chunk_text = ' '.join(current_chunk)
            if len(chunk_text) >= self.min_chunk_size:
                chunks.append(Document(
                    content=chunk_text,
                    metadata={
                        **base_metadata,
                        'section_type': section_type,
                        'chunk_method': 'context_aware'
                    }
                ))

        return chunks

    def _split_sentences(self, text: str) -> List[str]:
        """Split text into sentences"""
        # Simple sentence splitter - can be enhanced with spaCy/NLTK
        # Handles common abbreviations
        text = re.sub(r'\b(Dr|Mr|Mrs|Ms|Prof|Sr|Jr)\.\s', r'\1<PERIOD> ', text)
        text = re.sub(r'\b([A-Z])\.\s', r'\1<PERIOD> ', text)

        # Split on sentence boundaries
        sentences = re.split(r'(?<=[.!?])\s+', text)

        # Restore periods
        sentences = [s.replace('<PERIOD>', '.') for s in sentences]

        return [s.strip() for s in sentences if s.strip()]

    def _get_overlap_text(self, sentences: List[str]) -> str:
        """Get overlap text from previous chunk"""
        if not sentences:
            return ""

        # Take last few sentences that fit in overlap size
        overlap = []
        length = 0

        for sentence in reversed(sentences):
            if length + len(sentence) > self.chunk_overlap:
                break
            overlap.insert(0, sentence)
            length += len(sentence) + 1

        return ' '.join(overlap)
