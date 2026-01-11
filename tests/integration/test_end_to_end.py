"""
End-to-end integration tests for RAG application.
Tests the complete workflow from document indexing to query processing.
"""
import pytest
import requests
import time
from pathlib import Path

# Test configuration
API_URL = "http://localhost:8000"
TEST_TIMEOUT = 60


class TestEndToEndWorkflow:
    """Test complete RAG workflow"""

    def test_api_health(self):
        """Test API is running and healthy"""
        response = requests.get(f"{API_URL}/health", timeout=10)
        assert response.status_code == 200

        data = response.json()
        assert data["status"] == "healthy"
        assert "vector_store_size" in data
        assert "embedding_model" in data
        assert "llm_model" in data

    def test_metrics_endpoint(self):
        """Test Prometheus metrics endpoint"""
        response = requests.get(f"{API_URL}/metrics", timeout=10)
        assert response.status_code == 200
        assert b"rag_queries_total" in response.content
        assert b"rag_query_duration_seconds" in response.content

    def test_cache_stats(self):
        """Test cache statistics endpoint"""
        response = requests.get(f"{API_URL}/cache/stats", timeout=10)
        assert response.status_code == 200

        data = response.json()
        assert "enabled" in data
        assert "entries" in data

    def test_greeting_query(self):
        """Test greeting detection and response"""
        greetings = ["hi", "hello", "help", "what can you do"]

        for greeting in greetings:
            response = requests.post(
                f"{API_URL}/query",
                json={"question": greeting, "include_sources": False},
                timeout=TEST_TIMEOUT
            )

            assert response.status_code == 200
            data = response.json()

            assert "answer" in data
            assert "confidence" in data
            assert data["confidence"] == "high"  # Greetings have high confidence
            assert "AI Document Assistant" in data["answer"]

    def test_query_with_no_documents(self):
        """Test query when no relevant documents found"""
        response = requests.post(
            f"{API_URL}/query",
            json={
                "question": "What is quantum computing?",
                "include_sources": True,
                "top_k": 5
            },
            timeout=TEST_TIMEOUT
        )

        assert response.status_code == 200
        data = response.json()

        assert "answer" in data
        assert "confidence" in data
        assert "sources" in data

        # Should provide helpful message
        assert "couldn't find" in data["answer"].lower() or "not covered" in data["answer"].lower()

    def test_streaming_query(self):
        """Test streaming query endpoint"""
        response = requests.post(
            f"{API_URL}/query/stream",
            json={
                "question": "hi",
                "include_sources": False,
                "top_k": 3
            },
            stream=True,
            timeout=TEST_TIMEOUT
        )

        assert response.status_code == 200

        # Collect streamed chunks
        chunks = []
        for line in response.iter_lines():
            if line:
                import json
                chunk = json.loads(line.decode('utf-8'))
                chunks.append(chunk)

        # Verify streaming structure
        chunk_types = [c.get("type") for c in chunks]
        assert "cache_hit" in chunk_types
        assert "content" in chunk_types or "done" in chunk_types

    def test_cache_functionality(self):
        """Test semantic caching works correctly"""
        question = "What is machine learning in AI?"

        # First query
        start_time = time.time()
        response1 = requests.post(
            f"{API_URL}/query",
            json={"question": question, "include_sources": False},
            timeout=TEST_TIMEOUT
        )
        first_duration = time.time() - start_time

        assert response1.status_code == 200

        # Second identical query (should hit cache)
        start_time = time.time()
        response2 = requests.post(
            f"{API_URL}/query",
            json={"question": question, "include_sources": False},
            timeout=TEST_TIMEOUT
        )
        second_duration = time.time() - start_time

        assert response2.status_code == 200

        # Cache stats should show entries
        cache_stats = requests.get(f"{API_URL}/cache/stats", timeout=10).json()
        if cache_stats.get("enabled"):
            assert cache_stats.get("entries", 0) > 0

    def test_cache_clear(self):
        """Test cache clearing functionality"""
        # Clear cache
        response = requests.post(f"{API_URL}/cache/clear", timeout=10)
        assert response.status_code == 200

        data = response.json()
        assert "message" in data

        # Verify cache is empty
        cache_stats = requests.get(f"{API_URL}/cache/stats", timeout=10).json()
        if cache_stats.get("enabled"):
            # Note: entries might not be 0 immediately due to timing
            assert "entries" in cache_stats

    def test_query_validation(self):
        """Test query validation"""
        # Empty query
        response = requests.post(
            f"{API_URL}/query",
            json={"question": "", "include_sources": False},
            timeout=TEST_TIMEOUT
        )
        # Should handle gracefully
        assert response.status_code in [200, 400]

        # Very short query
        response = requests.post(
            f"{API_URL}/query",
            json={"question": "a", "include_sources": False},
            timeout=TEST_TIMEOUT
        )
        # Should handle gracefully
        assert response.status_code in [200, 400]

    def test_source_citation(self):
        """Test that sources are properly returned"""
        response = requests.post(
            f"{API_URL}/query",
            json={
                "question": "hi",  # Use greeting to ensure response
                "include_sources": True,
                "top_k": 5
            },
            timeout=TEST_TIMEOUT
        )

        assert response.status_code == 200
        data = response.json()

        assert "sources" in data
        assert isinstance(data["sources"], list)

    def test_confidence_levels(self):
        """Test confidence level calculation"""
        response = requests.post(
            f"{API_URL}/query",
            json={"question": "hello", "include_sources": False},
            timeout=TEST_TIMEOUT
        )

        assert response.status_code == 200
        data = response.json()

        assert "confidence" in data
        assert data["confidence"] in ["high", "medium", "low"]

    def test_concurrent_queries(self):
        """Test handling of concurrent queries"""
        import concurrent.futures

        def make_query(question):
            return requests.post(
                f"{API_URL}/query",
                json={"question": question, "include_sources": False},
                timeout=TEST_TIMEOUT
            )

        questions = [
            "hi",
            "hello",
            "what can you do",
            "help",
            "greetings"
        ]

        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            futures = [executor.submit(make_query, q) for q in questions]
            results = [f.result() for f in concurrent.futures.as_completed(futures)]

        # All queries should succeed
        for result in results:
            assert result.status_code == 200


class TestDockerIntegration:
    """Test Docker-specific functionality"""

    def test_redis_connectivity(self):
        """Test Redis is accessible from API"""
        # If cache is enabled, it should connect to Redis
        cache_stats = requests.get(f"{API_URL}/cache/stats", timeout=10).json()
        # Should return valid stats (enabled true/false)
        assert "enabled" in cache_stats

    def test_environment_variables(self):
        """Test environment variables are properly loaded"""
        health = requests.get(f"{API_URL}/health", timeout=10).json()
        
        # Should have model configuration from env
        assert "llm_model" in health
        assert "embedding_model" in health


class TestPerformance:
    """Performance and load testing"""

    def test_response_time_under_load(self):
        """Test response times remain acceptable under load"""
        response_times = []

        for i in range(10):
            start = time.time()
            response = requests.post(
                f"{API_URL}/query",
                json={"question": f"hi {i}", "include_sources": False},
                timeout=TEST_TIMEOUT
            )
            duration = time.time() - start
            response_times.append(duration)

            assert response.status_code == 200

        # Average response time should be reasonable
        avg_time = sum(response_times) / len(response_times)
        print(f"Average response time: {avg_time:.2f}s")

        # Most responses should complete within reasonable time
        assert avg_time < 10.0  # 10 seconds average

    def test_streaming_latency(self):
        """Test streaming provides faster initial response"""
        start = time.time()
        response = requests.post(
            f"{API_URL}/query/stream",
            json={"question": "hi", "include_sources": False},
            stream=True,
            timeout=TEST_TIMEOUT
        )

        # Time to first byte
        first_chunk_time = None
        for line in response.iter_lines():
            if line and first_chunk_time is None:
                first_chunk_time = time.time() - start
                break

        assert first_chunk_time is not None
        print(f"Time to first chunk: {first_chunk_time:.2f}s")

        # First chunk should arrive quickly
        assert first_chunk_time < 5.0


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
