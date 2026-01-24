"""
LLM Interface - Defines what the domain needs from language models.
"""
from abc import ABC, abstractmethod
from typing import Optional, Iterator


class LLMInterface(ABC):
    """
    Interface (interface) for Large Language Model interactions.

    This defines what the domain layer needs from LLMs,
    without depending on specific implementations (OpenAI, Anthropic, Ollama, etc.)
    """

    @abstractmethod
    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2048,
        **kwargs
    ) -> str:
        """
        Generate text completion.

        Args:
            prompt: User prompt/question
            system_prompt: System instructions
            temperature: Sampling temperature (0.0-1.0)
            max_tokens: Maximum tokens to generate
            **kwargs: Provider-specific parameters

        Returns:
            Generated text response
        """
        pass

    @abstractmethod
    def stream(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2048,
        **kwargs
    ) -> Iterator[str]:
        """
        Stream text completion.

        Args:
            prompt: User prompt/question
            system_prompt: System instructions
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            **kwargs: Provider-specific parameters

        Yields:
            Text chunks as they're generated
        """
        pass

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Get model name"""
        pass

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Get provider name (openai, anthropic, ollama, etc.)"""
        pass
