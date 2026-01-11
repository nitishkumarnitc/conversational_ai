"""
Debug retrieval to understand similarity scores.
"""
from src.embeddings.embedding_service import EmbeddingService
from src.vector_store.faiss_store import FAISSVectorStore

def main():
    print("\n" + "="*60)
    print("Retrieval Debug Test")
    print("="*60 + "\n")

    # Initialize services
    embedding_service = EmbeddingService()
    vector_store = FAISSVectorStore(dimension=embedding_service.dimension)

    # Load existing index
    if not vector_store.load():
        print("❌ No vector store found.")
        return

    print(f"✅ Loaded vector store with {vector_store.size} documents\n")

    # Test query
    query = "What is the Transformer architecture?"
    print(f"📝 Query: {query}\n")

    # Generate embedding
    query_embedding = embedding_service.embed_text(query)

    # Search with NO threshold to see all scores
    results = vector_store.search(
        query_embedding=query_embedding,
        top_k=10,
        similarity_threshold=None  # No threshold
    )

    print(f"📊 Top 10 Results (No Threshold):\n")
    for i, result in enumerate(results, 1):
        print(f"{i}. Score: {result['similarity_score']:.4f}")
        print(f"   File: {result['metadata'].get('filename', 'unknown')}")
        print(f"   Chunk {result['metadata'].get('chunk_id', '?')}")
        print(f"   Preview: {result['document'][:100]}...")
        print()

    print("="*60)


if __name__ == "__main__":
    main()
