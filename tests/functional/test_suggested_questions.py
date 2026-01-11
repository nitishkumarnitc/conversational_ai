#!/usr/bin/env python3
"""
Test all suggested questions from the UI to ensure they return relevant answers
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import requests
import time
from tests.config import API_URL

# These are the questions shown in the UI sidebar
SUGGESTED_QUESTIONS = [
    "What is the transformer architecture?",
    "How does attention mechanism work?",
    "What is BERT and how does it differ from GPT?",
    "Explain the Vision Transformer (ViT) approach",
    "What are the key innovations in ResNet?"
]

def test_question(question: str, index: int):
    """Test a single suggested question"""
    print(f"\n{'='*80}")
    print(f"Question {index + 1}: {question}")
    print(f"{'='*80}")

    start_time = time.time()

    try:
        response = requests.post(
            f"{API_URL}/query",
            json={"question": question},
            timeout=30
        )

        latency = time.time() - start_time

        if response.status_code == 200:
            data = response.json()
            answer = data.get("answer", "")
            confidence = data.get("confidence", "unknown")
            num_sources = data.get("num_sources", 0)
            cached = data.get("cached", False)

            # Check if answer is meaningful (not a "no information" response)
            no_info_phrases = [
                "don't have specific",
                "don't have enough information",
                "only includes metadata",
                "would need additional information",
                "context only includes"
            ]

            is_meaningful = not any(phrase in answer.lower() for phrase in no_info_phrases)

            if is_meaningful:
                print(f"✅ SUCCESS")
                print(f"   Answer preview: {answer[:200]}...")
                print(f"   Confidence: {confidence}")
                print(f"   Sources: {num_sources}")
                print(f"   Cached: {cached}")
                print(f"   Latency: {latency:.2f}s")
                return True
            else:
                print(f"❌ FAILED - Got 'no information' response")
                print(f"   Answer: {answer[:300]}")
                print(f"   This suggests the question doesn't match indexed documents")
                return False
        else:
            print(f"❌ FAILED - HTTP {response.status_code}")
            print(f"   Error: {response.text}")
            return False

    except Exception as e:
        print(f"❌ FAILED - Exception: {e}")
        return False

def main():
    print("\n" + "="*80)
    print("TESTING ALL SUGGESTED QUESTIONS FROM UI")
    print("="*80)
    print(f"\nAPI URL: {API_URL}")
    print(f"Total questions to test: {len(SUGGESTED_QUESTIONS)}\n")

    results = []

    for i, question in enumerate(SUGGESTED_QUESTIONS):
        success = test_question(question, i)
        results.append((question, success))
        time.sleep(1)  # Brief pause between requests

    # Summary
    print("\n" + "="*80)
    print("SUMMARY")
    print("="*80)

    passed = sum(1 for _, success in results if success)
    failed = len(results) - passed

    print(f"\nTotal: {len(results)} questions")
    print(f"✅ Passed: {passed}")
    print(f"❌ Failed: {failed}")
    print(f"Success rate: {(passed/len(results)*100):.1f}%\n")

    if failed > 0:
        print("Failed questions:")
        for question, success in results:
            if not success:
                print(f"  ❌ {question}")

    print("\n" + "="*80)

    if passed == len(results):
        print("🎉 ALL SUGGESTED QUESTIONS WORK CORRECTLY!")
    else:
        print(f"⚠️  {failed} questions need to be updated or documents re-indexed")

    print("="*80 + "\n")

    return passed == len(results)

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
