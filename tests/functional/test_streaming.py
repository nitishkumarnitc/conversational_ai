#!/usr/bin/env python3
"""
Test script for streaming query responses
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import requests
import json
import time
from tests.config import API_URL

def test_streaming_response():
    """Test that streaming endpoint works and streams in real-time"""
    print("╔══════════════════════════════════════════════════════════════════════════════╗")
    print("║                   TESTING STREAMING RESPONSES                                ║")
    print("╚══════════════════════════════════════════════════════════════════════════════╝\n")

    question = "What is the transformer architecture?"
    print(f"Question: {question}\n")
    print("Streaming response:")
    print("-" * 80)

    start_time = time.time()
    chunk_times = []
    full_answer = ""
    cache_hit = None
    sources = []
    confidence = None

    try:
        response = requests.post(
            f"{API_URL}/query/stream",
            json={"question": question},
            stream=True,
            timeout=60
        )

        if response.status_code == 200:
            chunk_count = 0
            for line in response.iter_lines():
                if line:
                    chunk_time = time.time() - start_time
                    chunk_times.append(chunk_time)

                    try:
                        data = json.loads(line.decode('utf-8'))

                        if data.get("type") == "cache_hit":
                            cache_hit = data.get("data")
                            cache_status = "✓ CACHE HIT" if cache_hit else "⊗ CACHE MISS"
                            print(f"[{cache_status}]")

                        elif data.get("type") == "content":
                            content = data.get("data", "")
                            full_answer += content
                            print(content, end="", flush=True)
                            chunk_count += 1

                        elif data.get("type") == "sources":
                            sources = data.get("data", [])

                        elif data.get("type") == "confidence":
                            confidence = data.get("data")

                        elif data.get("type") == "done":
                            break

                    except json.JSONDecodeError as e:
                        print(f"\n[JSON Error: {e}]")
                        continue

            total_time = time.time() - start_time

            print("\n" + "-" * 80)
            print(f"\n✓ Streaming completed successfully!")
            print(f"  Total time: {total_time:.2f}s")
            print(f"  Chunks received: {chunk_count}")
            print(f"  First chunk at: {chunk_times[0]:.3f}s" if chunk_times else "  No chunks")
            print(f"  Average chunk interval: {(chunk_times[-1] / len(chunk_times)):.3f}s" if chunk_times else "")
            print(f"  Cache hit: {cache_hit}")
            print(f"  Sources: {len(sources)}")
            print(f"  Confidence: {confidence}")
            print(f"  Answer length: {len(full_answer)} characters")

            # Test streaming efficiency
            if chunk_times and len(chunk_times) > 1:
                time_to_first_chunk = chunk_times[0]
                if cache_hit:
                    # Cache hits should start streaming almost instantly
                    assert time_to_first_chunk < 0.5, f"Cache hit took too long: {time_to_first_chunk:.2f}s"
                    print(f"\n✓ Cache hit streaming is fast: {time_to_first_chunk:.3f}s to first chunk")
                else:
                    # Cache misses need retrieval + LLM, so longer initial delay is expected
                    print(f"\n⊗ Cache miss: {time_to_first_chunk:.3f}s to first chunk (includes retrieval)")

            return True

        else:
            print(f"\n❌ Error: {response.status_code} - {response.text}")
            return False

    except Exception as e:
        print(f"\n❌ Request failed: {e}")
        return False


def test_streaming_vs_regular():
    """Compare streaming vs regular endpoint performance"""
    print("\n╔══════════════════════════════════════════════════════════════════════════════╗")
    print("║              STREAMING VS REGULAR ENDPOINT COMPARISON                        ║")
    print("╚══════════════════════════════════════════════════════════════════════════════╝\n")

    question = "What are the key innovations in the attention mechanism?"

    # Clear cache first to ensure fair comparison
    try:
        requests.post(f"{API_URL}/cache/clear", timeout=5)
        print("✓ Cache cleared for fair comparison\n")
    except:
        print("⚠ Could not clear cache\n")

    # Test regular endpoint
    print("1. Testing regular endpoint (non-streaming)...")
    start = time.time()
    try:
        response = requests.post(
            f"{API_URL}/query",
            json={"question": question},
            timeout=60
        )
        regular_time = time.time() - start
        print(f"   ✓ Regular endpoint: {regular_time:.2f}s (blocks until complete)")
    except Exception as e:
        print(f"   ❌ Regular endpoint failed: {e}")
        regular_time = None

    time.sleep(1)  # Brief pause

    # Test streaming endpoint
    print("\n2. Testing streaming endpoint...")
    start = time.time()
    time_to_first_chunk = None
    total_chunks = 0

    try:
        response = requests.post(
            f"{API_URL}/query/stream",
            json={"question": question},
            stream=True,
            timeout=60
        )

        for line in response.iter_lines():
            if line:
                if time_to_first_chunk is None:
                    time_to_first_chunk = time.time() - start

                try:
                    data = json.loads(line.decode('utf-8'))
                    if data.get("type") == "content":
                        total_chunks += 1
                    elif data.get("type") == "done":
                        break
                except:
                    continue

        streaming_total = time.time() - start
        print(f"   ✓ Streaming endpoint:")
        print(f"     - Time to first chunk: {time_to_first_chunk:.2f}s")
        print(f"     - Total time: {streaming_total:.2f}s")
        print(f"     - Total chunks: {total_chunks}")

        # Calculate UX improvement
        if regular_time and time_to_first_chunk:
            ux_improvement = ((regular_time - time_to_first_chunk) / regular_time) * 100
            print(f"\n📊 UX Analysis:")
            print(f"   User sees first response {ux_improvement:.0f}% faster with streaming!")
            print(f"   Regular: {regular_time:.2f}s wait → Streaming: {time_to_first_chunk:.2f}s wait")

    except Exception as e:
        print(f"   ❌ Streaming endpoint failed: {e}")


if __name__ == "__main__":
    print("\n" + "="*80)
    print("RAG SYSTEM - STREAMING RESPONSE TEST")
    print("="*80 + "\n")

    # Test 1: Basic streaming
    success = test_streaming_response()

    # Test 2: Comparison
    if success:
        test_streaming_vs_regular()

    print("\n" + "="*80)
    print("TEST COMPLETE")
    print("="*80 + "\n")
