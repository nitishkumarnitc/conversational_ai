"""
Evaluation Module - RAG Quality Assessment

This module provides comprehensive evaluation capabilities:
- RAGAS metrics (faithfulness, relevance, coherence)
- Answer validation (faithfulness scoring, citation verification)
- Custom metrics for RAG quality
- Evaluation runners and reporters
"""

from .ragas_evaluator import RAGASEvaluator
from .validators import AnswerValidator, FaithfulnessScorer
from .metrics import CustomMetrics
from .runner import EvaluationRunner

__all__ = [
    "RAGASEvaluator",
    "AnswerValidator",
    "FaithfulnessScorer",
    "CustomMetrics",
    "EvaluationRunner",
]
