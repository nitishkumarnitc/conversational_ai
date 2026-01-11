"""
Query Enhancement for Improved Retrieval

This module implements query enhancement techniques:
1. Query Expansion: Generate additional relevant terms
2. HyDE (Hypothetical Document Embeddings): Generate hypothetical answers
3. Multi-Query: Generate multiple perspectives of the same question

Research basis:
- "HyDE significantly outperforms existing dense retrieval methods"
  (Gao et al., 2022)
- Query expansion improves recall by 15-25% on average
- Multi-query generation helps with ambiguous questions
"""

from typing import List, Dict, Optional
from loguru import logger
import time


class QueryEnhancer:
    """
    Enhance queries for better retrieval using LLM-based techniques.

    Supports:
    1. Query Expansion: Add synonyms and related terms
    2. HyDE: Generate hypothetical document, embed it for search
    3. Multi-Query: Generate multiple query variations

    Args:
        llm_client: LLM client for query generation
        embedding_service: Embedding service for HyDE
    """

    def __init__(self, llm_client, embedding_service):
        """Initialize query enhancer"""
        self.llm = llm_client
        self.embeddings = embedding_service
        logger.info("Query enhancer initialized")

    def expand_query(self, query: str, num_expansions: int = 3) -> List[str]:
        """
        Expand query with synonyms and related terms.

        Args:
            query: Original query
            num_expansions: Number of expansion terms to generate

        Returns:
            List of expansion terms
        """
        logger.info(f"Expanding query: '{query}'")

        prompt = f"""Generate {num_expansions} alternative search terms or synonyms for this query.
Focus on technical terms, related concepts, and different phrasings.

Query: {query}

Return only the terms, one per line, without numbering or explanation."""

        try:
            response = self.llm.generate(
                prompt=prompt,
                max_tokens=150,
                temperature=0.7  # Higher for diversity
            )

            expansions = [
                term.strip()
                for term in response.strip().split('\n')
                if term.strip() and len(term.strip()) > 2
            ][:num_expansions]

            logger.info(f"Generated {len(expansions)} query expansions")
            return expansions

        except Exception as e:
            logger.error(f"Query expansion failed: {e}")
            return []

    def generate_hypothetical_document(
        self,
        query: str,
        doc_length: int = 200
    ) -> str:
        """
        Generate hypothetical document for HyDE.

        HyDE works by:
        1. Generate what the answer WOULD look like
        2. Embed the hypothetical answer
        3. Search for documents similar to that answer
        4. This often works better than embedding the question

        Args:
            query: User query
            doc_length: Target length in words

        Returns:
            Hypothetical document text
        """
        logger.info(f"Generating hypothetical document for: '{query}'")
        start_time = time.time()

        prompt = f"""Write a concise, factual passage (around {doc_length} words) that would answer this question.
Write as if you're an expert explaining the concept clearly and accurately.

Question: {query}

Hypothetical Answer:"""

        try:
            response = self.llm.generate(
                prompt=prompt,
                max_tokens=int(doc_length * 1.5),  # Words to tokens approximation
                temperature=0.5  # Balanced for quality
            )

            hypothetical_doc = response.strip()
            gen_time = time.time() - start_time

            logger.info(
                f"Generated hypothetical document ({len(hypothetical_doc.split())} words) "
                f"in {gen_time:.2f}s"
            )

            return hypothetical_doc

        except Exception as e:
            logger.error(f"HyDE generation failed: {e}")
            return query  # Fallback to original query

    def generate_multi_query(
        self,
        query: str,
        num_queries: int = 3
    ) -> List[str]:
        """
        Generate multiple query variations for broader coverage.

        Useful for:
        - Ambiguous questions
        - Complex multi-part questions
        - Questions that could be interpreted multiple ways

        Args:
            query: Original query
            num_queries: Number of variations to generate

        Returns:
            List of query variations (includes original)
        """
        logger.info(f"Generating {num_queries} query variations")

        prompt = f"""Generate {num_queries} different ways to ask this question.
Each variation should emphasize a different aspect or perspective.
Make them diverse but semantically related.

Original Question: {query}

Variations (one per line):"""

        try:
            response = self.llm.generate(
                prompt=prompt,
                max_tokens=300,
                temperature=0.8  # High diversity
            )

            variations = [
                q.strip().lstrip('123456789.- ')
                for q in response.strip().split('\n')
                if q.strip() and len(q.strip()) > 10
            ][:num_queries]

            # Always include original query
            if query not in variations:
                variations = [query] + variations[:num_queries-1]

            logger.info(f"Generated {len(variations)} query variations")
            return variations

        except Exception as e:
            logger.error(f"Multi-query generation failed: {e}")
            return [query]

    def enhance_for_retrieval(
        self,
        query: str,
        strategy: str = "hyde",
        **kwargs
    ) -> Dict:
        """
        Enhance query using specified strategy.

        Args:
            query: Original query
            strategy: Enhancement strategy ('hyde', 'expansion', 'multi_query')
            **kwargs: Strategy-specific parameters

        Returns:
            Dict with enhanced query and metadata
        """
        start_time = time.time()

        if strategy == "hyde":
            # HyDE: Generate and embed hypothetical document
            hypothetical_doc = self.generate_hypothetical_document(
                query,
                doc_length=kwargs.get('doc_length', 200)
            )

            result = {
                'original_query': query,
                'enhanced_query': hypothetical_doc,
                'strategy': 'hyde',
                'embedding_target': hypothetical_doc,  # Embed this instead of query
            }

        elif strategy == "expansion":
            # Query Expansion: Add related terms
            expansions = self.expand_query(
                query,
                num_expansions=kwargs.get('num_expansions', 3)
            )

            # Combine original query with expansions
            enhanced = f"{query} {' '.join(expansions)}"

            result = {
                'original_query': query,
                'enhanced_query': enhanced,
                'expansions': expansions,
                'strategy': 'expansion',
                'embedding_target': enhanced,
            }

        elif strategy == "multi_query":
            # Multi-Query: Generate variations
            variations = self.generate_multi_query(
                query,
                num_queries=kwargs.get('num_queries', 3)
            )

            result = {
                'original_query': query,
                'query_variations': variations,
                'strategy': 'multi_query',
                'embedding_targets': variations,  # Embed all variations
            }

        else:
            # No enhancement
            logger.warning(f"Unknown strategy '{strategy}', using original query")
            result = {
                'original_query': query,
                'enhanced_query': query,
                'strategy': 'none',
                'embedding_target': query,
            }

        enhancement_time = time.time() - start_time
        result['enhancement_time'] = enhancement_time

        logger.info(
            f"Query enhancement complete using '{strategy}' "
            f"in {enhancement_time:.2f}s"
        )

        return result

    def get_stats(self) -> Dict:
        """Get statistics about query enhancement"""
        return {
            'strategies': ['hyde', 'expansion', 'multi_query'],
            'llm_model': self.llm.model_name if hasattr(self.llm, 'model_name') else 'unknown',
        }


class AdaptiveQueryEnhancer(QueryEnhancer):
    """
    Adaptive query enhancer that selects strategy based on query type.

    Automatically chooses:
    - HyDE: For factual, definition-style questions
    - Expansion: For short queries or keyword searches
    - Multi-query: For ambiguous or multi-part questions
    - None: For well-formed, specific questions
    """

    def __init__(self, llm_client, embedding_service):
        """Initialize adaptive enhancer"""
        super().__init__(llm_client, embedding_service)
        logger.info("Adaptive query enhancer initialized")

    def _classify_query(self, query: str) -> str:
        """
        Classify query type to select best enhancement strategy.

        Args:
            query: User query

        Returns:
            Strategy name: 'hyde', 'expansion', 'multi_query', or 'none'
        """
        query_lower = query.lower().strip()
        word_count = len(query.split())

        # HyDE for definition/explanation questions
        if any(query_lower.startswith(q) for q in [
            'what is', 'what are', 'define', 'explain', 'describe'
        ]):
            return 'hyde'

        # Expansion for short queries (likely keywords)
        if word_count <= 3:
            return 'expansion'

        # Multi-query for complex/ambiguous questions
        if ' or ' in query_lower or ' and ' in query_lower or word_count > 15:
            return 'multi_query'

        # No enhancement for well-formed specific questions
        return 'none'

    def enhance_adaptive(self, query: str, **kwargs) -> Dict:
        """
        Automatically select and apply best enhancement strategy.

        Args:
            query: User query
            **kwargs: Override parameters

        Returns:
            Enhancement result dict
        """
        # Auto-select strategy unless overridden
        strategy = kwargs.pop('strategy', self._classify_query(query))

        logger.info(f"Adaptive enhancer selected strategy: {strategy}")

        return self.enhance_for_retrieval(query, strategy=strategy, **kwargs)
