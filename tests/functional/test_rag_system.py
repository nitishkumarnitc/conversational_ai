#!/usr/bin/env python3
"""
Comprehensive test script for RAG system with proper environment configuration
"""
import sys
import os
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

import requests
import json
import time
from tests.config import API_URL, CACHE_ENABLED

def print_header(text):
    """Print a formatted header"""
    print("\n" + "=" * 80)
    print(f"  {text}")
    print("=" * 80 + "\n")

def test_health():
    """Test API health endpoint"""
    print_header("TEST 1: Health Check")

    try:
        response = requests.get(f"{API_URL}/health")
        data = response.json()

        print(f"Status: {data['status']}")
        print(f"Vector Store Size: {data['vector_store_size']} documents")
        print(f"Embedding Model: {data['embedding_model']}")
        print(f"LLM Model: {data['llm_model']}")

        return data['status'] == 'healthy'
    except Exception as e:
        print(f"❌ Health check failed: {e}")
        return False

def test_query(question, description):
    """Test a RAG query"""
    print_header(f"TEST: {description}")
    print(f"Question: {question}\n")

    start_time = time.time()

    try:
        response = requests.post(
            f"{API_URL}/query",
            json={"question": question},
            headers={"Content-Type": "application/json"}
        )

        latency = time.time() - start_time

        if response.status_code == 200:
            data = response.json()

            print(f"Answer:\n{data['answer']}\n")
            print(f"Confidence: {data['confidence']}")
            print(f"Sources: {data['num_sources']}")
            print(f"Latency: {latency:.2f}s")
            print(f"Cached: {data.get('cached', False)}\n")

            print("Source Details:")
            for i, source in enumerate(data['sources'], 1):
                print(f"  {i}. {source['filename']} (chunk {source['chunk_id']}) - "
                      f"similarity: {source['similarity_score']:.3f}")

            return True
        else:
            print(f"❌ Error: {response.status_code}")
            print(response.text)
            return False
    except Exception as e:
        print(f"❌ Query failed: {e}")
        return False

def test_metrics():
    """Test metrics endpoint"""
    print_header("TEST: Metrics Endpoint")

    try:
        response = requests.get(f"{API_URL}/metrics")

        if response.status_code == 200:
            # Parse Prometheus metrics
            metrics = response.text

            # Extract key metrics
            for line in metrics.split('\n'):
                if 'query_total' in line and not line.startswith('#'):
                    print(f"Total Queries: {line.split()[-1]}")
                elif 'cache_hit_total' in line and not line.startswith('#'):
                    print(f"Cache Hits: {line.split()[-1]}")
                elif 'query_latency' in line and not line.startswith('#'):
                    print(f"Query Latency Metric: {line.split()[-1]}")

            return True
        else:
            print(f"❌ Error: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Metrics check failed: {e}")
        return False

def test_cache_stats():
    """Test cache statistics endpoint"""
    print_header("TEST: Cache Statistics")

    try:
        response = requests.get(f"{API_URL}/cache/stats")

        if response.status_code == 200:
            data = response.json()
            print(f"Cache Enabled: {data['enabled']}")
            print(f"Cache Entries: {data['entries']}")
            print(f"Expected Cache Enabled: {CACHE_ENABLED}")

            if data['enabled'] != CACHE_ENABLED:
                print(f"⚠️  Warning: Cache enabled state doesn't match configuration!")

            return True
        else:
            print(f"❌ Error: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Cache stats check failed: {e}")
        return False

def main():
    """Run all tests"""
    print("╔══════════════════════════════════════════════════════════════════════════════╗")
    print("║                    COMPREHENSIVE RAG SYSTEM TEST                            ║")
    print("╚══════════════════════════════════════════════════════════════════════════════╝")

    print(f"\nConfiguration:")
    print(f"  API URL: {API_URL}")
    print(f"  Cache Enabled: {CACHE_ENABLED}")

    results = []

    # Test 1: Health
    results.append(("Health Check", test_health()))

    # Test 2: Cache Stats
    results.append(("Cache Stats", test_cache_stats()))

    # Test 3: Basic Query
    results.append(("Basic Query", test_query(
        "What is the attention mechanism?",
        "Basic Question about Attention"
    )))

    # Test 4: Technical Query
    results.append(("Technical Query", test_query(
        "How does BERT use transformers for language understanding?",
        "Technical Question about BERT"
    )))

    # Test 5: Comparison Query
    results.append(("Comparison Query", test_query(
        "What are the differences between GPT-3 and BERT?",
        "Comparison Question"
    )))

    # Test 6: Architecture Query
    results.append(("Architecture Query", test_query(
        "Explain the Vision Transformer architecture",
        "Architecture Question about ViT"
    )))

    # Test 7: Metrics
    results.append(("Metrics", test_metrics()))

    # Summary
    print_header("TEST SUMMARY")

    passed = sum(1 for _, result in results if result)
    total = len(results)

    print(f"Tests Passed: {passed}/{total}\n")

    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status}  {test_name}")

    if passed == total:
        print("\n✅ All tests completed successfully!")
    else:
        print(f"\n⚠️  {total - passed} test(s) failed")

    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
