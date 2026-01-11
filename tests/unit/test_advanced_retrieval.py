"""
Unit tests for advanced retrieval features:
- Hybrid Search (BM25 + semantic with RRF fusion)
- Cross-Encoder Re-ranking
- Query Enhancement (HyDE, expansion, multi-query)
- Context Management (token counting, budget allocation)
"""
import pytest
from unittest.mock import Mock, MagicMock, patch
from src.retrieval.hybrid_search import HybridRetriever, SearchResult
from src.retrieval.reranker import CrossEncoderReranker
from src.retrieval.query_enhancer import QueryEnhancer, AdaptiveQueryEnhancer
from src.rag.context_manager import ContextManager, TokenBudget


class TestHybridRetriever:
    """Test hybrid search combining BM25 and semantic search"""

    @pytest.fixture
    def mock_components(self):
        """Create mock embedding service and vector store"""
        embedding_service = Mock()
        embedding_service.embed_text.return_value = [0.1] * 384

        vector_store = Mock()
        vector_store.search.return_value = [
            {
                'document': 'Semantic result 1',
                'metadata': {'filename': 'test.pdf', 'chunk_id': 1},
                'similarity_score': 0.9
            },
            {
                'document': 'Semantic result 2',
                'metadata': {'filename': 'test.pdf', 'chunk_id': 2},
                'similarity_score': 0.8
            }
        ]
        vector_store.get_all_documents.return_value = [
            {'document': 'Semantic result 1', 'metadata': {'filename': 'test.pdf', 'chunk_id': 1}},
            {'document': 'Semantic result 2', 'metadata': {'filename': 'test.pdf', 'chunk_id': 2}},
            {'document': 'BM25 keyword match', 'metadata': {'filename': 'test2.pdf', 'chunk_id': 1}}
        ]

        return embedding_service, vector_store

    def test_hybrid_retriever_initialization(self, mock_components):
        """Test hybrid retriever initializes correctly"""
        embedding_service, vector_store = mock_components

        retriever = HybridRetriever(
            embedding_service=embedding_service,
            vector_store=vector_store,
            bm25_weight=0.3,
            semantic_weight=0.7
        )

        assert retriever.bm25_weight == 0.3
        assert retriever.semantic_weight == 0.7
        assert retriever.embedding_service == embedding_service
        assert retriever.vector_store == vector_store

    def test_hybrid_search_combines_results(self, mock_components):
        """Test hybrid search combines BM25 and semantic results"""
        embedding_service, vector_store = mock_components

        retriever = HybridRetriever(
            embedding_service=embedding_service,
            vector_store=vector_store
        )

        results = retriever.search(query="test query", top_k=5)

        # Should return SearchResult objects
        assert len(results) > 0
        assert all(isinstance(r, SearchResult) for r in results)

        # Should have called both search methods
        embedding_service.embed_text.assert_called_once()
        vector_store.search.assert_called_once()


class TestCrossEncoderReranker:
    """Test cross-encoder re-ranking"""

    @pytest.fixture
    def mock_documents(self):
        """Create mock documents for re-ranking"""
        return [
            {'document': 'Relevant document about AI', 'metadata': {}, 'similarity_score': 0.7},
            {'document': 'Less relevant document', 'metadata': {}, 'similarity_score': 0.8},
            {'document': 'Very relevant AI document', 'metadata': {}, 'similarity_score': 0.6}
        ]

    @patch('src.retrieval.reranker.CrossEncoder')
    def test_reranker_initialization(self, mock_cross_encoder):
        """Test re-ranker initializes with correct model"""
        mock_model = Mock()
        mock_cross_encoder.return_value = mock_model

        reranker = CrossEncoderReranker()

        assert reranker.model == mock_model
        mock_cross_encoder.assert_called_once()

    @patch('src.retrieval.reranker.CrossEncoder')
    def test_reranker_reorders_by_relevance(self, mock_cross_encoder, mock_documents):
        """Test re-ranker reorders documents by cross-encoder scores"""
        # Mock cross-encoder to return scores
        mock_model = Mock()
        mock_model.predict.return_value = [0.9, 0.3, 0.95]  # Higher scores for more relevant
        mock_cross_encoder.return_value = mock_model

        reranker = CrossEncoderReranker()
        reranked = reranker.rerank(
            query="AI",
            documents=mock_documents,
            top_k=2
        )

        # Should return top 2 documents
        assert len(reranked) == 2

        # Should be ordered by cross-encoder score (descending)
        # Document 3 (score 0.95) should be first, Document 1 (score 0.9) second
        assert 'Very relevant' in reranked[0]['document']


class TestQueryEnhancer:
    """Test query enhancement strategies"""

    @pytest.fixture
    def mock_llm(self):
        """Create mock LLM client"""
        llm = Mock()
        llm.generate.return_value = "Enhanced query with additional context"
        return llm

    def test_query_enhancer_initialization(self, mock_llm):
        """Test query enhancer initializes correctly"""
        enhancer = QueryEnhancer(llm_client=mock_llm)
        assert enhancer.llm == mock_llm

    def test_hypothetical_document_generation(self, mock_llm):
        """Test HyDE generates hypothetical documents"""
        enhancer = QueryEnhancer(llm_client=mock_llm)

        hypo_doc = enhancer.generate_hypothetical_document(
            query="What is attention mechanism?"
        )

        assert hypo_doc == "Enhanced query with additional context"
        mock_llm.generate.assert_called_once()

    def test_query_expansion(self, mock_llm):
        """Test query expansion adds related terms"""
        mock_llm.generate.return_value = "neural network\ndeep learning\nartificial intelligence"

        enhancer = QueryEnhancer(llm_client=mock_llm)
        expanded = enhancer.expand_query(query="AI")

        # Should contain original query plus expansions
        assert "AI" in expanded
        assert len(expanded) > len("AI")

    def test_adaptive_enhancer_selects_strategy(self, mock_llm):
        """Test adaptive enhancer chooses appropriate strategy"""
        enhancer = AdaptiveQueryEnhancer(llm_client=mock_llm)

        # Short query should trigger expansion
        result = enhancer.enhance_for_retrieval("AI")
        assert result is not None

        # Definition query should trigger HyDE
        result = enhancer.enhance_for_retrieval("What is transformer?")
        assert result is not None


class TestContextManager:
    """Test context window management and token counting"""

    def test_context_manager_initialization(self):
        """Test context manager initializes with model settings"""
        manager = ContextManager(
            model_name="gpt-4o-mini",
            generation_tokens=2000
        )

        assert manager.model_name == "gpt-4o-mini"
        assert manager.generation_tokens == 2000
        assert manager.max_tokens == 128000  # GPT-4o-mini limit

    def test_token_counting(self):
        """Test token counting works correctly"""
        manager = ContextManager(model_name="gpt-4o-mini")

        text = "Hello world, this is a test."
        token_count = manager.count_tokens(text)

        # Should return positive integer
        assert isinstance(token_count, int)
        assert token_count > 0

    def test_budget_calculation(self):
        """Test budget allocation calculation"""
        manager = ContextManager(
            model_name="gpt-4o-mini",
            generation_tokens=2000
        )

        budget = manager.calculate_budget(
            system_prompt="You are a helpful assistant.",
            user_query="What is AI?"
        )

        # Should return TokenBudget with allocated budgets
        assert isinstance(budget, TokenBudget)
        assert budget.context_budget > 0
        assert budget.generation_budget == 2000
        assert budget.total_budget == manager.max_tokens - 2000

    def test_document_truncation_by_relevance(self):
        """Test intelligent document truncation prioritizes by relevance"""
        manager = ContextManager(model_name="gpt-4o-mini")

        documents = [
            {
                'document': 'High relevance document' * 100,
                'metadata': {},
                'similarity_score': 0.9
            },
            {
                'document': 'Low relevance document' * 100,
                'metadata': {},
                'similarity_score': 0.5
            },
            {
                'document': 'Medium relevance document' * 100,
                'metadata': {},
                'similarity_score': 0.7
            }
        ]

        truncated = manager.truncate_documents(
            documents=documents,
            max_tokens=100  # Force truncation
        )

        # Should include high relevance docs first
        assert len(truncated) > 0
        # Highest score should be included
        assert truncated[0]['similarity_score'] == 0.9

    def test_context_building_respects_budget(self):
        """Test context building stays within token budget"""
        manager = ContextManager(
            model_name="gpt-4o-mini",
            generation_tokens=2000
        )

        documents = [
            {
                'document': 'Document content ' * 1000,
                'metadata': {'filename': 'test.pdf', 'chunk_id': i},
                'similarity_score': 0.8
            }
            for i in range(10)
        ]

        context = manager.build_context(
            documents=documents,
            system_prompt="You are helpful.",
            user_query="Test query"
        )

        # Context should be a string
        assert isinstance(context, str)

        # Should not exceed token budget
        context_tokens = manager.count_tokens(context)
        budget = manager.calculate_budget(
            system_prompt="You are helpful.",
            user_query="Test query"
        )
        assert context_tokens <= budget.context_budget


# Integration test
class TestAdvancedRetrievalIntegration:
    """Integration tests for advanced retrieval pipeline"""

    @pytest.mark.integration
    def test_full_retrieval_pipeline(self):
        """Test complete retrieval pipeline with all features"""
        # This would require actual components, skip in unit tests
        pytest.skip("Integration test - requires actual components")
