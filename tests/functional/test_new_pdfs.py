#!/usr/bin/env python3
"""
Test script for querying new large PDFs with caching and proper environment configuration
"""
import sys
import os
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

import requests
import time
from tests.config import API_URL, CACHE_ENABLED, EXPECTED_MIN_SPEEDUP

def test_query(question, label):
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
            print(f"  Answer: {data['answer'][:200]}...")
            print(f"  Sources: {data['num_sources']}")
            print(f"  Cached: {data.get('cached', False)}")
            return latency
        else:
            print(f"❌ Error: {response.status_code} - {response.text}")
            return None
    except Exception as e:
        print(f"❌ Request failed: {e}")
        return None

def main():
    print("╔══════════════════════════════════════════════════════════════════════════════╗")
    print("║              TESTING NEW LARGE PDFs WITH CACHING                            ║")
    print("╚══════════════════════════════════════════════════════════════════════════════╝")

    print(f"\nConfiguration:")
    print(f"  API URL: {API_URL}")
    print(f"  Cache Enabled: {CACHE_ENABLED}")
    print(f"  Expected Min Speedup: {EXPECTED_MIN_SPEEDUP}x")

    # Check health
    try:
        health = requests.get(f"{API_URL}/health")
        if health.status_code == 200:
            data = health.json()
            print(f"\n✓ API is healthy")
            print(f"  Status: {data.get('status', 'unknown')}")
        else:
            print(f"\n❌ API is not healthy")
            return
    except Exception as e:
        print(f"\n❌ Failed to connect to API: {e}")
        return

    # Test 1: Query about GPT-3 (large PDF - 6.5MB)
    q1_time1 = test_query(
        "What are the key contributions of GPT-3?",
        "TEST 1a: GPT-3 Query (First time - should be slow)"
    )

    q1_time2 = test_query(
        "What are the key contributions of GPT-3?",
        "TEST 1b: GPT-3 Query (Repeated - should be cached)"
    )

    # Test 2: Query about Vision Transformers
    q2_time1 = test_query(
        "How does the Vision Transformer architecture work?",
        "TEST 2a: ViT Query (First time)"
    )

    q2_time2 = test_query(
        "How does the Vision Transformer architecture work?",
        "TEST 2b: ViT Query (Repeated - should be cached)"
    )

    # Test 3: Query about ResNet
    q3_time1 = test_query(
        "What is the residual learning framework in ResNet?",
        "TEST 3a: ResNet Query (First time)"
    )

    q3_time2 = test_query(
        "What is the residual learning framework in ResNet?",
        "TEST 3b: ResNet Query (Repeated - should be cached)"
    )

    # Summary
    print(f"\n{'='*80}")
    print("PERFORMANCE SUMMARY")
    print(f"{'='*80}")

    if q1_time1 and q1_time2:
        speedup1 = q1_time1 / q1_time2 if q1_time2 > 0 else 0
        print(f"GPT-3 Query:  {q1_time1:.2f}s → {q1_time2:.2f}s ({speedup1:.1f}x speedup)")
        if speedup1 >= EXPECTED_MIN_SPEEDUP:
            print(f"  ✓ Speedup meets expectations ({EXPECTED_MIN_SPEEDUP}x)")
        else:
            print(f"  ⚠️  Speedup below expectations ({EXPECTED_MIN_SPEEDUP}x)")

    if q2_time1 and q2_time2:
        speedup2 = q2_time1 / q2_time2 if q2_time2 > 0 else 0
        print(f"ViT Query:    {q2_time1:.2f}s → {q2_time2:.2f}s ({speedup2:.1f}x speedup)")
        if speedup2 >= EXPECTED_MIN_SPEEDUP:
            print(f"  ✓ Speedup meets expectations ({EXPECTED_MIN_SPEEDUP}x)")
        else:
            print(f"  ⚠️  Speedup below expectations ({EXPECTED_MIN_SPEEDUP}x)")

    if q3_time1 and q3_time2:
        speedup3 = q3_time1 / q3_time2 if q3_time2 > 0 else 0
        print(f"ResNet Query: {q3_time1:.2f}s → {q3_time2:.2f}s ({speedup3:.1f}x speedup)")
        if speedup3 >= EXPECTED_MIN_SPEEDUP:
            print(f"  ✓ Speedup meets expectations ({EXPECTED_MIN_SPEEDUP}x)")
        else:
            print(f"  ⚠️  Speedup below expectations ({EXPECTED_MIN_SPEEDUP}x)")

    print("\n✓ Testing complete!")

if __name__ == "__main__":
    main()
