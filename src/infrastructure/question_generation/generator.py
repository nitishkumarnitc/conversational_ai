"""
Dynamic question generator based on indexed document content.

Uses LLM to analyze documents and generate relevant sample questions automatically.
"""
from typing import List, Optional
import re
import json
from src.shared.logging.logger import get_logger

logger = get_logger(__name__)


class QuestionGenerator:
    """Generate sample questions based on document content using LLM"""

    def __init__(self, llm_client=None, redis_client=None, max_question_length=100):
        """
        Initialize question generator

        Args:
            llm_client: LLM client for generating questions
            redis_client: Redis client for caching questions
            max_question_length: Maximum character length for questions (default: 100)
        """
        self.llm_client = llm_client
        self.redis_client = redis_client
        self.cache_key = "suggested_questions"
        self.cache_ttl = 86400  # 24 hours
        self.max_question_length = max_question_length

    def generate_questions_from_documents(
        self,
        chunk_texts: List[str] = None,
        filenames: List[str] = None,
        max_questions: int = 5
    ) -> List[str]:
        """
        Generate sample questions from indexed documents using LLM.

        Args:
            chunk_texts: List of document chunk texts
            filenames: List of document filenames
            max_questions: Maximum number of questions to generate

        Returns:
            List of generated questions
        """
        try:
            # Check Redis cache first
            if self.redis_client:
                cached = self._get_from_cache()
                if cached:
                    logger.info(f"Retrieved {len(cached)} questions from Redis cache")
                    return cached

            # Generate questions using LLM
            if self.llm_client and chunk_texts and filenames:
                questions = self._generate_with_llm(chunk_texts, filenames, max_questions)
                if questions:
                    # Cache in Redis
                    if self.redis_client:
                        self._save_to_cache(questions)
                    logger.info(f"Generated {len(questions)} questions using LLM")
                    return questions

            # Fallback to default questions if LLM generation fails
            logger.warning("LLM not available or generation failed, using default questions")
            return self._get_default_questions()

        except Exception as e:
            logger.error(f"Error generating questions: {e}")
            return self._get_default_questions()

    def _get_default_questions(self) -> List[str]:
        """Get default questions when analysis fails"""
        all_defaults = [
            "What is the transformer architecture?",
            "How does attention mechanism work?",
            "What is BERT and how does it differ from GPT?",
            "Explain deep learning and neural networks",
            "What are Python best practices?"
        ]
        # Filter to ensure all default questions meet the character limit
        return [q for q in all_defaults if len(q) <= self.max_question_length]

    def _generate_with_llm(
        self,
        chunk_texts: List[str],
        filenames: List[str],
        max_questions: int
    ) -> Optional[List[str]]:
        """
        Use LLM to generate intelligent questions based on document content.

        Args:
            chunk_texts: Sample of document chunks
            filenames: List of document filenames
            max_questions: Number of questions to generate

        Returns:
            List of generated questions or None if generation fails
        """
        try:
            # Prepare context: sample chunks and filenames
            sample_content = "\n\n".join(chunk_texts[:10])  # Use first 10 chunks
            file_list = ", ".join(set(filenames[:20]))  # Unique filenames

            # Create prompt for LLM
            prompt = f"""Based on the following indexed documents, generate {max_questions} diverse, specific questions that users would actually ask about these documents.

INDEXED DOCUMENTS:
{file_list}

SAMPLE CONTENT:
{sample_content[:3000]}

REQUIREMENTS:
1. Generate questions that span DIFFERENT topics from the documents
2. Make questions SPECIFIC and ANSWERABLE (mention key concepts, numbers, names)
3. Mix question types: "What is...", "How does...", "Why...", "What are the differences between..."
4. Use actual terminology and concepts from the sample content above
5. Keep questions clear and concise (6-12 words, maximum {self.max_question_length} characters)
6. Ensure questions can be answered using the indexed documents
7. Format: One question per line, no numbering or bullets

Examples of GOOD questions:
- What is the transformer architecture in neural networks?
- How does the attention mechanism improve model performance?
- What are the key differences between BERT and GPT?
- What is few-shot learning in GPT-3?
- How does ResNet solve the vanishing gradient problem?

Examples of BAD questions (too vague):
- What is this about?
- Tell me about the paper
- What is AI?

Generate exactly {max_questions} high-quality, specific questions:"""

            # Call LLM
            response = self.llm_client.generate(
                prompt=prompt,
                system_prompt="You are an expert at generating high-quality questions for a document Q&A system. Create diverse, specific questions that users would naturally ask. Questions should mention concrete concepts, terms, or numbers from the documents.",
                temperature=0.7,
                max_tokens=300
            )

            # Parse response into questions
            questions = []
            for line in response.strip().split('\n'):
                line = line.strip()
                # Remove numbering if present (1. , 1) , etc.)
                line = re.sub(r'^\d+[\.\)]\s*', '', line)
                # Remove bullets
                line = re.sub(r'^[-*•]\s*', '', line)

                # Validate question: must end with '?' and be within character limit
                if line and line.endswith('?') and len(line) <= self.max_question_length:
                    questions.append(line)
                elif line and line.endswith('?') and len(line) > self.max_question_length:
                    logger.warning(f"Question too long ({len(line)} chars), skipping: {line[:50]}...")

            # Ensure we have the right number
            if len(questions) >= max_questions:
                return questions[:max_questions]
            elif len(questions) > 0:
                # Pad with defaults if needed
                defaults = self._get_default_questions()
                while len(questions) < max_questions and defaults:
                    q = defaults.pop(0)
                    if q not in questions:
                        questions.append(q)
                return questions[:max_questions]
            else:
                logger.warning("LLM generated no valid questions")
                return None

        except Exception as e:
            logger.error(f"Error generating questions with LLM: {e}")
            return None

    def _get_from_cache(self) -> Optional[List[str]]:
        """Retrieve questions from Redis cache"""
        try:
            cached_data = self.redis_client.get(self.cache_key)
            if cached_data:
                questions = json.loads(cached_data)
                if isinstance(questions, list) and len(questions) > 0:
                    return questions
            return None
        except Exception as e:
            logger.error(f"Error retrieving from cache: {e}")
            return None

    def _save_to_cache(self, questions: List[str]) -> None:
        """Save questions to Redis cache"""
        try:
            self.redis_client.setex(
                self.cache_key,
                self.cache_ttl,
                json.dumps(questions)
            )
            logger.info(f"Cached {len(questions)} questions in Redis (TTL: {self.cache_ttl}s)")
        except Exception as e:
            logger.error(f"Error saving to cache: {e}")


# Global instance (will be re-initialized with LLM and Redis in main.py)
question_generator = QuestionGenerator()
