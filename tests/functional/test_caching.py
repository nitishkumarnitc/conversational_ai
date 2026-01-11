#!/usr/bin/env python3
"""
Test caching functionality with proper environment variable configuration
"""
import sys
import os
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

import requests
import time
import json
from tests.config import API_URL, CACHE_ENABLED, EXPECTED_MIN_SPEEDUP

def test_query_with_timing(question, label):
    """Run a query and measure timing"""
    print(f"\n{'='*80}")
    print(f"{label}")
    print(f"{'='*80}")
    print(f"Question: {question}")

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
            print(f"✓ Response received in {latency:.3f}s")
            print(f"  Confidence: {data['confidence']}")
            print(f"  Sources: {data['num_sources']}")
            print(f"  Cached: {data.get('cached', False)}")
            return latency, True
        else:
            print(f"✗ Error: {response.status_code}")
            return latency, False
    except Exception as e:
        latency = time.time() - start_time
        print(f"❌ Test failed with error: {e}")
        return latency, False

def check_cache_stats():
    """Check current cache statistics"""
    try:
        response = requests.get(f"{API_URL}/cache/stats")
        if response.status_code == 200:
            data = response.json()
            print(f"\nCache Status:")
            print(f"  Enabled: {data['enabled']}")
            print(f"  Entries: {data['entries']}")
            return data
        return None
    except Exception as e:
        print(f"❌ Cache stats check failed: {e}")
        return None

def main():
    """Test caching with repeated queries"""
    print("╔══════════════════════════════════════════════════════════════════════════════╗")
    print("║                         CACHING TEST                                         ║")
    print("╚══════════════════════════════════════════════════════════════════════════════╝")

    print(f"\nConfiguration:")
    print(f"  API URL: {API_URL}")
    print(f"  Cache Enabled: {CACHE_ENABLED}")
    print(f"  Expected Min Speedup: {EXPECTED_MIN_SPEEDUP}x")

    # Initial cache stats
    print(f"\n{'='*80}")
    print("INITIAL CACHE STATUS")
    print(f"{'='*80}")
    cache_stats = check_cache_stats()

    # Test 1: First query (should miss cache)
    time1, success1 = test_query_with_timing(
        "What is the attention mechanism?",
        "TEST 1: First Query (should miss cache)"
    )

    # Test 2: Exact same query (should hit cache)
    time2, success2 = test_query_with_timing(
        "What is the attention mechanism?",
        "TEST 2: Exact Same Query (should hit cache if enabled)"
    )

    # Test 3: Similar query (should hit semantic cache)
    time3, success3 = test_query_with_timing(
        "What is attention mechanism in transformers?",
        "TEST 3: Similar Query (should hit semantic cache if enabled)"
    )

    # Final cache stats
    print(f"\n{'='*80}")
    print("FINAL CACHE STATUS")
    print(f"{'='*80}")
    final_cache_stats = check_cache_stats()

    # Analysis
    print(f"\n{'='*80}")
    print("ANALYSIS")
    print(f"{'='*80}")

    if cache_stats and cache_stats.get('enabled'):
        print(f"✓ Cache is enabled with {final_cache_stats.get('entries', 0)} entries")
    else:
        print(f"⚠️  Cache is DISABLED")

    if time1 and time2 and success1 and success2:
        speedup = time1 / time2 if time2 > 0 else 0
        if speedup >= EXPECTED_MIN_SPEEDUP:
            print(f"✓ Cache is working! Query 2 was {speedup:.1f}x faster")
        else:
            print(f"⚠️  Cache speedup ({speedup:.1f}x) is below expected ({EXPECTED_MIN_SPEEDUP}x)")

        print(f"\nCurrent behavior:")
        print(f"  - Query 1 (first): {time1:.3f}s")
        print(f"  - Query 2 (same):  {time2:.3f}s")
        if time3:
            print(f"  - Query 3 (similar): {time3:.3f}s")

    print(f"\n{'='*80}")
    print("EXPECTED CACHE PERFORMANCE:")
    print(f"{'='*80}")
    print("- Cache Hit:  ~0.1s (instant, no LLM call)")
    print("- Cache Miss: ~5-10s (full RAG pipeline)")
    print("- Speedup:    50-100x faster with cache hit")
    print("- Hit Rate:   Typically 40-60% for production workloads")
    print("\nCache benefits:")
    print("- Reduced latency for repeated/similar queries")
    print("- Lower API costs (no LLM calls for cache hits)")
    print("- Better user experience with instant responses")
    print("- Reduced load on LLM provider")

if __name__ == "__main__":
    main()
