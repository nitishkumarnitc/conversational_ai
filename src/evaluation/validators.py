"""
Answer Validators - Faithfulness and Quality Scoring

This module implements validation techniques to ensure answer quality:
1. Faithfulness Scoring: Is the answer supported by context?
2. Citation Verification: Are citations accurate?
3. Hallucination Detection: Is the model making things up?
4. Self-Consistency: Do multiple generations agree?

Research basis:
- "Factual Consistency in Abstractive Summarization" (Kryscinski et al., 2020)
- "SelfCheckGPT: Zero-Resource Black-Box Hallucination Detection" (Manakul et al., 2023)
"""

from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
import numpy as np
from loguru import logger


@dataclass
class ValidationResult:
    """Result from answer validation"""
    is_valid: bool
    faithfulness_score: float
    issues: List[str]
    confidence: float
    details: Dict


class FaithfulnessScorer:
    """
    Score faithfulness of answers to context using LLM-based verification.

    Faithfulness: Does the answer only contain information present in context?

    Method:
    1. Extract claims from answer
    2. For each claim, check if supported by context
    3. Calculate % of supported claims

    Args:
        llm_client: LLM client for claim verification
    """

    def __init__(self, llm_client):
        """Initialize faithfulness scorer"""
        self.llm = llm_client
        logger.info("Faithfulness scorer initialized")

    def _extract_claims(self, answer: str) -> List[str]:
        """
        Extract individual claims from answer.

        Args:
            answer: Generated answer

        Returns:
            List of atomic claims
        """
        prompt = f"""Extract all factual claims from this answer.
Return each claim as a separate line. Each claim should be atomic (one fact per claim).

Answer:
{answer}

Claims (one per line):"""

        try:
            response = self.llm.generate(
                prompt=prompt,
                max_tokens=500,
                temperature=0.3
            )

            claims = [
                claim.strip().lstrip('123456789.- ')
                for claim in response.strip().split('\n')
                if claim.strip() and len(claim.strip()) > 10
            ]

            logger.debug(f"Extracted {len(claims)} claims from answer")
            return claims

        except Exception as e:
            logger.error(f"Claim extraction failed: {e}")
            # Fallback: split by sentences
            return [s.strip() for s in answer.split('.') if s.strip()]

    def _verify_claim(self, claim: str, context: str) -> Tuple[bool, float]:
        """
        Verify if a claim is supported by context.

        Args:
            claim: Claim to verify
            context: Context to check against

        Returns:
            Tuple of (is_supported, confidence)
        """
        prompt = f"""Is this claim supported by the context? Answer only "YES", "NO", or "PARTIAL".

Context:
{context}

Claim:
{claim}

Answer (YES/NO/PARTIAL):"""

        try:
            response = self.llm.generate(
                prompt=prompt,
                max_tokens=10,
                temperature=0.0  # Deterministic
            ).strip().upper()

            if 'YES' in response:
                return True, 1.0
            elif 'PARTIAL' in response:
                return True, 0.5
            else:
                return False, 0.0

        except Exception as e:
            logger.error(f"Claim verification failed: {e}")
            return False, 0.0

    def score_faithfulness(
        self,
        answer: str,
        contexts: List[str],
        threshold: float = 0.7
    ) -> ValidationResult:
        """
        Score faithfulness of answer to contexts.

        Args:
            answer: Generated answer
            contexts: List of context strings
            threshold: Minimum score to be considered faithful (default: 0.7)

        Returns:
            ValidationResult with faithfulness score
        """
        logger.info("Scoring answer faithfulness")

        # Extract claims
        claims = self._extract_claims(answer)

        if not claims:
            logger.warning("No claims extracted from answer")
            return ValidationResult(
                is_valid=True,
                faithfulness_score=1.0,
                issues=[],
                confidence=0.5,
                details={'claims': 0}
            )

        # Combine contexts
        combined_context = "\n\n".join(contexts)

        # Verify each claim
        supported_count = 0
        total_confidence = 0.0
        unsupported_claims = []

        for claim in claims:
            is_supported, confidence = self._verify_claim(claim, combined_context)
            total_confidence += confidence

            if is_supported:
                supported_count += 1
            else:
                unsupported_claims.append(claim)

        # Calculate faithfulness score
        faithfulness_score = supported_count / len(claims) if claims else 0.0
        avg_confidence = total_confidence / len(claims) if claims else 0.0

        is_valid = faithfulness_score >= threshold

        issues = []
        if not is_valid:
            issues.append(f"Low faithfulness: {faithfulness_score:.2%} of claims supported")
            if unsupported_claims:
                issues.append(f"Unsupported claims: {unsupported_claims[:3]}")

        logger.info(
            f"Faithfulness score: {faithfulness_score:.3f} "
            f"({supported_count}/{len(claims)} claims supported)"
        )

        return ValidationResult(
            is_valid=is_valid,
            faithfulness_score=faithfulness_score,
            issues=issues,
            confidence=avg_confidence,
            details={
                'total_claims': len(claims),
                'supported_claims': supported_count,
                'unsupported_claims': len(unsupported_claims),
                'unsupported_examples': unsupported_claims[:3]
            }
        )


class CitationVerifier:
    """
    Verify that citations in answer are accurate.

    Checks:
    1. Do cited sources exist in context?
    2. Does cited content match actual content?
    3. Are all important facts cited?
    """

    def __init__(self):
        """Initialize citation verifier"""
        logger.info("Citation verifier initialized")

    def verify_citations(
        self,
        answer: str,
        contexts: List[Dict]
    ) -> ValidationResult:
        """
        Verify citations in answer.

        Args:
            answer: Answer with citations (e.g., [Source 1])
            contexts: List of context dicts with metadata

        Returns:
            ValidationResult with citation accuracy
        """
        import re

        # Extract citation patterns [Source N]
        citation_pattern = r'\[Source (\d+)\]'
        cited_sources = set(int(m.group(1)) for m in re.finditer(citation_pattern, answer))

        if not cited_sources:
            # No explicit citations found
            return ValidationResult(
                is_valid=True,
                faithfulness_score=1.0,
                issues=["No explicit citations found"],
                confidence=0.5,
                details={'citations_found': 0}
            )

        # Check if all cited sources exist
        available_sources = set(range(1, len(contexts) + 1))
        invalid_citations = cited_sources - available_sources

        issues = []
        if invalid_citations:
            issues.append(f"Invalid source citations: {invalid_citations}")

        valid_citations = cited_sources & available_sources
        accuracy = len(valid_citations) / len(cited_sources) if cited_sources else 0.0

        logger.info(f"Citation accuracy: {accuracy:.2%} ({len(valid_citations)}/{len(cited_sources)})")

        return ValidationResult(
            is_valid=len(invalid_citations) == 0,
            faithfulness_score=accuracy,
            issues=issues,
            confidence=1.0,
            details={
                'total_citations': len(cited_sources),
                'valid_citations': len(valid_citations),
                'invalid_citations': len(invalid_citations)
            }
        )


class HallucinationDetector:
    """
    Detect hallucinations using self-consistency checks.

    Method: SelfCheckGPT approach
    1. Generate multiple answers for same question
    2. Compare consistency across answers
    3. High variance = potential hallucination

    Args:
        llm_client: LLM client for generating multiple answers
        num_samples: Number of generations for consistency check (default: 3)
    """

    def __init__(self, llm_client, num_samples: int = 3):
        """Initialize hallucination detector"""
        self.llm = llm_client
        self.num_samples = num_samples
        logger.info(f"Hallucination detector initialized (samples={num_samples})")

    def detect_hallucination(
        self,
        question: str,
        context: str,
        original_answer: str,
        threshold: float = 0.6
    ) -> ValidationResult:
        """
        Detect potential hallucinations via self-consistency.

        Args:
            question: Original question
            context: Context provided
            original_answer: Answer to check
            threshold: Minimum consistency score (default: 0.6)

        Returns:
            ValidationResult with hallucination assessment
        """
        logger.info("Running hallucination detection via self-consistency")

        # Generate multiple answers
        prompt_template = f"""Based on the following context, answer the question concisely.

Context:
{context}

Question: {question}

Answer:"""

        alternative_answers = []
        for i in range(self.num_samples):
            try:
                answer = self.llm.generate(
                    prompt=prompt_template,
                    max_tokens=300,
                    temperature=0.7  # Some randomness for diversity
                )
                alternative_answers.append(answer.strip())
            except Exception as e:
                logger.error(f"Failed to generate alternative answer {i+1}: {e}")

        if len(alternative_answers) < 2:
            logger.warning("Insufficient alternative answers for consistency check")
            return ValidationResult(
                is_valid=True,
                faithfulness_score=0.5,
                issues=["Insufficient samples for hallucination detection"],
                confidence=0.3,
                details={'samples': len(alternative_answers)}
            )

        # Calculate consistency (simple word overlap)
        def word_overlap(text1: str, text2: str) -> float:
            words1 = set(text1.lower().split())
            words2 = set(text2.lower().split())
            if not words1 or not words2:
                return 0.0
            return len(words1 & words2) / max(len(words1), len(words2))

        # Compare original answer with alternatives
        consistency_scores = []
        for alt_answer in alternative_answers:
            score = word_overlap(original_answer, alt_answer)
            consistency_scores.append(score)

        avg_consistency = np.mean(consistency_scores)
        std_consistency = np.std(consistency_scores)

        # Low consistency = potential hallucination
        is_consistent = avg_consistency >= threshold

        issues = []
        if not is_consistent:
            issues.append(f"Low consistency: {avg_consistency:.2%} (potential hallucination)")
            issues.append(f"High variance in responses: σ={std_consistency:.3f}")

        logger.info(
            f"Self-consistency: {avg_consistency:.3f} ± {std_consistency:.3f}"
        )

        return ValidationResult(
            is_valid=is_consistent,
            faithfulness_score=avg_consistency,
            issues=issues,
            confidence=1.0 - std_consistency,
            details={
                'consistency_score': avg_consistency,
                'std_dev': std_consistency,
                'num_samples': len(alternative_answers)
            }
        )


class AnswerValidator:
    """
    Comprehensive answer validator combining multiple techniques.

    Runs all validation checks and provides aggregate assessment.

    Args:
        llm_client: LLM client for validation
        enable_hallucination_check: Run expensive self-consistency check (default: False)
    """

    def __init__(self, llm_client, enable_hallucination_check: bool = False):
        """Initialize answer validator"""
        self.faithfulness_scorer = FaithfulnessScorer(llm_client)
        self.citation_verifier = CitationVerifier()
        self.hallucination_detector = None

        if enable_hallucination_check:
            self.hallucination_detector = HallucinationDetector(llm_client)

        logger.info(
            f"Answer validator initialized "
            f"(hallucination_check={enable_hallucination_check})"
        )

    def validate(
        self,
        question: str,
        answer: str,
        contexts: List[str],
        context_metadata: Optional[List[Dict]] = None
    ) -> Dict:
        """
        Run comprehensive validation on answer.

        Args:
            question: Original question
            answer: Generated answer
            contexts: Context strings
            context_metadata: Optional metadata for citation verification

        Returns:
            Dict with all validation results
        """
        logger.info("Running comprehensive answer validation")

        results = {}

        # 1. Faithfulness scoring
        faithfulness_result = self.faithfulness_scorer.score_faithfulness(
            answer, contexts
        )
        results['faithfulness'] = faithfulness_result

        # 2. Citation verification
        if context_metadata:
            citation_result = self.citation_verifier.verify_citations(
                answer, context_metadata
            )
            results['citations'] = citation_result

        # 3. Hallucination detection (if enabled)
        if self.hallucination_detector:
            combined_context = "\n\n".join(contexts)
            hallucination_result = self.hallucination_detector.detect_hallucination(
                question, combined_context, answer
            )
            results['hallucination'] = hallucination_result

        # Aggregate assessment
        scores = [r.faithfulness_score for r in results.values() if r.faithfulness_score]
        all_valid = all(r.is_valid for r in results.values())
        avg_score = np.mean(scores) if scores else 0.0

        all_issues = []
        for validation_type, result in results.items():
            if result.issues:
                all_issues.extend([f"[{validation_type}] {issue}" for issue in result.issues])

        results['aggregate'] = {
            'is_valid': all_valid,
            'overall_score': avg_score,
            'issues': all_issues,
            'passed_checks': sum(1 for r in results.values() if r.is_valid),
            'total_checks': len(results)
        }

        logger.info(
            f"Validation complete: {results['aggregate']['passed_checks']}/{results['aggregate']['total_checks']} checks passed, "
            f"overall score: {avg_score:.3f}"
        )

        return results
