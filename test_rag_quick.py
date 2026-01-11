"""
Quick test of the RAG system end-to-end.
"""
from src.embeddings.embedding_service import EmbeddingService
from src.vector_store.faiss_store import FAISSVectorStore
from src.rag.llm_client import LLMClient
from src.rag.pipeline import RAGPipeline
from src.config.settings import settings

def main():
    print("\n" + "="*60)
    print("RAG System Quick Test")
    print("="*60 + "\n")

    # Initialize services
    print("🔧 Initializing services...")
    embedding_service = EmbeddingService()
    vector_store = FAISSVectorStore(dimension=embedding_service.dimension)
    llm_client = LLMClient()

    # Load existing index
    print("📂 Loading vector store...")
    if not vector_store.load():
        print("❌ No vector store found. Please run: python scripts/init_index.py")
        return

    print(f"✅ Loaded vector store with {vector_store.size} documents\n")

    # Initialize RAG pipeline
    rag_pipeline = RAGPipeline(
        embedding_service=embedding_service,
        vector_store=vector_store,
        llm_client=llm_client,
        top_k=settings.rag.top_k,
        similarity_threshold=settings.rag.similarity_threshold
    )

    # Test queries
    test_queries = [
        "What is the Transformer architecture?",
        "Explain attention mechanism in neural networks",
        "What is BERT and how does it work?"
    ]

    for i, query in enumerate(test_queries, 1):
        print(f"\n📝 Query {i}: {query}")
        print("-" * 60)

        try:
            result = rag_pipeline.query(query, include_sources=True)

            print(f"\n💬 Answer:")
            print(result['answer'])
            print(f"\n🎯 Confidence: {result['confidence']}")
            print(f"📚 Sources ({len(result['sources'])}):")
            for src in result['sources'][:3]:  # Show top 3 sources
                print(f"  - {src['filename']} (chunk {src['chunk_id']}, score: {src['similarity_score']:.3f})")

        except Exception as e:
            print(f"❌ Error: {e}")

    print("\n" + "="*60)
    print("✅ Test completed successfully!")
    print("="*60 + "\n")


if __name__ == "__main__":
    main()
