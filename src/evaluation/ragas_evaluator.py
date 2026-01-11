"""
RAGAS Evaluation Framework

Implements RAGAS (Retrieval Augmented Generation Assessment) metrics:
1. Faithfulness: Is the answer supported by the retrieved context?
2. Answer Relevance: Does the answer address the question?
3. Context Relevance: Are the retrieved documents relevant?
4. Context Recall: Did we retrieve all necessary information?
5. Answer Similarity: How similar to ground truth? (if available)

Research: "RAGAS: Automated Evaluation of Retrieval Augmented Generation"
(Es et al., 2023) - https://arxiv.org/abs/2309.15217
"""

from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, asdict
import numpy as np
from loguru import logger

try:
    from ragas import evaluate
    from ragas.metrics import (
        faithfulness,
        answer_relevancy,
        context_recall,
        context_precision,
        context_relevancy,
    )
    from datasets import Dataset
    RAGAS_AVAILABLE = True
except ImportError:
    logger.warning("RAGAS not installed. Install with: pip install ragas")
    RAGAS_AVAILABLE = False


@dataclass
class RAGASScores:
    """RAGAS evaluation scores"""
    faithfulness: float
    answer_relevance: float
    context_relevance: float
    context_precision: float
    context_recall: Optional[float] = None
    overall_score: Optional[float] = None


class RAGASEvaluator:
    """
    Evaluate RAG system using RAGAS metrics.

    Args:
        llm_client: LLM client for metric calculation
        embeddings: Embedding service for similarity calculations
    """

    def __init__(self, llm_client=None, embeddings=None):
        """Initialize RAGAS evaluator"""
        if not RAGAS_AVAILABLE:
            raise ImportError(
                "RAGAS is not installed. Install with: pip install ragas>=0.1.0"
            )

        self.llm = llm_client
        self.embeddings = embeddings
        logger.info("RAGAS evaluator initialized")

    def evaluate_single(
        self,
        question: str,
        answer: str,
        contexts: List[str],
        ground_truth: Optional[str] = None
    ) -> RAGASScores:
        """
        Evaluate a single Q&A pair.

        Args:
            question: User question
            answer: Generated answer
            contexts: List of retrieved context strings
            ground_truth: Optional ground truth answer for recall

        Returns:
            RAGASScores with all metrics
        """
        logger.info(f"Evaluating question: '{question[:50]}...'")

        # Prepare data in RAGAS format
        data = {
            'question': [question],
            'answer': [answer],
            'contexts': [contexts],
        }

        if ground_truth:
            data['ground_truth'] = [ground_truth]

        dataset = Dataset.from_dict(data)

        # Select metrics based on available data
        metrics_to_use = [
            faithfulness,
            answer_relevancy,
            context_relevancy,
            context_precision,
        ]

        if ground_truth:
            metrics_to_use.append(context_recall)

        # Run evaluation
        try:
            results = evaluate(dataset, metrics=metrics_to_use)

            scores = RAGASScores(
                faithfulness=results['faithfulness'],
                answer_relevance=results['answer_relevancy'],
                context_relevance=results['context_relevancy'],
                context_precision=results['context_precision'],
                context_recall=results.get('context_recall'),
            )

            # Calculate overall score (average of available metrics)
            available_scores = [
                v for v in [
                    scores.faithfulness,
                    scores.answer_relevance,
                    scores.context_relevance,
                    scores.context_precision,
                    scores.context_recall
                ] if v is not None
            ]
            scores.overall_score = np.mean(available_scores) if available_scores else None

            logger.info(f"RAGAS evaluation complete: overall={scores.overall_score:.3f}")
            return scores

        except Exception as e:
            logger.error(f"RAGAS evaluation failed: {e}")
            # Return default scores on failure
            return RAGASScores(
                faithfulness=0.0,
                answer_relevance=0.0,
                context_relevance=0.0,
                context_precision=0.0,
                overall_score=0.0
            )

    def evaluate_batch(
        self,
        test_cases: List[Dict]
    ) -> Tuple[Dict[str, float], List[RAGASScores]]:
        """
        Evaluate multiple test cases.

        Args:
            test_cases: List of dicts with keys:
                       - question: str
                       - answer: str
                       - contexts: List[str]
                       - ground_truth: Optional[str]

        Returns:
            Tuple of (aggregate_metrics, individual_scores)
        """
        logger.info(f"Evaluating {len(test_cases)} test cases")

        individual_scores = []

        for test_case in test_cases:
            score = self.evaluate_single(
                question=test_case['question'],
                answer=test_case['answer'],
                contexts=test_case['contexts'],
                ground_truth=test_case.get('ground_truth')
            )
            individual_scores.append(score)

        # Aggregate metrics
        aggregate = {
            'avg_faithfulness': np.mean([s.faithfulness for s in individual_scores]),
            'avg_answer_relevance': np.mean([s.answer_relevance for s in individual_scores]),
            'avg_context_relevance': np.mean([s.context_relevance for s in individual_scores]),
            'avg_context_precision': np.mean([s.context_precision for s in individual_scores]),
            'avg_overall': np.mean([s.overall_score for s in individual_scores if s.overall_score]),
        }

        # Add context recall if available
        recall_scores = [s.context_recall for s in individual_scores if s.context_recall is not None]
        if recall_scores:
            aggregate['avg_context_recall'] = np.mean(recall_scores)

        logger.info(f"Batch evaluation complete: avg_overall={aggregate['avg_overall']:.3f}")

        return aggregate, individual_scores

    def generate_report(
        self,
        aggregate_metrics: Dict[str, float],
        individual_scores: List[RAGASScores]
    ) -> str:
        """
        Generate human-readable evaluation report.

        Args:
            aggregate_metrics: Aggregated metrics dict
            individual_scores: List of individual scores

        Returns:
            Formatted report string
        """
        report_lines = [
            "=" * 60,
            "RAG EVALUATION REPORT (RAGAS Metrics)",
            "=" * 60,
            "",
            "AGGREGATE METRICS:",
            f"  Overall Score:         {aggregate_metrics['avg_overall']:.3f}",
            f"  Faithfulness:          {aggregate_metrics['avg_faithfulness']:.3f}",
            f"  Answer Relevance:      {aggregate_metrics['avg_answer_relevance']:.3f}",
            f"  Context Relevance:     {aggregate_metrics['avg_context_relevance']:.3f}",
            f"  Context Precision:     {aggregate_metrics['avg_context_precision']:.3f}",
        ]

        if 'avg_context_recall' in aggregate_metrics:
            report_lines.append(
                f"  Context Recall:        {aggregate_metrics['avg_context_recall']:.3f}"
            )

        report_lines.extend([
            "",
            f"INDIVIDUAL SCORES (n={len(individual_scores)}):",
        ])

        # Score distribution
        overall_scores = [s.overall_score for s in individual_scores if s.overall_score]
        if overall_scores:
            report_lines.extend([
                f"  Min:     {min(overall_scores):.3f}",
                f"  Max:     {max(overall_scores):.3f}",
                f"  Median:  {np.median(overall_scores):.3f}",
                f"  Std Dev: {np.std(overall_scores):.3f}",
            ])

        # Quality assessment
        report_lines.extend(["", "QUALITY ASSESSMENT:"])
        avg_overall = aggregate_metrics['avg_overall']

        if avg_overall >= 0.8:
            assessment = "EXCELLENT - System performing at high quality"
        elif avg_overall >= 0.6:
            assessment = "GOOD - Acceptable performance with room for improvement"
        elif avg_overall >= 0.4:
            assessment = "FAIR - Significant improvements needed"
        else:
            assessment = "POOR - Major issues require attention"

        report_lines.append(f"  {assessment}")

        # Recommendations
        report_lines.extend(["", "RECOMMENDATIONS:"])

        if aggregate_metrics['avg_faithfulness'] < 0.7:
            report_lines.append("  - Improve faithfulness: Review system prompt, add citation requirements")

        if aggregate_metrics['avg_answer_relevance'] < 0.7:
            report_lines.append("  - Improve answer relevance: Optimize prompt engineering")

        if aggregate_metrics['avg_context_relevance'] < 0.7:
            report_lines.append("  - Improve context relevance: Enhance retrieval (re-ranking, hybrid search)")

        if aggregate_metrics['avg_context_precision'] < 0.7:
            report_lines.append("  - Improve context precision: Adjust similarity thresholds, reduce top-k")

        report_lines.append("=" * 60)

        return "\n".join(report_lines)


class SimplifiedEvaluator:
    """
    Simplified evaluator when RAGAS is not available.

    Uses basic heuristics:
    - Faithfulness: Check if answer terms appear in context
    - Relevance: Check if question terms appear in answer
    - Context coverage: Check if context covers question terms
    """

    def __init__(self):
        """Initialize simplified evaluator"""
        logger.info("Using simplified evaluator (RAGAS not available)")

    def evaluate_single(
        self,
        question: str,
        answer: str,
        contexts: List[str],
        ground_truth: Optional[str] = None
    ) -> RAGASScores:
        """Evaluate using simple heuristics"""

        # Faithfulness: fraction of answer words in context
        answer_words = set(answer.lower().split())
        context_text = " ".join(contexts).lower()
        context_words = set(context_text.split())

        if answer_words:
            faithfulness = len(answer_words & context_words) / len(answer_words)
        else:
            faithfulness = 0.0

        # Answer relevance: fraction of question words in answer
        question_words = set(question.lower().split())
        if question_words:
            answer_relevance = len(question_words & answer_words) / len(question_words)
        else:
            answer_relevance = 0.0

        # Context relevance: fraction of question words in context
        if question_words:
            context_relevance = len(question_words & context_words) / len(question_words)
        else:
            context_relevance = 0.0

        scores = RAGASScores(
            faithfulness=min(faithfulness, 1.0),
            answer_relevance=min(answer_relevance, 1.0),
            context_relevance=min(context_relevance, 1.0),
            context_precision=0.5,  # Default
            context_recall=None
        )

        scores.overall_score = np.mean([
            scores.faithfulness,
            scores.answer_relevance,
            scores.context_relevance
        ])

        return scores
