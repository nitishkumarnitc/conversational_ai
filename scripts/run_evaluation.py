"""
Evaluation Script - Run RAG System Evaluation

Usage:
    python scripts/run_evaluation.py --test-file data/evaluation/ground_truth.jsonl

This script:
1. Loads test cases from ground truth dataset
2. Runs RAG pipeline on each question
3. Calculates RAGAS metrics + custom metrics
4. Validates answers (faithfulness, hallucination)
5. Generates comprehensive evaluation report
"""
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import argparse
from src.shared.config.settings import settings
from src.infrastructure.adapters.embeddings.service import EmbeddingService
from src.infrastructure.adapters.vector_search.stores.faiss import FAISSVectorStore
from src.infrastructure.adapters.llm.providers.client import LLMClient
from src.infrastructure.adapters.rag.pipeline import RAGPipeline
from src.evaluation.runner import EvaluationRunner
from src.shared.logging.logger import get_logger

logger = get_logger(__name__)


def main():
    """Run evaluation on RAG system"""
    parser = argparse.ArgumentParser(description="Run RAG system evaluation")
    parser.add_argument(
        "--test-file",
        type=str,
        default="data/evaluation/ground_truth.jsonl",
        help="Path to test cases file (JSON or JSONL)"
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default="./evaluation_results",
        help="Directory to save evaluation results"
    )
    parser.add_argument(
        "--enable-validation",
        action="store_true",
        default=True,
        help="Enable answer validation (faithfulness scoring)"
    )
    parser.add_argument(
        "--enable-ragas",
        action="store_true",
        default=True,
        help="Enable RAGAS evaluation metrics"
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Limit number of test cases to run (for quick testing)"
    )

    args = parser.parse_args()

    logger.info("=" * 80)
    logger.info("RAG SYSTEM EVALUATION")
    logger.info("=" * 80)
    logger.info(f"Test file: {args.test_file}")
    logger.info(f"Output directory: {args.output_dir}")
    logger.info(f"RAGAS enabled: {args.enable_ragas}")
    logger.info(f"Validation enabled: {args.enable_validation}")
    logger.info("")

    try:
        # Initialize components
        logger.info("Initializing RAG pipeline...")

        embedding_service = EmbeddingService()
        vector_store = FAISSVectorStore(
            dimension=embedding_service.dimension,
            index_path="data/vector_db/faiss_index.bin",
            metadata_path="data/vector_db/metadata.json"
        )

        if not vector_store.load():
            logger.error("Failed to load vector store. Please index documents first.")
            logger.error("Run: python scripts/index_documents.py")
            return 1

        logger.info(f"Loaded vector store with {vector_store.size} documents")

        llm_client = LLMClient()

        # Initialize RAG pipeline (without advanced features for baseline evaluation)
        rag_pipeline = RAGPipeline(
            embedding_service=embedding_service,
            vector_store=vector_store,
            llm_client=llm_client,
            top_k=settings.rag.top_k,
            similarity_threshold=settings.rag.similarity_threshold,
            enable_hybrid_search=False,  # Baseline evaluation
            enable_reranking=False,
            enable_query_enhancement=False,
            enable_context_management=True  # Keep context management
        )

        logger.info("RAG pipeline initialized")

        # Initialize evaluation runner
        runner = EvaluationRunner(
            rag_pipeline=rag_pipeline,
            output_dir=args.output_dir,
            enable_validation=args.enable_validation,
            enable_ragas=args.enable_ragas
        )

        # Load test cases
        test_cases = runner.load_test_cases(args.test_file)

        # Limit test cases if specified
        if args.limit:
            test_cases = test_cases[:args.limit]
            logger.info(f"Limited to {len(test_cases)} test cases")

        # Run evaluation
        logger.info("")
        logger.info("=" * 80)
        logger.info("STARTING EVALUATION")
        logger.info("=" * 80)
        logger.info("")

        results = runner.run_evaluation(test_cases, save_results=True)

        # Print summary
        logger.info("")
        logger.info("=" * 80)
        logger.info("EVALUATION COMPLETE")
        logger.info("=" * 80)

        aggregate = results['aggregate_metrics']

        if 'ragas' in aggregate:
            logger.info("")
            logger.info("RAGAS Metrics:")
            logger.info(f"  Overall Score:      {aggregate['ragas']['avg_overall']:.3f}")
            logger.info(f"  Faithfulness:       {aggregate['ragas']['avg_faithfulness']:.3f}")
            logger.info(f"  Answer Relevance:   {aggregate['ragas']['avg_answer_relevance']:.3f}")
            logger.info(f"  Context Relevance:  {aggregate['ragas']['avg_context_relevance']:.3f}")

        if 'validation' in aggregate:
            logger.info("")
            logger.info("Answer Validation:")
            logger.info(f"  Validation Rate:    {aggregate['validation']['validation_rate']:.1%}")
            logger.info(f"  Avg Faithfulness:   {aggregate['validation']['avg_faithfulness']:.3f}")

        if 'latency' in aggregate:
            logger.info("")
            logger.info("Latency:")
            logger.info(f"  Average:  {aggregate['latency']['avg_query_time']:.3f}s")
            logger.info(f"  P95:      {aggregate['latency']['p95_query_time']:.3f}s")

        logger.info("")
        logger.info(f"Results saved to: {args.output_dir}")
        logger.info("")

        return 0

    except FileNotFoundError as e:
        logger.error(f"File not found: {e}")
        return 1
    except Exception as e:
        logger.error(f"Evaluation failed: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    exit(main())
