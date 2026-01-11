"""
LLM client for generating responses using Claude, OpenAI, or Ollama.

Design Decisions:
- Primary LLM: Claude 3.5 Sonnet
  * Superior instruction following
  * Longer context window (200k tokens)
  * Better at grounding responses in provided context
  * Temperature: 0.3 for factual consistency

- Alternative: Ollama (Open Source)
  * Free, runs locally
  * Models: llama3.2, phi3, mistral, etc.
  * No API costs, full privacy
  * Good for testing and development
"""
from typing import Optional, List, Dict
from src.utils.logger import get_logger
from src.config.settings import settings

logger = get_logger(__name__)


class LLMClient:
    """Client for interacting with LLM APIs"""

    def __init__(
        self,
        provider: Optional[str] = None,
        model: Optional[str] = None,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None
    ):
        """
        Initialize LLM client.

        Args:
            provider: LLM provider ('anthropic', 'openai', or 'ollama')
            model: Model identifier
            api_key: API key for the provider (not needed for ollama)
            base_url: Base URL for the API (for ollama, default: http://localhost:11434)
        """
        self.provider = provider or settings.llm.provider
        self.model = model or settings.llm.model
        self.base_url = base_url

        if self.provider == "anthropic":
            from anthropic import Anthropic
            api_key = api_key or settings.anthropic_api_key
            if not api_key:
                raise ValueError("ANTHROPIC_API_KEY is required")
            self.client = Anthropic(api_key=api_key)

        elif self.provider == "openai":
            from openai import OpenAI
            api_key = api_key or settings.openai_api_key
            if not api_key:
                raise ValueError("OPENAI_API_KEY is required")
            self.client = OpenAI(api_key=api_key)

        elif self.provider == "ollama":
            from openai import OpenAI
            # Ollama uses OpenAI-compatible API
            self.base_url = base_url or "http://localhost:11434/v1"
            self.client = OpenAI(
                base_url=self.base_url,
                api_key="ollama"  # Ollama doesn't need a real API key
            )
            logger.info(f"Using Ollama at {self.base_url}")

        else:
            raise ValueError(f"Unsupported provider: {self.provider}. Use 'anthropic', 'openai', or 'ollama'")

        logger.info(f"Initialized LLM client: {self.provider} ({self.model})")

    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None
    ) -> str:
        """
        Generate a response from the LLM.

        Args:
            prompt: User prompt
            system_prompt: System prompt for context
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate

        Returns:
            Generated text response
        """
        temperature = temperature or settings.llm.temperature
        max_tokens = max_tokens or settings.llm.max_tokens

        try:
            if self.provider == "anthropic":
                response = self._generate_anthropic(
                    prompt, system_prompt, temperature, max_tokens
                )
            elif self.provider == "openai":
                response = self._generate_openai(
                    prompt, system_prompt, temperature, max_tokens
                )
            elif self.provider == "ollama":
                response = self._generate_ollama(
                    prompt, system_prompt, temperature, max_tokens
                )
            else:
                raise ValueError(f"Unsupported provider: {self.provider}")

            logger.info(f"Generated response (length: {len(response)})")
            return response

        except Exception as e:
            logger.error(f"Error generating response: {e}")
            raise

    def _generate_anthropic(
        self,
        prompt: str,
        system_prompt: Optional[str],
        temperature: float,
        max_tokens: int
    ) -> str:
        """Generate response using Anthropic's Claude"""
        messages = [{"role": "user", "content": prompt}]

        kwargs = {
            "model": self.model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": messages
        }

        if system_prompt:
            kwargs["system"] = system_prompt

        response = self.client.messages.create(**kwargs)
        return response.content[0].text

    def _generate_openai(
        self,
        prompt: str,
        system_prompt: Optional[str],
        temperature: float,
        max_tokens: int
    ) -> str:
        """Generate response using OpenAI's GPT"""
        messages = []

        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        messages.append({"role": "user", "content": prompt})

        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens
        )

        return response.choices[0].message.content

    def _generate_ollama(
        self,
        prompt: str,
        system_prompt: Optional[str],
        temperature: float,
        max_tokens: int
    ) -> str:
        """Generate response using Ollama (OpenAI-compatible API)"""
        messages = []

        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        messages.append({"role": "user", "content": prompt})

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"Ollama error: {e}")
            logger.info("Make sure Ollama is running: ollama serve")
            logger.info(f"And the model '{self.model}' is pulled: ollama pull {self.model}")
            raise
