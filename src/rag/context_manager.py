"""
Context Window Management for RAG Pipeline

This module manages context assembly and token budget allocation to prevent
context overflow and optimize LLM performance.

Key Features:
1. Token counting for assembled context
2. Intelligent truncation by relevance score
3. Dynamic top-k based on available budget
4. Context compression for redundant information
5. Token budget allocation (prompt vs. generation)

Research basis:
- "Optimal context length varies by model and task" (Brown et al., 2020)
- "Prioritizing by relevance score improves quality" (Lewis et al., 2020)
- Typical allocation: 70% context, 30% generation budget
"""

from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
import tiktoken
from loguru import logger
import numpy as np


@dataclass
class TokenBudget:
    """Token budget allocation"""
    total: int
    prompt_budget: int
    generation_budget: int
    system_prompt_tokens: int
    context_budget: int
    safety_margin: int = 100  # Reserve tokens for safety


class ContextManager:
    """
    Manage context window and token budgets for RAG pipeline.

    Ensures that:
    - Total tokens don't exceed model limit
    - Context is prioritized by relevance
    - Token budget is allocated efficiently
    - Truncation is intelligent, not arbitrary

    Args:
        model_name: Model name for token counting (e.g., 'gpt-4o-mini')
        max_tokens: Maximum context window (default: 128000 for gpt-4o)
        generation_tokens: Tokens reserved for generation (default: 2048)
        context_allocation: Percentage of prompt budget for context (default: 0.7)
    """

    # Model context window limits
    MODEL_LIMITS = {
        'gpt-4o': 128000,
        'gpt-4o-mini': 128000,
        'gpt-4-turbo': 128000,
        'gpt-3.5-turbo': 16385,
        'claude-3-5-sonnet-20241022': 200000,
        'claude-3-opus-20240229': 200000,
        'claude-3-haiku-20240307': 200000,
    }

    def __init__(
        self,
        model_name: str = 'gpt-4o-mini',
        max_tokens: Optional[int] = None,
        generation_tokens: int = 2048,
        context_allocation: float = 0.7,
    ):
        """Initialize context manager"""
        self.model_name = model_name
        self.max_tokens = max_tokens or self._get_model_limit(model_name)
        self.generation_tokens = generation_tokens
        self.context_allocation = context_allocation

        # Initialize tokenizer
        try:
            # Try to get exact encoding for model
            self.encoding = tiktoken.encoding_for_model(model_name)
        except KeyError:
            # Fallback to cl100k_base (used by GPT-4, GPT-3.5-turbo)
            logger.warning(f"No encoding for {model_name}, using cl100k_base")
            self.encoding = tiktoken.get_encoding("cl100k_base")

        logger.info(
            f"Context manager initialized: "
            f"model={model_name}, max_tokens={self.max_tokens}, "
            f"generation={generation_tokens}"
        )

    def _get_model_limit(self, model_name: str) -> int:
        """Get context window limit for model"""
        # Check exact match
        if model_name in self.MODEL_LIMITS:
            return self.MODEL_LIMITS[model_name]

        # Check partial match (e.g., 'gpt-4o-mini-2024-07-18' matches 'gpt-4o-mini')
        for model_prefix, limit in self.MODEL_LIMITS.items():
            if model_name.startswith(model_prefix):
                return limit

        # Default fallback
        logger.warning(f"Unknown model {model_name}, using 128k default")
        return 128000

    def count_tokens(self, text: str) -> int:
        """
        Count tokens in text.

        Args:
            text: Text to count tokens for

        Returns:
            Number of tokens
        """
        if not text:
            return 0
        return len(self.encoding.encode(text))

    def calculate_budget(
        self,
        system_prompt: str,
        user_query: str,
    ) -> TokenBudget:
        """
        Calculate token budget allocation.

        Args:
            system_prompt: System prompt text
            user_query: User query text

        Returns:
            TokenBudget with allocations
        """
        # Count fixed tokens
        system_tokens = self.count_tokens(system_prompt)
        query_tokens = self.count_tokens(user_query)

        # Total budget for prompt (excluding generation)
        prompt_budget = self.max_tokens - self.generation_tokens

        # Budget available for context
        fixed_tokens = system_tokens + query_tokens + 100  # 100 for safety margin
        context_budget = int((prompt_budget - fixed_tokens) * self.context_allocation)

        budget = TokenBudget(
            total=self.max_tokens,
            prompt_budget=prompt_budget,
            generation_budget=self.generation_tokens,
            system_prompt_tokens=system_tokens,
            context_budget=max(0, context_budget),
            safety_margin=100
        )

        logger.debug(
            f"Token budget: total={budget.total}, "
            f"context={budget.context_budget}, "
            f"generation={budget.generation_budget}"
        )

        return budget

    def truncate_documents(
        self,
        documents: List[Dict],
        budget: TokenBudget,
        prioritize_by: str = 'similarity'
    ) -> Tuple[List[Dict], Dict]:
        """
        Intelligently truncate documents to fit token budget.

        Strategy:
        1. Sort by priority metric (similarity/rerank score)
        2. Add documents until budget exhausted
        3. Optionally compress last document to fit exactly

        Args:
            documents: List of retrieved documents
            budget: Token budget from calculate_budget()
            prioritize_by: Field to prioritize by ('similarity', 'rerank_score')

        Returns:
            Tuple of (truncated_documents, stats_dict)
        """
        if not documents:
            return [], {'truncated': 0, 'kept': 0, 'total_tokens': 0}

        # Sort by priority (highest first)
        priority_key = prioritize_by if prioritize_by in documents[0] else 'similarity'
        sorted_docs = sorted(
            documents,
            key=lambda x: x.get(priority_key, 0),
            reverse=True
        )

        kept_docs = []
        total_tokens = 0

        for doc in sorted_docs:
            doc_tokens = self.count_tokens(doc['document'])

            if total_tokens + doc_tokens <= budget.context_budget:
                # Document fits completely
                kept_docs.append(doc)
                total_tokens += doc_tokens
            else:
                # Budget exhausted
                remaining = budget.context_budget - total_tokens

                if remaining > 100:  # Only add if we can fit meaningful content
                    # Truncate this document to fit exactly
                    truncated_doc = self._truncate_document(
                        doc['document'],
                        remaining
                    )
                    kept_docs.append({
                        **doc,
                        'document': truncated_doc,
                        'truncated': True
                    })
                    total_tokens += self.count_tokens(truncated_doc)

                break  # Stop adding documents

        stats = {
            'original_count': len(documents),
            'kept_count': len(kept_docs),
            'truncated_count': len(documents) - len(kept_docs),
            'total_tokens': total_tokens,
            'budget_used': (total_tokens / budget.context_budget * 100) if budget.context_budget > 0 else 0,
            'avg_tokens_per_doc': total_tokens / len(kept_docs) if kept_docs else 0,
        }

        logger.info(
            f"Truncated {stats['truncated_count']}/{stats['original_count']} documents, "
            f"kept {stats['kept_count']} ({stats['budget_used']:.1f}% budget used)"
        )

        return kept_docs, stats

    def _truncate_document(self, text: str, max_tokens: int) -> str:
        """
        Truncate document to fit token budget.

        Uses sentence-aware truncation to avoid cutting mid-sentence.

        Args:
            text: Document text
            max_tokens: Maximum tokens allowed

        Returns:
            Truncated text
        """
        # Encode to tokens
        tokens = self.encoding.encode(text)

        if len(tokens) <= max_tokens:
            return text

        # Truncate to max_tokens
        truncated_tokens = tokens[:max_tokens]

        # Decode back to text
        truncated_text = self.encoding.decode(truncated_tokens)

        # Try to end at a sentence boundary
        last_period = truncated_text.rfind('.')
        last_newline = truncated_text.rfind('\n')
        cutoff = max(last_period, last_newline)

        if cutoff > len(truncated_text) * 0.8:  # Only if we don't lose too much
            truncated_text = truncated_text[:cutoff + 1]

        return truncated_text + "..."

    def build_context(
        self,
        documents: List[Dict],
        system_prompt: str,
        user_query: str,
        include_metadata: bool = True,
    ) -> Tuple[str, Dict]:
        """
        Build context from documents with automatic budget management.

        Args:
            documents: Retrieved documents
            system_prompt: System prompt
            user_query: User query
            include_metadata: Include source/chunk metadata

        Returns:
            Tuple of (context_string, stats_dict)
        """
        # Calculate token budget
        budget = self.calculate_budget(system_prompt, user_query)

        # Truncate documents to fit budget
        kept_docs, truncation_stats = self.truncate_documents(documents, budget)

        # Build context string
        context_parts = []
        for idx, doc in enumerate(kept_docs, 1):
            if include_metadata:
                metadata = doc.get('metadata', {})
                source = metadata.get('source', 'unknown')
                chunk_id = metadata.get('chunk_id', 'N/A')
                similarity = doc.get('similarity', 0.0)

                context_parts.append(
                    f"[Source {idx}: {source}, Chunk {chunk_id}, "
                    f"Relevance: {similarity:.2f}]\n"
                    f"{doc['document']}\n"
                )
            else:
                context_parts.append(f"{doc['document']}\n")

        context = "\n".join(context_parts)

        # Verify final token count
        final_tokens = self.count_tokens(context)

        stats = {
            **truncation_stats,
            'final_context_tokens': final_tokens,
            'budget': {
                'total': budget.total,
                'context_budget': budget.context_budget,
                'generation_budget': budget.generation_budget,
            },
            'budget_utilization': (final_tokens / budget.context_budget * 100) if budget.context_budget > 0 else 0
        }

        logger.info(f"Built context: {final_tokens} tokens ({stats['budget_utilization']:.1f}% of budget)")

        return context, stats

    def compress_context(
        self,
        documents: List[Dict],
        compression_ratio: float = 0.7
    ) -> List[Dict]:
        """
        Compress redundant information in documents.

        Simple approach:
        - Remove duplicate sentences
        - Deduplicate overlapping chunks

        Args:
            documents: Documents to compress
            compression_ratio: Target compression (0.7 = keep 70%)

        Returns:
            Compressed documents
        """
        # For now, simple deduplication by content hash
        seen_sentences = set()
        compressed_docs = []

        for doc in documents:
            sentences = doc['document'].split('. ')
            unique_sentences = []

            for sentence in sentences:
                sentence_hash = hash(sentence.strip().lower())
                if sentence_hash not in seen_sentences:
                    unique_sentences.append(sentence)
                    seen_sentences.add(sentence_hash)

            if unique_sentences:
                compressed_docs.append({
                    **doc,
                    'document': '. '.join(unique_sentences),
                    'compressed': True
                })

        logger.info(f"Compressed {len(documents)} → {len(compressed_docs)} documents")
        return compressed_docs

    def get_stats(self) -> Dict:
        """Get context manager statistics"""
        return {
            'model': self.model_name,
            'max_tokens': self.max_tokens,
            'generation_budget': self.generation_tokens,
            'context_allocation': self.context_allocation,
        }
