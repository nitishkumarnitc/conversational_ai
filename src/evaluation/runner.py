"""
Evaluation Runner - Orchestrate RAG System Evaluation

Runs comprehensive evaluations combining:
- RAGAS metrics
- Custom metrics (retrieval, latency, cost)
- Answer validation
- Report generation
"""

from typing import List, Dict, Optional
from pathlib import Path
import json
import time
from datetime import datetime
from loguru import logger

from .ragas_evaluator import RAGASEvaluator
from .validators import AnswerValidator
from .metrics import CustomMetrics


class EvaluationRunner:
    """
    Run comprehensive RAG system evaluation.

    Orchestrates evaluation workflow:
    1. Load test cases
    2. Run RAG pipeline for each
    3. Calculate metrics (RAGAS + custom)
    4. Validate answers
    5. Generate report

    Args:
        rag_pipeline: RAG pipeline to evaluate
        output_dir: Directory to save results (default: './evaluation_results')
        enable_validation: Run answer validation (default: True)
        enable_ragas: Run RAGAS evaluation (default: True)
    """

    def __init__(
        self,
        rag_pipeline,
        output_dir: str = "./evaluation_results",
        enable_validation: bool = True,
        enable_ragas: bool = True
    ):
        """Initialize evaluation runner"""
        self.pipeline = rag_pipeline
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.enable_validation = enable_validation
        self.enable_ragas = enable_ragas

        # Initialize components
        self.custom_metrics = CustomMetrics()

        if enable_ragas:
            try:
                self.ragas_evaluator = RAGASEvaluator()
            except ImportError:
                logger.warning("RAGAS not available, skipping RAGAS evaluation")
                self.enable_ragas = False

        if enable_validation:
            llm_client = getattr(rag_pipeline, 'llm', None)
            if llm_client:
                self.validator = AnswerValidator(llm_client)
            else:
                logger.warning("No LLM client found, disabling validation")
                self.enable_validation = False

        logger.info(
            f"Evaluation runner initialized "
            f"(validation={enable_validation}, ragas={enable_ragas})"
        )

    def load_test_cases(self, test_file: str) -> List[Dict]:
        """
        Load test cases from JSON/JSONL file.

        Expected format:
        {
            "question": "What is attention mechanism?",
            "ground_truth": "Optional expected answer",
            "metadata": {"category": "technical", "difficulty": "medium"}
        }

        Args:
            test_file: Path to test cases file

        Returns:
            List of test case dicts
        """
        test_path = Path(test_file)

        if not test_path.exists():
            raise FileNotFoundError(f"Test file not found: {test_file}")

        test_cases = []

        if test_path.suffix == '.jsonl':
            # JSONL format (one test per line)
            with open(test_path, 'r') as f:
                for line in f:
                    if line.strip():
                        test_cases.append(json.loads(line))

        elif test_path.suffix == '.json':
            # JSON format (array of tests)
            with open(test_path, 'r') as f:
                data = json.load(f)
                if isinstance(data, list):
                    test_cases = data
                else:
                    test_cases = [data]

        logger.info(f"Loaded {len(test_cases)} test cases from {test_file}")
        return test_cases

    def run_evaluation(
        self,
        test_cases: List[Dict],
        save_results: bool = True
    ) -> Dict:
        """
        Run full evaluation on test cases.

        Args:
            test_cases: List of test case dicts
            save_results: Save detailed results to file (default: True)

        Returns:
            Dict with evaluation results and metrics
        """
        logger.info(f"Starting evaluation on {len(test_cases)} test cases")
        start_time = time.time()

        results = []
        ragas_scores = []
        validation_results = []

        for idx, test_case in enumerate(test_cases, 1):
            logger.info(f"Evaluating test case {idx}/{len(test_cases)}")

            # Run RAG pipeline
            query_start = time.time()
            response = self.pipeline.query(test_case['question'])
            query_end = time.time()

            # Extract data
            answer = response.get('answer', '')
            contexts = [doc['document'] for doc in response.get('sources', [])]
            ground_truth = test_case.get('ground_truth')

            # Store result
            result = {
                'test_case_id': idx,
                'question': test_case['question'],
                'answer': answer,
                'contexts': contexts,
                'ground_truth': ground_truth,
                'confidence': response.get('confidence', 'unknown'),
                'query_time': query_end - query_start,
                'metadata': test_case.get('metadata', {})
            }

            # RAGAS evaluation
            if self.enable_ragas and contexts:
                try:
                    ragas_score = self.ragas_evaluator.evaluate_single(
                        question=test_case['question'],
                        answer=answer,
                        contexts=contexts,
                        ground_truth=ground_truth
                    )
                    result['ragas'] = ragas_score.__dict__
                    ragas_scores.append(ragas_score)
                except Exception as e:
                    logger.error(f"RAGAS evaluation failed for test {idx}: {e}")

            # Answer validation
            if self.enable_validation and contexts:
                try:
                    validation = self.validator.validate(
                        question=test_case['question'],
                        answer=answer,
                        contexts=contexts
                    )
                    result['validation'] = {
                        k: v.__dict__ if hasattr(v, '__dict__') else v
                        for k, v in validation.items()
                    }
                    validation_results.append(validation)
                except Exception as e:
                    logger.error(f"Validation failed for test {idx}: {e}")

            results.append(result)

        eval_time = time.time() - start_time

        # Aggregate metrics
        aggregate = self._aggregate_results(results, ragas_scores, validation_results)
        aggregate['evaluation_metadata'] = {
            'num_test_cases': len(test_cases),
            'evaluation_time': eval_time,
            'timestamp': datetime.now().isoformat(),
            'ragas_enabled': self.enable_ragas,
            'validation_enabled': self.enable_validation
        }

        # Save results
        if save_results:
            self._save_results(results, aggregate)

        logger.info(f"Evaluation complete in {eval_time:.2f}s")
        return {
            'individual_results': results,
            'aggregate_metrics': aggregate
        }

    def _aggregate_results(
        self,
        results: List[Dict],
        ragas_scores: List,
        validation_results: List[Dict]
    ) -> Dict:
        """Aggregate metrics across all results"""
        import numpy as np

        aggregate = {}

        # RAGAS aggregates
        if ragas_scores:
            aggregate['ragas'] = {
                'avg_faithfulness': np.mean([s.faithfulness for s in ragas_scores]),
                'avg_answer_relevance': np.mean([s.answer_relevance for s in ragas_scores]),
                'avg_context_relevance': np.mean([s.context_relevance for s in ragas_scores]),
                'avg_overall': np.mean([s.overall_score for s in ragas_scores if s.overall_score]),
            }

        # Validation aggregates
        if validation_results:
            all_valid = sum(1 for v in validation_results if v['aggregate']['is_valid'])
            aggregate['validation'] = {
                'validation_rate': all_valid / len(validation_results) if validation_results else 0,
                'avg_faithfulness': np.mean([
                    v['faithfulness'].faithfulness_score
                    for v in validation_results
                ]),
            }

        # Confidence distribution
        confidence_dist = self.custom_metrics.calculate_confidence_distribution(results)
        aggregate['confidence_distribution'] = confidence_dist

        # Latency statistics
        query_times = [r['query_time'] for r in results]
        aggregate['latency'] = {
            'avg_query_time': np.mean(query_times),
            'p50_query_time': np.percentile(query_times, 50),
            'p95_query_time': np.percentile(query_times, 95),
            'p99_query_time': np.percentile(query_times, 99),
        }

        return aggregate

    def _save_results(self, results: List[Dict], aggregate: Dict):
        """Save evaluation results to files"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

        # Save detailed results
        results_file = self.output_dir / f"results_{timestamp}.json"
        with open(results_file, 'w') as f:
            json.dump(results, f, indent=2)
        logger.info(f"Saved detailed results to {results_file}")

        # Save aggregate metrics
        metrics_file = self.output_dir / f"metrics_{timestamp}.json"
        with open(metrics_file, 'w') as f:
            json.dump(aggregate, f, indent=2)
        logger.info(f"Saved aggregate metrics to {metrics_file}")

        # Generate and save report
        report = self._generate_report(aggregate)
        report_file = self.output_dir / f"report_{timestamp}.txt"
        with open(report_file, 'w') as f:
            f.write(report)
        logger.info(f"Saved evaluation report to {report_file}")

    def _generate_report(self, aggregate: Dict) -> str:
        """Generate human-readable evaluation report"""
        lines = [
            "=" * 80,
            "RAG SYSTEM EVALUATION REPORT",
            "=" * 80,
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"Test Cases: {aggregate['evaluation_metadata']['num_test_cases']}",
            f"Evaluation Time: {aggregate['evaluation_metadata']['evaluation_time']:.2f}s",
            "",
            "=" * 80,
            "AGGREGATE METRICS",
            "=" * 80,
        ]

        # RAGAS metrics
        if 'ragas' in aggregate:
            lines.extend([
                "",
                "RAGAS Metrics:",
                f"  Overall Score:      {aggregate['ragas']['avg_overall']:.3f}",
                f"  Faithfulness:       {aggregate['ragas']['avg_faithfulness']:.3f}",
                f"  Answer Relevance:   {aggregate['ragas']['avg_answer_relevance']:.3f}",
                f"  Context Relevance:  {aggregate['ragas']['avg_context_relevance']:.3f}",
            ])

        # Validation metrics
        if 'validation' in aggregate:
            lines.extend([
                "",
                "Answer Validation:",
                f"  Validation Rate:    {aggregate['validation']['validation_rate']:.1%}",
                f"  Avg Faithfulness:   {aggregate['validation']['avg_faithfulness']:.3f}",
            ])

        # Confidence distribution
        if 'confidence_distribution' in aggregate:
            conf = aggregate['confidence_distribution']
            lines.extend([
                "",
                "Confidence Distribution:",
                f"  High:    {conf['high']} ({conf['high_pct']:.1f}%)",
                f"  Medium:  {conf['medium']} ({conf['medium_pct']:.1f}%)",
                f"  Low:     {conf['low']} ({conf['low_pct']:.1f}%)",
            ])

        # Latency
        if 'latency' in aggregate:
            lat = aggregate['latency']
            lines.extend([
                "",
                "Latency (seconds):",
                f"  Average:  {lat['avg_query_time']:.3f}s",
                f"  P50:      {lat['p50_query_time']:.3f}s",
                f"  P95:      {lat['p95_query_time']:.3f}s",
                f"  P99:      {lat['p99_query_time']:.3f}s",
            ])

        lines.append("=" * 80)
        return "\n".join(lines)
